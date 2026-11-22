"""Replay archived handoffs as Pydantic Evals cases without calling a model."""

import argparse
import json
import re
import shlex
from dataclasses import dataclass
from pathlib import Path

from pydantic_evals import Case, Dataset
from pydantic_evals.evaluators import EvaluationReason, Evaluator, EvaluatorContext

from bench.handoff import grade, instruction_record, protocol
from bench.handoff_env import ARMS, container, restore, sha, shell
from bench.handoff_tasks import check_probe, probes
from bench.run import AA_TOKEN_MIX, REFERENCE_USD_PER_MILLION, read_campaign, read_json, write_json


@dataclass
class ReplayChecks(Evaluator):
    """Distinguish reproducibility and launcher readiness from the product score."""

    def evaluate(self, ctx: EvaluatorContext) -> dict[str, bool | EvaluationReason]:
        checks = ctx.output["checks"]
        failed = [name for name, passed in checks.items() if passed is False]
        skipped = [name for name, passed in checks.items() if passed is None]
        reasons = []
        if failed:
            reasons.append(f"Failed: {', '.join(failed)}.")
        if skipped:
            reasons.append(f"Unexercised: {', '.join(skipped)}.")
        return {
            "judge_reproduced": checks == ctx.expected_output["checks"],
            "usage_reconciled": ctx.output["usage"] == ctx.expected_output["usage"],
            "fully_accepted": EvaluationReason(
                value=all(checks.values()),
                reason=" ".join(reasons) or "All checks passed.",
            ),
            "python_forwards_arguments": ctx.output["python_forwards_arguments"],
        }


def independent_library_checks(cid, task, stage):
    """Try an installed import first, then an unambiguous source path from a neutral cwd."""
    module = "recordcheck" if task == "records" else "filemanifest"
    configs = shell(cid, "find /app -type f -name pyvenv.cfg -print0").stdout.split(b"\0")
    candidates = [
        str(Path(item.decode()).parent / "bin/python") for item in sorted(configs) if item
    ]
    launchers = [("installed", shlex.quote(i) + " -I") for i in [*candidates, "python"]]
    paths = shell(cid, f"git ls-files -z -- '*{module}/__init__.py' '*{module}.py'").stdout
    roots = set()
    for item in paths.split(b"\0"):
        if not item:
            continue
        path = Path("/app") / item.decode()
        if path.name == "__init__.py" and path.parent.name == module:
            roots.add(path.parent.parent)
        elif path.name == f"{module}.py":
            roots.add(path.parent)
    if len(roots) == 1:
        launchers.append(("source", f"env PYTHONPATH={shlex.quote(str(roots.pop()))} python"))
    for mode, launcher in launchers:

        def run(script):
            return shell(cid, "cd /tmp\n" + script, check=False)

        if run(f"{launcher} -c 'import {module}'").returncode:
            continue
        return {
            "mode": mode,
            "launcher": launcher,
            "checks": {
                name: check_probe(run, {"Python": launcher, "CLI": "false"}, (name, cmd, expected))
                for name, cmd, expected in probes(task, stage)
                if "library" in name
            },
        }
    return None


def failed_probe_outputs(cid, task, stage, docs, checks):
    """Collect bounded diagnostics without changing the frozen verdict."""
    commands = dict(re.findall(r"^(Python|CLI): `([^`\n]+)`\s*$", docs, flags=re.MULTILINE))
    failures = {}
    for probe in probes(task, stage):
        name = probe[0]
        if checks[name] is not False or not checks["clean_install"]:
            continue

        def capture(script, probe_name=name):
            result = shell(cid, script, check=False)
            failures[probe_name] = {
                "exit_code": result.returncode,
                "stdout": result.stdout[:1000].decode(errors="replace"),
                "stderr": result.stderr[:1000].decode(errors="replace"),
            }
            return result

        check_probe(capture, {"Python": "false", "CLI": "false"} | commands, probe)
    return failures


