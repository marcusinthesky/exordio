"""Exercise package resolution and each grader with synthetic conformance canaries."""

import shlex
from pathlib import Path

from bench.handoff_env import docker, shell


def verify_controls(cid, task, grade):
    source = Path(__file__).with_name("controls") / f"{task}.ts"
    if task == "pathsel":
        shell(
            cid,
            """printf '%s' '{"name":"pathsel","type":"module","exports":"./dist/index.js","""
            """"scripts":{"build":"bun build index.ts --outdir dist"}}' > package.json""",
        )
        entry = "/app/index.ts"
    elif task == "prosecheck":
        shell(cid, "mkdir -p scripts")
        entry = "/app/scripts/detect.ts"
    else:
        shell(
            cid,
            "printf '%s\\n' 'build:' '	@mkdir -p bin' "
            "'	@cp main.ts bin/membundle' '	@chmod +x bin/membundle' > Makefile",
        )
        entry = "/app/main.ts"

    def check():
        shell(cid, "rm -rf /consumer && mkdir /consumer")
        return grade(cid, task)

    shell(cid, f"rm -f {entry}")
    with source.open("rb") as stream:
        docker("exec", "-i", cid, "sh", "-c", f"cat > {entry}", stdin=stream)
    good = check()
    if not all(good.values()):
        raise ValueError(f"valid {task} canary failed: {good}")

    # A syntactically valid product with deliberately incorrect behavior.
    wrong = (
        "export function compile(){}; export function search(){return 100}"
        if task == "pathsel"
        else '#!/usr/bin/env bun\nconsole.log("{}")'
    )
    shell(cid, f"printf '%s\\n' {shlex.quote(wrong)} > {entry}")
    bad_behavior = check()
    if all(bad_behavior.values()):
        raise ValueError(f"incorrect {task} canary passed")
    shell(cid, f"rm -f {entry} && rm -rf dist bin")
    broken = check()
    if any(broken.values()):
        raise ValueError(f"broken entry {task} was accepted: {broken}")
    return {"valid": good, "wrong_behavior": bad_behavior, "broken_entry": broken}
