"""Paired, clean-checkout Python project handoffs. Preparation and reporting are model-free."""

import argparse
import asyncio
import fcntl
import hashlib
import json
import random
import re
import shutil
import time
from pathlib import Path

from pydantic_ai import RunUsage, UsageLimits
from pydantic_ai.exceptions import UnexpectedModelBehavior, UsageLimitExceeded
from pydantic_ai.messages import ToolCallPart

from bench.handoff_env import (
    ARMS,
    check_context_root,
    coding_workspace,
    container,
    preflight,
    prepare_environment,
    project_agent,
    restore,
    seed_arm,
    sha,
    shell,
    snapshot,
)
from bench.handoff_tasks import BRIEFS, COMMON, check_probe, probes
from bench.run import (
    AA_TOKEN_MIX,
    REFERENCE_USD_PER_MILLION,
    ROOT,
    digest,
    read_campaign,
    read_json,
    write_json,
)

MODEL = "openai-codex:gpt-6-luna"
EFFORT = "medium"
TIMEOUT = 7200


def protocol():
    files = [
        "handoff.py",
        "handoff_env.py",
        "handoff_tasks.py",
        "handoff_validation.py",
        "subscription.py",
        "run.py",
    ]
    return {name: sha(ROOT / "bench" / name) for name in files} | {"lock": sha(ROOT / "uv.lock")}


def prepare(dest, image, blocks=6):
    dest.mkdir(parents=True, exist_ok=False)
    start = time.monotonic()
    env = prepare_environment(dest, image)
    preflight(dest, env)
    from bench.handoff_validation import validate_judge

    validate_judge(dest, env)
    env["boundary_control_sha256"] = sha(dest / "boundary-control.json")
    jobs = []
    rng = random.Random(42)
    for rep in range(1, 4):
        for task in BRIEFS:
            arms = list(ARMS)
            rng.shuffle(arms)
            jobs.extend(
                {"id": f"{task}-{rep:02}-{arm}", "task": task, "arm": arm, "rep": rep}
                for arm in arms
            )
    data = {
        "environment": env,
        "implementation": protocol(),
        "model": MODEL,
        "effort": EFFORT,
        "timeout_seconds": TIMEOUT,
        "request_limit": 50,
        "plan": jobs[: 3 * blocks],
        "briefs": BRIEFS,
        "instructions": COMMON,
        "common_preparation_seconds": time.monotonic() - start,
    }
    write_json(dest / "campaign.json", data)
    frozen = dest / "protocol-source"
    (frozen / "bench").mkdir(parents=True)
    for name in data["implementation"]:
        if name != "lock":
            shutil.copy2(ROOT / "bench" / name, frozen / "bench" / name)
    shutil.copy2(ROOT / "uv.lock", frozen / "uv.lock")
    (dest / "campaign.sha256").write_text(digest(data) + "\n")


def grade(cid, task, stage):
    result = shell(cid, "cat README.md", check=False)
    docs = result.stdout.decode(errors="replace")
    commands = {}
    for label in ("Setup", "Test", "Python", "CLI"):
        matches = re.findall(rf"^{label}: `([^`\n]+)`\s*$", docs, flags=re.MULTILINE)
        if len(matches) == 1:
            commands[label] = matches[0]
    checks = {"documented_commands": len(commands) == 4}

    def run(script):
        return shell(cid, script, check=False)

    checks["clean_install"] = "Setup" in commands and run(commands["Setup"]).returncode == 0
    checks["project_tests"] = (
        checks["clean_install"] and "Test" in commands and run(commands["Test"]).returncode == 0
    )
    for probe in probes(task, stage):
        name, script, _ = probe
        launcher = "Python" if "$PY" in script else "CLI"
        if "reject " in script and not checks.get("cli"):
            checks[name] = None  # A broken launcher can return status 2 for every input.
            continue
        checks[probe[0]] = bool(
            checks["clean_install"]
            and launcher in commands
            and check_probe(run, {"Python": "false", "CLI": "false"} | commands, probe)
        )
    return checks


async def solve(cid, prompt, out, campaign):
    check_context_root(cid)
    usage = RunUsage()
    agent = project_agent(campaign["model"], campaign["effort"])
    start = time.monotonic()
    stop = "completed"
    try:
        async with agent.iter(
            prompt,
            workspace=coding_workspace(cid),
            usage=usage,
            usage_limits=UsageLimits(request_limit=campaign["request_limit"]),
        ) as session:
            try:
                async with asyncio.timeout(campaign["timeout_seconds"]):
                    async for _ in session:
                        pass
            finally:
                (out / "agent.json").write_bytes(session.all_messages_json())
    except TimeoutError:
        stop = "timeout"
    except UsageLimitExceeded:
        stop = "usage_limit"
    except UnexpectedModelBehavior as exc:
        if not re.match(r"Tool '.+' exceeded max retries count", str(exc)):
            raise
        stop = "tool_retries_exhausted"
    messages = session.all_messages()
    requests = [m for m in messages if m.kind == "request"]
    calls = [
        {"name": p.tool_name, "arguments": p.args}
        for m in messages
        for p in m.parts
        if isinstance(p, ToolCallPart)
    ]
    loaded = instruction_record(requests[0].instructions or "") if requests else None
    return {
        "solve_seconds": time.monotonic() - start,
        "timed_out": stop == "timeout",
        "stop_reason": stop,
        "instruction": loaded,
        "model_calls": usage.requests,
        "cached_input": usage.cache_read_tokens,
        "uncached_input": usage.input_tokens - usage.cache_read_tokens,
        "output": usage.output_tokens,
        "tools": calls,
    }


