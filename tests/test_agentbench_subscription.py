"""Check the host adapter using a synthetic Pydantic session."""

import asyncio
import json
from contextlib import asynccontextmanager
from types import SimpleNamespace

import pytest

pytest.importorskip("pydantic_ai_harness")
from pydantic_ai import RunUsage
from pydantic_ai.messages import (
    ModelMessagesTypeAdapter,
    ModelRequest,
    ModelResponse,
    ToolCallPart,
    ToolReturnPart,
)

from bench import subscription


@pytest.mark.parametrize("interrupted", [False, True])
def test_host_adapter_retains_original_and_scannable_log(tmp_path, monkeypatch, interrupted):
    raw = ModelMessagesTypeAdapter.dump_json(
        [
            ModelResponse(parts=[ToolCallPart("shell", '{"command":"pwd"}', "call-1")]),
            ModelRequest(
                parts=[
                    ToolReturnPart(
                        "shell", "/app", "call-1", outcome="failed" if interrupted else "success"
                    )
                ]
            ),
        ]
    )

    async def history(usage):
        usage.requests = 1
        usage.input_tokens = 20
        usage.cache_read_tokens = 5
        usage.output_tokens = 10
        yield None
        if interrupted:
            raise RuntimeError("synthetic interruption")

    @asynccontextmanager
    async def iterate(prompt, *, workspace, usage, usage_limits):
        assert prompt == "public brief" and workspace == "worker"
        assert usage_limits.request_limit is None
        usage_limits.check_before_request(RunUsage(requests=50))

        class Session:
            def __aiter__(self):
                return history(usage)

            def all_messages_json(self):
                return raw

        yield Session()

    def copy_instruction(_, output):
        output.write_text("public brief")
        return True

    monkeypatch.setattr(subscription, "check_context_root", lambda _: None)
    monkeypatch.setattr(subscription, "coding_workspace", lambda *_: "worker")
    monkeypatch.setattr(subscription, "coding_agent", lambda *_: SimpleNamespace(iter=iterate))
    usage = []
    solve = subscription.solve(
        SimpleNamespace(CONTAINER_INSTRUCTION_PATH="/public", ExecResult=lambda *_, **__: True),
        "model",
        "medium",
        SimpleNamespace(container_id="synthetic", cp_from=copy_instruction),
        limits=SimpleNamespace(max_agent_timeout_sec=10, stall_window_sec=0),
        out_dir=tmp_path,
        log_name="agent.log",
        usage=usage,
    )
    if interrupted:
        with pytest.raises(RuntimeError, match="synthetic interruption"):
            asyncio.run(solve)
    else:
        assert asyncio.run(solve)

    assert (tmp_path / "agent.log.pydantic.json").read_bytes() == raw
    call, result = map(json.loads, (tmp_path / "agent.log").read_text().splitlines())
    assert call == {
        "type": "function_call",
        "call_id": "call-1",
        "name": "shell",
        "arguments": '{"command":"pwd"}',
    }
    assert result == {
        "type": "tool_result",
        "tool_use_id": "call-1",
        "content": "/app",
        "is_error": interrupted,
    }
    assert usage == [
        {
            "complete": not interrupted,
            "model_responses": 1,
            "input_tokens": 20,
            "cache_read_tokens": 5,
            "output_tokens": 10,
            "total_tokens": 30,
        }
    ]
