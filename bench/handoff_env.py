"""Disposable offline Docker workspaces with the rendered project's pinned tool closure."""

import hashlib
import json
import os
import shlex
import subprocess
import tarfile
import tempfile
import tomllib
from contextlib import contextmanager
from pathlib import Path

from copier import run_copy
from pydantic_ai.models.function import FunctionModel

from bench.run import ROOT
from bench.subscription import check_context_root, coding_agent, coding_workspace

ARMS = ("blank", "uv", "exordio")


def project_agent(model, effort):
    return coding_agent(
        model,
        effort,
        instructions="Product tests are an explicit deliverable in this task. "
        "Create them even if the starting repository has no tests.",
    )


def docker(*args, **kwargs):
    return subprocess.run(["docker", *args], check=True, **kwargs)


def shell(cid, command, *, check=True, timeout=120):
    # timeout runs inside the disposable container, including during grading.
    result = subprocess.run(
        [
            "docker",
            "exec",
            cid,
            "sh",
            "-c",
            'echo handoff-ready >&2; exec timeout "$1" bash -ec "$2"',
            "sh",
            str(timeout),
            command,
        ],
        capture_output=True,
        check=False,
        timeout=timeout + 15,
    )
    if not result.stderr.startswith(b"handoff-ready\n"):
        raise RuntimeError(f"Docker workspace unavailable: {result.stderr[-1000:]!r}")
    result.stderr = result.stderr.removeprefix(b"handoff-ready\n")
    if check and result.returncode:
        raise RuntimeError(
            f"{command} failed ({result.returncode}): "
            + result.stderr.decode(errors="replace")[-3000:]
        )
    return result


