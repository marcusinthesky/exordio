"""Summarize completed native and adapted development trials without reading private tests."""

import argparse
from collections import defaultdict
from pathlib import Path
from statistics import mean

from bench.run import read_campaign, read_json


def summarize(native, bun):
    groups = defaultdict(list)
    diagnostics = read_json(native / "summary.json")["cases"]
    for job in read_campaign(native)["plan"]:
        case, arm = job["case"], job["arm"]
        path = native / "runs" / job["id"] / "trial.json"
        group = groups[case, arm]
        if not path.exists():
            continue
        row = read_json(path)
        if not row["run_valid"] or row["judge_error"]:
            group.append(None)
            continue
        counts = diagnostics[case]["attempt_diagnostics"][job["id"]]["executed_tests"]
        usage = row["token_usage"]
        weighted = None
        if usage.get("complete"):
            weighted = sum(
                r["input_tokens"] - 0.9 * r["cache_read_tokens"] + 5 * r["output_tokens"]
                for r in usage["rounds"]
            )
        group.append(
            (
                row["reward"] == 1,
                counts["passed"] / counts["total"] if counts and counts["total"] else None,
                row["solve_seconds"],
                weighted,
                row["terminal_status"],
            )
        )
    for task, arm, repeat in read_campaign(bun)["plan"]:
        group = groups[task, arm]
        path = bun / "runs" / f"{task}-{arm}-{repeat}"
        if not (path / "result.json").exists():
            continue
        result = read_json(path / "result.json")
        usage = read_json(path / "usage.json")
        group.append(
            (
                result["passed"],
                result["score"],
                usage["solve_seconds"],
                usage["uncached_input"] + 0.1 * usage["cached_input"] + 5 * usage["output"],
                usage["stop_reason"],
            )
        )
    print(
        "| Task | Starter | Graded | Invalid | Early stop, graded | All pass | Mean score |"
        " Mean solve min | Mean weighted tokens |"
    )
    print("|---|---|---:|---:|---:|---:|---:|---:|---:|")
    for (task, arm), rows in sorted(groups.items()):
        valid = [r for r in rows if r is not None]
        scores = [r[1] for r in valid if r[1] is not None]
        tokens = [r[3] for r in valid if r[3] is not None]
        values = [
            task,
            arm,
            str(len(valid)),
            str(len(rows) - len(valid)),
            str(sum(r[4] != "completed" for r in valid)),
            str(sum(r[0] for r in valid)) if valid else "—",
            f"{mean(scores):.1%}" if scores else "—",
            f"{mean(r[2] for r in valid) / 60:.1f}" if valid else "—",
            f"{mean(tokens):,.0f}" if tokens else "—",
        ]
        print("| " + " | ".join(values) + " |")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("native", type=Path)
    parser.add_argument("bun", type=Path)
    args = parser.parse_args()
    summarize(args.native, args.bun)
