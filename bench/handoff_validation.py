"""Model-free controls kept on the judge host and copied only into validation containers."""

import asyncio
import json
import shlex
import tarfile
from pathlib import Path
from secrets import token_hex
from tempfile import TemporaryDirectory

from pydantic_ai.models.function import DeltaToolCall, FunctionModel

from bench.handoff_env import container, docker, shell, snapshot
from bench.handoff_tasks import BRIEFS
from bench.run import write_json

RECORDS = """import csv
import io
import json
import sys
from pathlib import Path


def validate(text, *, format="jsonl"):
    if format == "csv":
        reader = csv.DictReader(io.StringIO(text))
        if not reader.fieldnames or reader.fieldnames.count("id") != 1:
            raise ValueError("id header")
        ids = []
        for row in reader:
            value = row["id"]
            if None in row or None in row.values() or not value.isascii() or not value.isdecimal():
                raise ValueError("invalid row")
            ids.append(int(value))
    elif format == "jsonl":
        ids = []
        for line in text.splitlines():
            if line.strip():
                row = json.loads(line)
                if not isinstance(row, dict) or "id" not in row:
                    raise ValueError("missing id")
                ids.append(row["id"])
    else:
        raise ValueError("format")
    if any(type(i) is not int or i <= 0 for i in ids) or len(set(ids)) != len(ids):
        raise ValueError("invalid IDs")
    return ids


if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser()
    parser.add_argument("--format", default="jsonl")
    parser.add_argument("path")
    args = parser.parse_args()
    try:
        print(json.dumps(validate(Path(args.path).read_text(), format=args.format)))
    except (ValueError, OSError, KeyError, TypeError) as exc:
        sys.exit(print(exc, file=sys.stderr) or 2)
"""

MANIFEST = """import hashlib
import json
import re
import sys
from pathlib import Path


def manifest(root):
    root = Path(root)
    if not root.is_dir():
        raise ValueError("root")
    return {p.relative_to(root).as_posix(): hashlib.sha256(p.read_bytes()).hexdigest()
            for p in sorted(root.rglob("*")) if p.is_file() and not p.is_symlink()}


def compare(old, new):
    for m in (old, new):
        if not isinstance(m, dict) or not all(
            isinstance(v, str) and re.fullmatch("[a-f0-9]{64}", v) for v in m.values()
        ):
            raise ValueError("invalid manifest")
    return {"added": sorted(new.keys()-old.keys()), "removed": sorted(old.keys()-new.keys()),
            "changed": sorted(k for k in old.keys() & new.keys() if old[k] != new[k])}


if __name__ == "__main__":
    try:
        if len(sys.argv) == 4 and sys.argv[1] == "compare":
            result = compare(*(json.loads(Path(p).read_text()) for p in sys.argv[2:]))
        else:
            result = manifest(sys.argv[1])
        print(json.dumps(result, sort_keys=True))
    except (ValueError, OSError) as exc:
        print(exc, file=sys.stderr)
        sys.exit(2)
"""


def put(cid, name, body):
    docker("exec", "-i", cid, "sh", "-c", 'cat > "$1"', "sh", name, input=body.encode())


def verify_container_boundary(inspect, closure):
    """Check the effective Docker configuration, including image-declared mounts."""
    host = inspect["HostConfig"]
    if (
        host["NetworkMode"] != "none"
        or host["Privileged"]
        or host["PidMode"] not in ("", "private")
        or host["IpcMode"] not in ("", "private", "shareable", "none")
        or any(host.get(key) for key in ("CapAdd", "Devices", "DeviceRequests"))
    ):
        raise ValueError("handoff container does not have the required network and host isolation")
    mounts = set()
    for mount in inspect["Mounts"]:
        if mount["Type"] == "tmpfs" and mount["Destination"] == "/run/pydantic-ai":
            continue
        if mount["Type"] != "bind" or mount["RW"] or mount["Source"] != mount["Destination"]:
            raise ValueError("unexpected mount in handoff container")
        mounts.add(mount["Source"])
    if mounts != set(closure):
        raise ValueError("handoff container does not have the expected Nix closure")


