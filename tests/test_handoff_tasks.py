"""Exercise the pilot's public launcher contract with real subprocesses."""

import subprocess
from pathlib import Path

from bench.handoff_tasks import check_probe


def run_shell(script):
    return subprocess.run(["bash", "-c", script], capture_output=True, check=False)


def test_python_launcher_receives_probe_arguments() -> None:
    probe = ("library", """$PY -c 'print([3, 1])'""", [3, 1])
    assert check_probe(run_shell, {"Python": "python", "CLI": "false"}, probe)
    assert not check_probe(run_shell, {"Python": "python -c 'print(123)'", "CLI": "false"}, probe)


def test_cli_error_requires_exit_stderr_and_empty_stdout(tmp_path: Path) -> None:
    probe = ("invalid", "reject invalid", True)

    def isolated_shell(script):
        return run_shell(script.replace("/tmp/", f"{tmp_path}/"))

    for body, expected in (
        ("echo invalid >&2; exit 2", True),
        ("echo invalid; exit 2", False),
        ("exit 2", False),
        ("echo invalid >&2; exit 1", False),
    ):
        command = f"bash -c '{body}' --"
        assert check_probe(isolated_shell, {"Python": "python", "CLI": command}, probe) is expected
