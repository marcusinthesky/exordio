"""Run the Bun development variants in disposable offline containers."""

import argparse
import asyncio
import contextlib
import fcntl
import random
import subprocess
from pathlib import Path

from bench.bun.checks import CHECKS
from bench.bun.controls import verify_controls
from bench.handoff import solve
from bench.handoff_env import docker, sha, shell
from bench.run import UPSTREAM_COMMIT, digest, read_campaign, write_json

HERE = Path(__file__).resolve().parent
CASES = {"pathsel": "case011", "prosecheck": "case016", "membundle": "case013"}
ARMS = ("blank", "native", "exordio")
IMAGE = "sha256:9c7f200c07e3d4a03e7249d2c16bf66a51120fb876aa2242cf31451412543289"


@contextlib.contextmanager
def workspace(config):
    mounts = []
    for name in config["closure"]:
        path = Path(name)
        if path.parent != Path("/nix/store") or not path.exists():
            raise ValueError(f"missing pinned tool {path}")
        mounts.extend(["--mount", f"type=bind,src={path},dst={path},readonly"])
    cid = docker(
        "run",
        "-d",
        "--pull",
        "never",
        "--network",
        "none",
        "--cap-drop",
        "ALL",
        "--security-opt",
        "no-new-privileges",
        "--memory",
        "2g",
        "--pids-limit",
        "256",
        "--label",
        "ai.pydantic.workspace=true",
        "--tmpfs",
        "/run/pydantic-ai",
        "-w",
        "/app",
        "-e",
        "PATH=" + config["path"],
        *mounts,
        config["image"],
        "sleep",
        "infinity",
        capture_output=True,
        text=True,
    ).stdout.strip()
    try:
        shell(cid, "mkdir /consumer && git init -q")
        yield cid
    finally:
        docker("rm", "-f", cid, capture_output=True)


def unpack(cid, archive):
    with archive.open("rb") as stream:
        docker("exec", "-i", cid, "tar", "--no-same-owner", "-xzf", "-", "-C", "/app", stdin=stream)


def grade(cid, task):
    def run(command):
        return shell(cid, "cd /consumer && " + command, check=False, timeout=90)

    return dict(CHECKS[task](run))


def source_hashes():
    files = [
        *HERE.glob("*.py"),
        *HERE.glob("controls/*.ts"),
        HERE.parent / "handoff.py",
        HERE.parent / "handoff_env.py",
        HERE.parent / "subscription.py",
    ]
    return {str(p.relative_to(HERE.parent)): sha(p) for p in files}


