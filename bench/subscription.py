"""Host-side coding agent for a Zero2Repo solve round."""

import asyncio
import json
import time
from pathlib import Path

from pydantic_ai import Agent, RunUsage, UsageLimits
from pydantic_ai.workspaces import WorkspaceRef
from pydantic_ai_harness.coder import Coder
from pydantic_ai_harness.docker_sandbox import DockerSandboxBackend
from pydantic_ai_harness.repo_context import RepoContext


def scanner_events(raw: bytes):
    """Project Pydantic messages onto the pinned native scanner's event format."""
    for message in json.loads(raw):
        for part in message["parts"]:
            kind = part["part_kind"]
            if kind == "tool-call":
                yield {
                    "type": "function_call",
                    "call_id": part["tool_call_id"],
                    "name": part["tool_name"],
                    "arguments": part["args"],
                }
            elif kind in ("tool-return", "retry-prompt") and part.get("tool_call_id"):
                yield {
                    "type": "tool_result",
                    "tool_use_id": part["tool_call_id"],
                    "content": part["content"],
                    "is_error": kind == "retry-prompt"
                    or part.get("outcome", "success") != "success",
                }


def write_transcript(path: Path, raw: bytes) -> None:
    path.with_name(f"{path.name}.pydantic.json").write_bytes(raw)
    with path.open("w", encoding="utf-8") as stream:
        for event in scanner_events(raw):
            stream.write(json.dumps(event) + "\n")


def coding_agent(model, effort, *, instructions=None):
    context = RepoContext(walk_up="repo_root", autoload_symlink_roots=("/app/.agents",))
    return Agent(
        model,
        capabilities=[
            Coder(
                repo_context=context,
                sub_agents=False,
                unrestricted_filesystem=True,
                instructions=instructions,
            )
        ],
        model_settings={"openai_reasoning_effort": effort},
    )


def coding_workspace(container_id, env=None):
    return DockerSandboxBackend(
        ref=WorkspaceRef(provider="docker", id=container_id), working_dir="/app", env=env
    )


def check_context_root(container_id):
    # Git checkouts may contain symlinks. Authorize only the checkout's own directory.
    import subprocess

    subprocess.run(
        [
            "docker",
            "exec",
            container_id,
            "sh",
            "-ec",
            'test "$(realpath -m /app/.agents)" = /app/.agents',
        ],
        check=True,
    )


async def solve(
    runner,
    model,
    effort,
    container,
    *,
    limits,
    out_dir,
    log_name,
    wall_timeout_sec=None,
    abort=None,
    usage,
    env=None,
):
    started = time.monotonic()
    check_context_root(container.container_id)
    workspace = coding_workspace(container.container_id, env)
    agent = coding_agent(model, effort)
    prompt = Path(out_dir, "current-instruction.md")
    if not container.cp_from(runner.CONTAINER_INSTRUCTION_PATH, prompt):
        raise RuntimeError("could not read native solve instruction")
    run_usage = RunUsage()
    last_activity = started

    async def run():
        nonlocal last_activity
        async with agent.iter(
            prompt.read_text(),
            workspace=workspace,
            usage=run_usage,
            usage_limits=UsageLimits(request_limit=None),
        ) as session:
            try:
                async for _ in session:
                    last_activity = time.monotonic()
            finally:
                write_transcript(Path(out_dir, log_name), session.all_messages_json())

    task = asyncio.create_task(run())
    deadline = started + (wall_timeout_sec or limits.max_agent_timeout_sec)
    completed = False
    try:
        while not task.done():
            await asyncio.wait([task], timeout=1)
            now = time.monotonic()
            stopped = abort is not None and abort.is_set()
            stalled = bool(
                limits.stall_window_sec and now - last_activity >= limits.stall_window_sec
            )
            if not task.done() and (stopped or stalled or now >= deadline):
                return runner.ExecResult(
                    1,
                    timed_out=now >= deadline,
                    stall_killed=stalled,
                    aborted=stopped,
                    seconds=now - started,
                )
        await task
        completed = True
        return runner.ExecResult(0, seconds=time.monotonic() - started)
    finally:
        task.cancel()
        await asyncio.gather(task, return_exceptions=True)
        usage.append(
            {
                "complete": completed and bool(run_usage.requests),
                "model_responses": run_usage.requests,
                "input_tokens": run_usage.input_tokens,
                "cache_read_tokens": run_usage.cache_read_tokens,
                "output_tokens": run_usage.output_tokens,
                "total_tokens": run_usage.total_tokens,
            }
        )
