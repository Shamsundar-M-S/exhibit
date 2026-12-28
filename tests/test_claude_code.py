"""The Claude Code connection, against a stand-in program. No sign-in and no real model involved."""
import json
import subprocess
import sys

import pytest

from exhibit.guard import ReadOnlyViolation, read_only
from exhibit.providers import ClaudeCode, ProviderError

FAKE = """import json, sys
prompt = sys.stdin.read()
print(json.dumps({"is_error": "FAIL" in prompt, "result": "Not logged in" if "FAIL" in prompt else str(len(prompt)),
                  "modelUsage": {"helper": {"outputTokens": 1}, "served": {"outputTokens": 2}}, "total_cost_usd": 0.25, "usage": {"input_tokens": 5, "output_tokens": 2}}))
"""


@pytest.fixture
def claude(tmp_path, monkeypatch):
    fake, run, seen = tmp_path / "fake.py", subprocess.run, []
    fake.write_text(FAKE, "utf-8")
    p = ClaudeCode(program=sys.executable)
    monkeypatch.setattr(subprocess, "run", lambda cmd, **k: (seen.append(cmd), run([cmd[0], str(fake), *cmd[1:]], **k))[1])
    p.start("rules")
    return p, seen


def test_works_inside_the_read_only_guard(claude):
    p, seen = claude
    with read_only(network=True, programs=p.programs):
        first, second = p.send("one"), p.send("two")
    assert p.usage.list_price_usd == 0.5
    assert int(second) > int(first) and (p.usage.calls, p.usage.input_tokens, p.usage.model) == (2, 10, "served")
    assert seen[0][seen[0].index("--tools") + 1] == ""


def test_signed_out_is_a_clear_error(claude):
    with pytest.raises(ProviderError, match="Not logged in"):
        claude[0].send("FAIL")


def test_no_other_program_can_start():
    allowed = ("C:/somewhere/claude.exe",)
    with read_only(network=True, programs=allowed):
        for cmd in ([sys.executable, "-c", "pass"], [sys.executable, "-c", "pass", *allowed]):
            with pytest.raises(ReadOnlyViolation):
                subprocess.run(cmd)