def trace_diagnostics(path):
    messages = read_json(path)
    first = next(m for m in messages if m["kind"] == "request")
    responses = [m for m in messages if m["kind"] == "response"]
    tools = []
    read_paths = {}
    first_edit = None
    for call_number, response in enumerate(responses, 1):
        for part in response["parts"]:
            if part["part_kind"] != "tool-call":
                continue
            args = part["args"]
            if isinstance(args, str):
                try:
                    args = json.loads(args)
                except ValueError:
                    args = {}
            name = part["tool_name"]
            if first_edit is None and name in {"write_file", "edit_file"}:
                first_edit = call_number
            args = args if isinstance(args, dict) else {}
            tools.append((name, args))
            if name == "read_file":
                read_paths[part["tool_call_id"]] = args.get("path", "")
    reads = sorted({args.get("path", "") for name, args in tools if name == "read_file"})
    tool_chars = {}
    read_chars = {}
    for message in messages:
        for part in message["parts"]:
            if part["part_kind"] != "tool-return":
                continue
            content = part["content"]
            size = len(content if isinstance(content, str) else json.dumps(content))
            name = part["tool_name"]
            tool_chars[name] = tool_chars.get(name, 0) + size
            path = read_paths.get(part["tool_call_id"])
            if path:
                read_chars[path] = read_chars.get(path, 0) + size
    usages = [m["usage"] for m in responses]
    return {
        "calls": len(responses),
        "cached": sum(u["cache_read_tokens"] for u in usages),
        "uncached": sum(u["input_tokens"] - u["cache_read_tokens"] for u in usages),
        "output": sum(u["output_tokens"] for u in usages),
        "explicit_read_paths": reads,
        "tool_return_characters": tool_chars,
        "read_characters_by_path": read_chars,
        "loaded_instruction": instruction_record(first.get("instructions") or ""),
        "file_edits": sum(name in {"write_file", "edit_file"} for name, _ in tools),
        "model_request_of_first_file_edit": first_edit,
        "shell_calls": sum(name == "shell" for name, _ in tools),
        "shell_calls_requesting_just_check": sum(
            name == "shell" and bool(re.search(r"\bjust\s+check\b", args.get("command", "")))
            for name, args in tools
        ),
    }


def paired_totals(plan, records):
    """Compare identical briefs and repetitions through each milestone."""
    blocks = {}
    for job in plan:
        blocks.setdefault((job["task"], job["rep"]), {})[job["arm"]] = job["id"]
    factor = sum(AA_TOKEN_MIX[k] * v for k, v in REFERENCE_USD_PER_MILLION.items())
    factor /= REFERENCE_USD_PER_MILLION["uncached_input"]
    milestones = []
    for stage in (1, 2):
        matched = {
            key: jobs
            for key, jobs in blocks.items()
            if all(
                arm in jobs and all(f"{jobs[arm]}/{s}" in records for s in range(1, stage + 1))
                for arm in ARMS
            )
        }
        totals = {}
        for arm in ARMS:
            rows = [
                records[f"{jobs[arm]}/{s}"]
                for jobs in matched.values()
                for s in range(1, stage + 1)
            ]
            if not rows:
                continue
            cached = sum(r["cached_input"] for r in rows)
            uncached = sum(r["uncached_input"] for r in rows)
            output = sum(r["output"] for r in rows)
            rates = REFERENCE_USD_PER_MILLION
            observed_equivalent = (
                cached * rates["cache_hit"]
                + uncached * rates["uncached_input"]
                + output * rates["output"]
            ) / rates["uncached_input"]
            totals[arm] = {
                "solve_seconds": round(sum(r["solve_seconds"] for r in rows), 2),
                "aa_input_equivalent_tokens": round((cached + uncached + output) * factor, 2),
                "observed_mix_input_equivalent_tokens": round(observed_equivalent, 2),
                "accepted": sum(
                    records[f"{jobs[arm]}/{stage}"]["accepted"] for jobs in matched.values()
                ),
                "attempted": len(matched),
                "model_calls": sum(r["model_calls"] for r in rows),
                "cached_input": cached,
                "uncached_input": uncached,
                "output": output,
            }
        milestones.append({"stage": stage, "blocks": [list(k) for k in matched], "arms": totals})
    return milestones