def sha(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def prepare_environment(dest, image):
    seed = dest / "seed"
    run_copy(
        str(ROOT),
        str(seed),
        vcs_ref="HEAD",
        defaults=True,
        quiet=True,
        data={"languages": ["python"], "agents": ["codex"], "workflows": [], "secrets": False},
    )
    with tarfile.open(dest / "exordio.tar", "w") as archive:
        for item in sorted(seed.iterdir()):
            archive.add(item, arcname=item.name)
    subprocess.run(["git", "init", "-qb", "main"], cwd=seed, check=True)
    subprocess.run(["devenv", "shell", "--", "true"], cwd=seed, check=True)
    profile = (seed / ".devenv/profile").resolve(strict=True)
    cache = dest / "uv-cache"
    subprocess.run(
        [str(profile / "bin/uv"), "sync", "--locked", "--all-packages"],
        cwd=seed / "src/python",
        check=True,
        env=os.environ | {"UV_CACHE_DIR": str(cache), "UV_PYTHON": str(profile / "bin/python")},
    )
    # A locked install can use a wheel URL without caching the index metadata
    # needed to resolve that same version after adding a workspace member.
    lock = tomllib.loads((seed / "src/python/uv.lock").read_text())
    pins = [
        f"{package['name']}=={package['version']}"
        for package in lock["package"]
        if "registry" in package["source"]
    ]
    # Conventional blank projects frequently use the setuptools build backend.
    # Make its build requirements available to every offline checkout too.
    backends = ["setuptools==82.0.1", "wheel==0.47.0"]
    with tempfile.TemporaryDirectory() as target:
        (Path(target) / "pyproject.toml").write_text(
            '[project]\nname = "cache-preparation"\nversion = "0"\n'
            f'requires-python = "{lock["requires-python"]}"\n'
            f"dependencies = {json.dumps(pins)}\n"
        )
        subprocess.run(
            [
                profile / "bin/uv",
                "lock",
                "--project",
                target,
                "--python",
                profile / "bin/python",
                "--cache-dir",
                cache,
                "--default-index",
                "https://pypi.org/simple",
            ],
            check=True,
        )
        subprocess.run(
            [
                profile / "bin/uv",
                "pip",
                "install",
                "--python",
                profile / "bin/python",
                "--cache-dir",
                cache,
                "--default-index",
                "https://pypi.org/simple",
                "--target",
                target,
                *backends,
            ],
            check=True,
        )
    subprocess.run(
        [profile / "bin/uv", "cache", "clean", "--cache-dir", cache, "example-core", "example-app"],
        check=True,
    )
    # Only dependency cache from this preparation; no host home or shared writable cache.
    with tarfile.open(dest / "dependencies.tar", "w") as archive:
        archive.add(cache, arcname="uv")
    base = docker(
        "image", "inspect", "--format", "{{.Id}}", image, capture_output=True, text=True
    ).stdout.strip()
    return {
        "image": base,
        "profile": str(profile),
        "closure": subprocess.check_output(
            ["nix-store", "-qR", str(profile)], text=True
        ).splitlines(),
        "dependencies_sha256": sha(dest / "dependencies.tar"),
        "exordio_sha256": sha(dest / "exordio.tar"),
        "uv": subprocess.check_output([profile / "bin/uv", "--version"], text=True).strip(),
        "extra_build_backends": backends,
    }


@contextmanager
def container(dest, env):
    mounts = []
    for path in env["closure"]:
        if Path(path).parent != Path("/nix/store") or not Path(path).exists():
            raise ValueError(f"unavailable Nix store input: {path}")
        mounts.extend(["--mount", f"type=bind,src={path},dst={path},readonly"])
    profile = env["profile"]
    cid = docker(
        "run",
        "-d",
        "--pull",
        "never",
        "--network",
        "none",
        "--memory",
        "3g",
        "--pids-limit",
        "512",
        "--label",
        "ai.pydantic.workspace=true",
        "--tmpfs",
        "/run/pydantic-ai",
        "-w",
        "/app",
        "-e",
        f"PATH={profile}/bin:/usr/local/bin:/usr/bin:/bin",
        "-e",
        f"UV_PYTHON={profile}/bin/python",
        "-e",
        "UV_OFFLINE=1",
        "-e",
        "UV_CACHE_DIR=/tmp/uv",
        "-e",
        "UV_PYTHON_DOWNLOADS=never",
        *mounts,
        env["image"],
        "sleep",
        "infinity",
        capture_output=True,
        text=True,
    ).stdout.strip()
    try:
        restore(cid, dest / "dependencies.tar", "/tmp")
        shell(cid, "git init -qb main")
        yield cid
    finally:
        docker("rm", "-f", cid, stdout=subprocess.DEVNULL)


def restore(cid, archive, target="/app"):
    with archive.open("rb") as stream:
        docker("exec", "-i", cid, "tar", "-xf", "-", "-C", target, stdin=stream)


def seed_arm(cid, dest, arm):
    if arm == "exordio":
        restore(cid, dest / "exordio.tar")
        shell(cid, "just setup")
    if arm == "uv":
        shell(
            cid,
            "uv init --app --name project --vcs none --no-workspace . "
            "&& uv lock && uv sync --locked",
        )
    shell(cid, "git add -A")


SNAPSHOT = r"""
import os, subprocess, sys, tarfile
from pathlib import Path
ignored = {'.git','.venv','.devenv','.direnv','.pydantic-ai-harness','__pycache__',
           '.pytest_cache','.ruff_cache','.pyrefly','dist','build'}
names = subprocess.check_output(['git','ls-files','-co','--exclude-standard','-z']).split(b'\0')
with tarfile.open(fileobj=sys.stdout.buffer, mode='w|') as archive:
    for raw in sorted(set(filter(None,names))):
        path = Path(os.fsdecode(raw))
        if ignored.intersection(path.parts) or path.suffix == '.pyc':
            continue
        if not path.parent.resolve().is_relative_to(Path('/app')):
            continue
        if path.is_symlink() or path.is_file():
            archive.add(path, arcname=str(path), recursive=False)
"""


def snapshot(cid, archive):
    with archive.open("xb") as stream:
        docker("exec", cid, "python", "-c", SNAPSHOT, stdout=stream)


def probe_context(cid, expected):
    """Exercise instruction composition and the Docker backend before any live model call."""
    check_context_root(cid)
    seen = []

    async def record(messages, info):
        seen.append(info.instructions or "")
        yield "ok"

    project_agent(FunctionModel(stream_function=record), "medium").run_sync(
        "Reply ok.", workspace=coding_workspace(cid)
    )
    if len(seen) != 1 or expected and seen[0].count(expected.strip()) != 1:
        raise ValueError("unexpected first model request instructions")
    return seen[0]


def preflight(dest, env):
    expected = (dest / "seed/.agents/AGENTS.md").read_text().strip()
    for arm in ARMS:
        with container(dest, env) as cid:
            seed_arm(cid, dest, arm)
            instructions = probe_context(cid, expected if arm == "exordio" else None)
            if (expected in instructions) != (arm == "exordio"):
                raise ValueError(f"instruction discovery failed for {arm}")
            if arm == "exordio":
                shell(cid, "just agents::check && just python::test")
                # Follow the adoption guide on the actual checkout, including a red test.
                shell(
                    cid,
                    "cd src/python/packages/example_core/tests && "
                    "sed -i 's/Hello, Ada!/Hello, ADA!/' test_greet.py",
                )
                focused = (
                    "cd src/python && uv run --offline --frozen --all-packages "
                    "pytest packages/example_core/tests"
                )
                red = shell(cid, focused, check=False)
                if red.returncode != 1 or b"Hello, ADA!" not in red.stdout:
                    raise ValueError("product test did not detect the missing behavior")
                shell(
                    cid,
                    """core=src/python/packages/example_core/src/example_core/__init__.py
sed -i 's/{cleaned}/{cleaned.upper()}/' "$core"
sed -i 's/Hello, Grace!/Hello, GRACE!/' src/python/apps/example_app/tests/*.py
test "$(just python::run Ada)" = "Hello, ADA!"
just check""",
                )
                shell(
                    cid,
                    """cd src/python
uv init --lib --build-backend hatch --vcs none --no-workspace packages/handoff-control
uv lock --offline
uv sync --offline --locked --all-packages
.venv/bin/python -I -c 'import handoff_control'""",
                )
            if arm == "blank":
                marker = "Repository instruction delivery fixture 4f21"
                shell(cid, f"echo {shlex.quote(marker)} > AGENTS.md")
                probe_context(cid, marker)
                shell(cid, "mv AGENTS.md /tmp/AGENTS.md && ln -s /tmp/AGENTS.md AGENTS.md")
                if marker in probe_context(cid, None):
                    raise ValueError("instruction link outside the checkout was accepted")