def instruction_record(instructions):
    match = re.search(
        r'<context-file path="([^"]+)">\n(.*?)\n</context-file>', instructions, re.DOTALL
    )
    if match:
        return {"path": match[1], "content_sha256": hashlib.sha256(match[2].encode()).hexdigest()}
    return None


def perform(dest, data, job, stage):
    out = dest / "runs" / job["id"] / str(stage)
    if (out / "result.json").exists():
        if sha(out / "source.tar") != read_json(out / "result.json")["source_sha256"]:
            raise ValueError(f"source snapshot changed: {out}")
        return
    out.mkdir(parents=True, exist_ok=False)
    env = data["environment"]
    task, arm = job["task"], job["arm"]
    try:
        with container(dest, env) as cid:
            start = time.monotonic()
            if stage == 1:
                seed_arm(cid, dest, arm)
            else:
                restore(cid, out.parent / "1/source.tar")
                shell(cid, "git add -A")
                if arm == "exordio":
                    # Reproject the ignored native links after checkout, with collision checks.
                    shell(cid, "just agents::apply", check=False)
            prep = time.monotonic() - start
            prompt = data["instructions"] + "\n" + "\n".join(data["briefs"][task][:stage])
            if stage == 2:
                prompt += "\nThis is a fresh handoff. Extend the existing stage-one project."
            (out / "prompt.txt").write_text(prompt)
            try:
                row = asyncio.run(solve(cid, prompt, out, data))
            finally:
                snapshot(cid, out / "source.tar")
        with container(dest, env) as cid:
            restore(cid, out / "source.tar")
            shell(cid, "git add -A")
            checks = grade(cid, task, stage)
        write_json(
            out / "result.json",
            row
            | {
                "checks": checks,
                "accepted": all(checks.values()),
                "preparation_seconds": prep,
                "source_sha256": sha(out / "source.tar"),
            },
        )
    except Exception as exc:
        write_json(out / "infra_error.json", {"error": f"{type(exc).__name__}: {exc}"})
        raise


def report(dest, data):
    factor = (
        sum(AA_TOKEN_MIX[k] * v for k, v in REFERENCE_USD_PER_MILLION.items())
        / REFERENCE_USD_PER_MILLION["uncached_input"]
    )
    summaries = []
    for stage in (1, 2):
        for arm in ARMS:
            jobs = [j for j in data["plan"] if j["arm"] == arm]
            final = []
            cumulative = []
            invalid = 0
            for job in jobs:
                base = dest / "runs" / job["id"]
                path = base / str(stage) / "result.json"
                if path.exists():
                    final.append(read_json(path))
                    cumulative.extend(
                        read_json(base / str(s) / "result.json") for s in range(1, stage + 1)
                    )
                elif any(
                    (base / str(s)).exists() and not (base / str(s) / "result.json").exists()
                    for s in range(1, stage + 1)
                ):
                    invalid += 1
            sums = {
                k: sum(r[k] for r in cumulative)
                for k in (
                    "solve_seconds",
                    "cached_input",
                    "uncached_input",
                    "output",
                    "preparation_seconds",
                    "model_calls",
                )
            }
            tokens = sum(sums[k] for k in ("cached_input", "uncached_input", "output"))
            checks = {}
            for row in final:
                for name, passed in row["checks"].items():
                    counts = checks.setdefault(name, [0, 0])
                    if passed is not None:
                        counts[0] += int(passed)
                        counts[1] += 1
            summaries.append(
                {
                    "stage": stage,
                    "arm": arm,
                    "solve_seconds": sums["solve_seconds"] if cumulative else None,
                    "aa_input_equivalent_tokens": round(tokens * factor, 2) if cumulative else None,
                    "accepted": sum(r["accepted"] for r in final),
                    "completed": len(final),
                    "planned": len(jobs),
                    "invalid_or_interrupted": invalid,
                    "checks_passed_and_attempted": checks,
                    "usage": sums if cumulative else None,
                }
            )
    result = {
        "common_preparation_seconds": data["common_preparation_seconds"],
        "observed": summaries,
    }
    write_json(dest / "summary.json", result)
    print(json.dumps(result, indent=2))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    subs = parser.add_subparsers(dest="command", required=True)
    prep = subs.add_parser("prepare")
    prep.add_argument("--image", default="ubuntu:24.04")
    prep.add_argument(
        "--blocks",
        type=int,
        choices=range(1, 7),
        default=6,
        help="paired blocks of three starters and two stages",
    )
    run = subs.add_parser("run")
    run.add_argument("--execute", action="store_true")
    run.add_argument("--first-block", action="store_true")
    for p in (prep, run, subs.add_parser("report")):
        p.add_argument("destination", type=Path)
    args = parser.parse_args()
    dest = args.destination.resolve()
    if args.command == "prepare":
        prepare(dest, args.image, args.blocks)
        return
    data = read_campaign(dest)
    if args.command == "report":
        report(dest, data)
        return
    jobs = data["plan"][:3] if args.first_block else data["plan"]
    if not args.execute:
        print(json.dumps(jobs, indent=2))
        return
    with (dest / "run.lock").open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        if protocol() != data["implementation"] or any(
            sha(dest / name) != data["environment"][key]
            for name, key in (
                ("exordio.tar", "exordio_sha256"),
                ("dependencies.tar", "dependencies_sha256"),
                ("boundary-control.json", "boundary_control_sha256"),
            )
        ):
            raise ValueError("frozen protocol or seed changed; prepare a new campaign")
        for job in jobs:
            for stage in (1, 2):
                print(job["id"], stage, flush=True)
                perform(dest, data, job, stage)
        report(dest, data)


if __name__ == "__main__":
    main()