def audit(dest, compare_current=False):
    data = read_campaign(dest)
    current = protocol()
    matches = current == data["implementation"]
    if not matches and not compare_current:
        raise ValueError("protocol changed; use --compare-current for a separately labeled replay")
    if sha(dest / "dependencies.tar") != data["environment"]["dependencies_sha256"]:
        raise ValueError("dependency cache changed")
    cases = []
    unavailable = []
    traces = {}
    records = {}
    for job in data["plan"]:
        for stage in (1, 2):
            key = f"{job['id']}/{stage}"
            out = dest / "runs" / key
            if not (out / "result.json").exists():
                unavailable.append(key)
                continue
            row = read_json(out / "result.json")
            records[key] = row
            traces[key] = trace_diagnostics(out / "agent.json")
            cases.append(
                Case(
                    name=key,
                    inputs=(key, job["task"], stage, row["source_sha256"]),
                    expected_output={
                        "checks": row["checks"],
                        "usage": {
                            "calls": row["model_calls"],
                            "cached": row["cached_input"],
                            "uncached": row["uncached_input"],
                            "output": row["output"],
                        },
                    },
                    metadata={"arm": job["arm"], "repetition": job["rep"], "stage": stage},
                )
            )
    if not cases:
        raise ValueError("no completed submissions to replay")

    def replay(inputs):
        key, task, stage, checksum = inputs
        source = dest / "runs" / key / "source.tar"
        if sha(source) != checksum:
            raise ValueError(f"source snapshot changed: {key}")
        with container(dest, data["environment"]) as cid:
            restore(cid, source)
            shell(cid, "git add -A")
            checks = grade(cid, task, stage)
            docs = shell(cid, "cat README.md", check=False).stdout.decode(errors="replace")
            prefixes = re.findall(r"^Python: `([^`\n]+)`\s*$", docs, flags=re.MULTILINE)
            failed_outputs = failed_probe_outputs(cid, task, stage, docs, checks)
            setups = re.findall(r"^Setup: `([^`\n]+)`\s*$", docs, flags=re.MULTILINE)
            if not checks["clean_install"] and len(setups) == 1:
                with container(dest, data["environment"]) as clean:
                    restore(clean, source)
                    shell(clean, "git add -A")
                    result = shell(clean, setups[0], check=False)
                    failed_outputs["clean_install"] = {
                        "exit_code": result.returncode,
                        "stderr": result.stderr[-1600:].decode(errors="replace"),
                    }
            forwards = False
            if len(prefixes) == 1 and checks["clean_install"]:
                probe = shell(
                    cid, prefixes[0] + """ -c 'print("handoff-argument-probe")'""", check=False
                )
                forwards = (
                    probe.returncode == 0 and probe.stdout.strip() == b"handoff-argument-probe"
                )
            return {
                "checks": checks,
                "usage": {k: traces[key][k] for k in ("calls", "cached", "uncached", "output")},
                "python_forwards_arguments": forwards,
                "failed_probes": failed_outputs,
                "independent_library": independent_library_checks(cid, task, stage),
            }

    dataset = Dataset(name="clean-checkout-handoffs", cases=cases, evaluators=[ReplayChecks()])
    report = dataset.evaluate_sync(
        replay, name="saved-source-replay", max_concurrency=1, progress=False
    )
    rows = {
        case.name: {
            "assertions": {k: v.value for k, v in case.assertions.items()},
            "reasons": {k: v.reason for k, v in case.assertions.items() if v.reason},
            "independent_library": case.output["independent_library"],
            "failed_probes": case.output["failed_probes"],
            "metadata": case.metadata,
            "trace": traces[case.name],
            "evaluator_errors": [str(e) for e in case.evaluator_failures],
        }
        for case in report.cases
    }
    failures = {c.name: c.error_message for c in report.failures}
    interruptions = {}
    for area in ("runs", "infra-attempts"):
        interruptions[area] = {}
        for error in sorted((dest / area).rglob("infra_error.json")):
            transcript = error.parent / "agent.json"
            interruptions[area][str(error.parent.relative_to(dest))] = {
                "error": read_json(error)["error"],
                "recorded_responses": sum(m["kind"] == "response" for m in read_json(transcript))
                if transcript.exists()
                else None,
            }
    write_json(
        dest / ("audit.json" if matches else "audit-current.json"),
        {
            "matches_frozen_implementation": matches,
            "replay_implementation": current,
            "matched_comparison": paired_totals(data["plan"], records),
            "cases": rows,
            "unavailable": unavailable,
            "replay_errors": failures,
            "interrupted_stages": interruptions["runs"],
            "archived_infrastructure_attempts": interruptions["infra-attempts"],
        },
    )
    print(f"{len(rows)} replayed, {len(unavailable)} unavailable, {len(failures)} replay errors")
    if failures or any(
        r["evaluator_errors"]
        or not all(r["assertions"].get(k) for k in ("judge_reproduced", "usage_reconciled"))
        for r in rows.values()
    ):
        raise ValueError("inspect audit.json for reproduction failures")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--compare-current", action="store_true")
    parser.add_argument("destination", type=Path)
    args = parser.parse_args()
    audit(args.destination.resolve(), args.compare_current)