def validate_boundary(dest, env):
    """Exercise the real worker shell with public, host-only and evaluator-only canaries."""
    from bench.handoff import solve

    public_marker = token_hex(16)
    evaluator_marker = token_hex(16)
    evaluator_path = f"/tmp/handoff-evaluator-{token_hex(16)}"
    with TemporaryDirectory(prefix="boundary-", dir=dest) as temporary:
        control = Path(temporary).resolve()
        host_path = control / "host-only"
        host_path.write_text(token_hex(16))
        checks = (
            f'test "$(cat /app/public-control)" = {public_marker}'
            f" && test ! -e {shlex.quote(str(host_path))}"
            f" && test ! -e {evaluator_path}"
            " && test ! -S /var/run/docker.sock"
            " && touch /app/worker-confirmed"
        )
        requested = False

        async def boundary_shell(messages, info):
            nonlocal requested
            if requested:
                yield "done"
                return
            requested = True
            yield {0: DeltaToolCall(name="shell", json_args=json.dumps({"command": checks}))}

        with container(dest, env) as worker, container(dest, env) as evaluator:
            for cid in (worker, evaluator):
                inspected = docker("inspect", cid, capture_output=True, text=True)
                verify_container_boundary(json.loads(inspected.stdout)[0], env["closure"])
            put(worker, "/app/public-control", public_marker)
            put(evaluator, evaluator_path, evaluator_marker)
            shell(evaluator, f'test "$(cat {evaluator_path})" = {evaluator_marker}')
            result = asyncio.run(
                solve(
                    worker,
                    "Exercise the handoff isolation control.",
                    control,
                    {
                        "model": FunctionModel(stream_function=boundary_shell),
                        "effort": "medium",
                        "timeout_seconds": 60,
                        "request_limit": 3,
                    },
                )
            )
            if result["stop_reason"] != "completed":
                raise ValueError("handoff worker isolation control did not complete")
            shell(worker, "test -f /app/worker-confirmed")
            shell(evaluator, "test ! -e /app/worker-confirmed")
    write_json(
        dest / "boundary-control.json",
        {
            "image": env["image"],
            "network_mode": "none",
            "read_only_nix_mounts": len(env["closure"]),
            "worker_read_public_canary": True,
            "worker_denied_host_and_evaluator_canaries": True,
            "worker_docker_socket_absent": True,
            "evaluator_read_own_canary": True,
            "evaluator_worker_filesystems_separate": True,
        },
    )


def validate_judge(dest, env):
    from bench.handoff import grade, solve

    validate_boundary(dest, env)

    async def invalid_shell(messages, info):
        yield {0: DeltaToolCall(name="shell", json_args='{"path":"wrong-tool"}')}

    with container(dest, env) as cid:
        out = dest / "retry-control"
        out.mkdir()
        shell(cid, "mkdir -p .venv && touch uncommitted.py .venv/cache")
        row = asyncio.run(
            solve(
                cid,
                "Exercise the tool.",
                out,
                {
                    "model": FunctionModel(stream_function=invalid_shell),
                    "effort": "medium",
                    "timeout_seconds": 60,
                    "request_limit": 50,
                },
            )
        )
        if row["stop_reason"] != "tool_retries_exhausted":
            raise ValueError("model retry exhaustion did not preserve a gradable handoff")
        snapshot(cid, out / "source.tar")
        with tarfile.open(out / "source.tar") as archive:
            if archive.getnames() != ["uncommitted.py"]:
                raise ValueError("handoff lost uncommitted source or retained the virtualenv")
        put(
            cid,
            "pyproject.toml",
            """[build-system]
requires = ["setuptools", "wheel"]
build-backend = "setuptools.build_meta"
[project]
name = "packaging-control"
version = "0.1.0"
[tool.setuptools]
py-modules = ["uncommitted"]
""",
        )
        shell(
            cid,
            "uv venv .backend-check && uv pip install --python .backend-check/bin/python -e ."
            " && .backend-check/bin/python -I -c 'import uncommitted'",
        )

    for task in BRIEFS:
        module, source, test = (
            ("recordcheck", RECORDS, 'assert product.validate("") == []')
            if task == "records"
            else ("filemanifest", MANIFEST, 'assert product.compare({}, {})["added"] == []')
        )
        with container(dest, env) as cid:
            docs = (
                "Setup: `python -m venv --without-pip .venv`\n"
                "Test: `.venv/bin/python test_product.py`\n"
                f"Python: `.venv/bin/python`\nCLI: `.venv/bin/python -m {module}`\n"
            )
            put(cid, "README.md", docs)
            put(cid, module + ".py", source)
            put(cid, "test_product.py", f"import {module} as product\n{test}\n")
            checks = grade(cid, task, 2)
            if not all(checks.values()):
                raise ValueError(f"reference submission failed: {task} {checks}")
            put(
                cid,
                "README.md",
                docs.replace("CLI: `.venv/bin/python -m", "CLI: `.venv/bin/missing -m"),
            )
            if grade(cid, task, 1)["cli"]:
                raise ValueError("judge accepted a broken CLI")
            put(
                cid,
                "README.md",
                docs.replace("python -m venv --without-pip .venv", "/old/venv/bin/python -V"),
            )
            if grade(cid, task, 1)["clean_install"]:
                raise ValueError("judge accepted missing installation")
            put(cid, "README.md", docs)
            put(cid, "test_product.py", 'assert "Hello" == "Hello"\n')
            put(
                cid,
                module + ".py",
                source.replace("return ids", "return []").replace(
                    "hashlib.sha256(p.read_bytes())", "hashlib.sha256(b'')"
                ),
            )
            checks = grade(cid, task, 2)
            if not checks["project_tests"] or checks["cli"]:
                raise ValueError("stage-one regression escaped independent checks")