def prepare(dest, upstream, tool_roots):
    if (dest / "campaign.json").exists():
        raise ValueError("use a fresh destination")
    roots = [str(Path(p).resolve(strict=True)) for p in tool_roots]
    closure = subprocess.check_output(["nix-store", "-qR", *roots], text=True).splitlines()
    config = {
        "model": "openai-codex:gpt-6-luna",
        "effort": "medium",
        "timeout_seconds": 1200,
        "request_limit": 80,
        "image": IMAGE,
        "closure": sorted(set(closure)),
        "path": ":".join(p + "/bin" for p in roots) + ":/usr/bin:/bin",
        "source_revision": UPSTREAM_COMMIT,
        "sources": source_hashes(),
        "archives": {arm: sha(dest / f"{arm}.tgz") for arm in ARMS[1:]},
        "prompts": {},
        "plan": [],
    }
    for task, case in CASES.items():
        docs = [
            subprocess.check_output(
                [
                    "git",
                    "-C",
                    upstream,
                    "show",
                    f"{UPSTREAM_COMMIT}:benchmark/cases/{case}/public/{doc}.md",
                ],
                text=True,
            )
            for doc in ("Interface_Contract", "Full_PRD")
        ]
        config["prompts"][task] = (
            (HERE / f"{task}.md").read_text()
            + "\nUse Bun and the supplied offline environment. Write product code in TypeScript. "
            "Implement the behavior yourself. The following are upstream public documents. "
            "The adaptation above takes precedence for language, scope, and entry points.\n"
            + "\n".join(docs)
        )
    rng = random.Random(42)
    for repeat in range(1, 4):
        block = [(t, a, repeat) for t in ("pathsel", "prosecheck") for a in ARMS]
        rng.shuffle(block)
        config["plan"].extend(block)
    for repeat in range(1, 4):
        arms = list(ARMS)
        rng.shuffle(arms)
        config["plan"].extend(("membundle", a, repeat) for a in arms)
    controls = {}
    for arm in ARMS:
        with workspace(config) as cid:
            if arm != "blank":
                unpack(cid, dest / f"{arm}.tgz")
            shell(
                cid,
                "test ! -e /tests && test ! -e /var/run/docker.sock "
                "&& test ! -e /opt/exordio-starter.tar",
            )
            shell(
                cid,
                'test -z "$(ls /sys/class/net | grep -vx lo)" && bun --version && make --version',
            )
            if arm == "exordio":
                shell(cid, "cd src/typescript && bun test")
            elif arm == "native":
                shell(
                    cid, "test -f bun.lock && test -d node_modules/@types/bun && bun run index.ts"
                )
            for task in CASES:
                shell(cid, "rm -rf /consumer/node_modules")
                empty = grade(cid, task)
                if any(empty.values()):
                    raise ValueError(f"unexpected seed success: {arm} {task} {empty}")
                controls[f"{arm}/{task}"] = empty
            for task in CASES:
                # These writes are confined to the disposable, model-free control container.
                controls[f"{arm}/{task}/canaries"] = verify_controls(cid, task, grade)
    write_json(dest / "controls.json", controls)
    write_json(dest / "campaign.json", config)
    (dest / "campaign.sha256").write_text(digest(config) + "\n")


def execute(dest):
    config = read_campaign(dest)
    if config["sources"] != source_hashes():
        raise ValueError("Bun runner changed")
    for arm, expected in config["archives"].items():
        if sha(dest / f"{arm}.tgz") != expected:
            raise ValueError("starter archive changed")
    for task, arm, repeat in config["plan"]:
        out = dest / "runs" / f"{task}-{arm}-{repeat}"
        if (out / "result.json").exists():
            continue
        out.mkdir(parents=True)
        print("Running", out.name, flush=True)
        with workspace(config) as cid:
            if arm != "blank":
                unpack(cid, dest / f"{arm}.tgz")
            usage = asyncio.run(solve(cid, config["prompts"][task], out, config))
            write_json(out / "usage.json", usage)
            with (out / "submission.tgz").open("xb") as stream:
                docker(
                    "exec",
                    cid,
                    "tar",
                    "czf",
                    "-",
                    "--exclude=.git",
                    "-C",
                    "/app",
                    ".",
                    stdout=stream,
                )
        with workspace(config) as cid:
            unpack(cid, out / "submission.tgz")
            scores = grade(cid, task)
        write_json(
            out / "result.json",
            {
                "task": task,
                "arm": arm,
                "repeat": repeat,
                "checks": scores,
                "passed": all(scores.values()),
                "score": sum(scores.values()) / len(scores),
            },
        )


def main():
    parser = argparse.ArgumentParser()
    sub = parser.add_subparsers(dest="action", required=True)
    prep = sub.add_parser("prepare")
    prep.add_argument("dest", type=Path)
    prep.add_argument("upstream", type=Path)
    prep.add_argument("tool_roots", nargs="+")
    run = sub.add_parser("run")
    run.add_argument("dest", type=Path)
    args = parser.parse_args()
    if args.action == "prepare":
        prepare(args.dest, args.upstream, args.tool_roots)
    else:
        with (args.dest / "run.lock").open("a") as lock:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
            execute(args.dest)


if __name__ == "__main__":
    main()
