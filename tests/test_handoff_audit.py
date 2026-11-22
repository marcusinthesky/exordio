"""Verify saved-history measurements independently of any model call."""

import json
from pathlib import Path

import pytest

pytest.importorskip("pydantic_evals")
from bench.handoff_audit import paired_totals, trace_diagnostics


def test_trace_preserves_usage_and_distinguishes_edit_from_initial_read(tmp_path: Path) -> None:
    def response(name, args, cached):
        return {
            "kind": "response",
            "parts": [
                {"part_kind": "tool-call", "tool_name": name, "tool_call_id": name, "args": args}
            ],
            "usage": {"input_tokens": 20, "cache_read_tokens": cached, "output_tokens": 3},
        }

    path = tmp_path / "history.json"
    path.write_text(
        json.dumps(
            [
                {
                    "kind": "request",
                    "parts": [{"part_kind": "user-prompt", "content": "Implement the feature."}],
                    "instructions": '<context-file path="AGENTS.md">\nRules\n</context-file>',
                },
                response("read_file", '{"path":"README.md"}', 0),
                {
                    "kind": "request",
                    "parts": [
                        {
                            "part_kind": "tool-return",
                            "tool_name": "read_file",
                            "tool_call_id": "read_file",
                            "content": "README content",
                        }
                    ],
                },
                response("write_file", {"path": "product.py"}, 10),
                response("shell", {"command": "cd /app && just check"}, 14),
            ]
        )
    )
    actual = trace_diagnostics(path)
    assert (actual["calls"], actual["cached"], actual["uncached"], actual["output"]) == (
        3,
        24,
        36,
        9,
    )
    assert actual["model_request_of_first_file_edit"] == 2
    assert actual["explicit_read_paths"] == ["README.md"]
    assert actual["read_characters_by_path"] == {"README.md": 14}
    assert actual["loaded_instruction"]["path"] == "AGENTS.md"
    assert actual["shell_calls_requesting_just_check"] == 1


def test_matched_totals_count_only_comparable_trajectories() -> None:
    arms = ("blank", "uv", "exordio")
    plan = [
        {"task": "records", "rep": rep, "arm": a, "id": f"{a}-{rep}"}
        for rep in (1, 2)
        for a in arms
    ]
    row = {
        "solve_seconds": 4,
        "model_calls": 1,
        "cached_input": 20,
        "uncached_input": 15,
        "output": 5,
        "accepted": True,
    }
    rows = {f"{a}-{rep}/{stage}": row for a in arms for rep in (1, 2) for stage in (1, 2)}
    del rows["uv-2/2"]
    delivery, handoff = paired_totals(plan, rows)
    assert len(delivery["blocks"]) == 2
    assert handoff["blocks"] == [["records", 1]]
    for arm in handoff["arms"].values():
        assert arm["observed_mix_input_equivalent_tokens"] == 84
        assert (arm["solve_seconds"], arm["aa_input_equivalent_tokens"], arm["accepted"]) == (
            8,
            61.6,
            1,
        )
