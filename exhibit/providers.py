"""Language model connections. A provider only has to answer `send(text)`.

Adding another model means adding one small class here. The investigation, the
tools, the verifier and the approval gate do not change.
"""
from __future__ import annotations

import json
import os
import shutil
import subprocess
import tempfile
from dataclasses import dataclass, field


class ProviderError(RuntimeError):
    pass


@dataclass
class Usage:
    model: str = ""
    calls: int = 0
    input_tokens: int = 0
    output_tokens: int = 0
    cache_read_tokens: int = 0
    cache_write_tokens: int = 0
    list_price_usd: float | None = None      # what the provider says this would cost at list price, when it says
    settings: dict = field(default_factory=dict)

    def as_dict(self) -> dict:
        return dict(self.__dict__)


class ClaudeAPI:
    """Claude through the official Anthropic SDK. Credentials come from the environment or `ant auth login`."""
    name, network, programs = "claude-api", True, ()

    def __init__(self, model: str = "claude-opus-5-6", effort: str = "medium", client=None):
        try:
            import anthropic
        except ImportError as e:
            raise ProviderError('the Anthropic SDK is not installed: python -m pip install -e ".[claude]"') from e
        self._sdk = anthropic
        self.client = client or anthropic.Anthropic()
        self.model, self.effort = model, effort
        self.usage = Usage(model=model, settings={"effort": effort, "max_tokens": 32000})
        self.messages: list[dict] = []

    def start(self, system: str) -> None:
        self.system, self.messages = system, []

    def send(self, text: str) -> str:
        self.messages.append({"role": "user", "content": text})
        sdk = self._sdk
        try:
            with self.client.messages.stream(model=self.model, max_tokens=32000, system=self.system, messages=self.messages,
                                             cache_control={"type": "ephemeral"}, output_config={"effort": self.effort}) as stream:
                reply = stream.get_final_message()
        except sdk.AuthenticationError as e:
            raise ProviderError("Claude rejected the credentials. Run `ant auth login` or set ANTHROPIC_API_KEY.") from e
        except sdk.RateLimitError as e:
            raise ProviderError("Claude's rate limit was reached. Wait a little and run again.") from e
        except sdk.APIStatusError as e:
            raise ProviderError(f"Claude returned an error: {e.message}") from e
        except sdk.APIConnectionError as e:
            raise ProviderError("Claude could not be reached. Check the network.") from e
        except TypeError as e:                             # the SDK raises this when no credential is configured
            raise ProviderError(f"No Claude credentials found. Run `ant auth login` or set ANTHROPIC_API_KEY. ({e})") from e
        u = self.usage
        u.calls += 1
        u.model = reply.model
        u.input_tokens += reply.usage.input_tokens
        u.output_tokens += reply.usage.output_tokens
        u.cache_read_tokens += reply.usage.cache_read_input_tokens or 0
        u.cache_write_tokens += reply.usage.cache_creation_input_tokens or 0
        if reply.stop_reason in ("refusal", "max_tokens"):
            raise ProviderError(f"Claude stopped early: {reply.stop_reason}")
        self.messages.append({"role": "assistant", "content": reply.content})   # unchanged, thinking blocks included
        return "".join(b.text for b in reply.content if b.type == "text")


class ClaudeCode:
    """Claude through a signed-in Claude Code install, with every one of its own tools switched off."""
    name, network = "claude-code", True

    def __init__(self, model: str = "claude-opus-5-6", effort: str = "medium", program: str | None = None):
        self.program = program or os.environ.get("EXHIBIT_CLAUDE") or shutil.which("claude") or os.environ.get("CLAUDE_CODE_EXECPATH")
        if not self.program:
            raise ProviderError("Claude Code was not found. Install it, or set EXHIBIT_CLAUDE to its full path.")
        self.programs = (self.program,)
        # Looked up now: the lookup writes a test file, which the read-only guard refuses later.
        self.cwd = tempfile.gettempdir()
        self.model, self.effort = model, effort
        self.usage = Usage(model=model, settings={"effort": effort, "built_in_tools": "none"})
        self.turns: list[tuple[str, str]] = []

    def start(self, system: str) -> None:
        self.system, self.turns = system, []

    def send(self, text: str) -> str:
        self.turns.append(("user", text))
        prompt = text if len(self.turns) == 1 else "\n\n".join(f"<{r}_turn>\n{t}\n</{r}_turn>" for r, t in self.turns) + "\n\nGive your next reply."
        cmd = [self.program, "-p", "--output-format", "json", "--model", self.model, "--effort", self.effort, "--tools", "",
               "--system-prompt", self.system, "--strict-mcp-config", "--safe-mode", "--no-session-persistence"]
        try:
            done = subprocess.run(cmd, input=prompt, capture_output=True, text=True, encoding="utf-8", timeout=600, cwd=self.cwd)
            out = json.loads(done.stdout)
        except FileNotFoundError as e:
            raise ProviderError(f"Claude Code was not found at {self.program}. Check EXHIBIT_CLAUDE.") from e
        except subprocess.TimeoutExpired as e:
            raise ProviderError("Claude Code did not answer within 10 minutes.") from e
        except json.JSONDecodeError as e:
            raise ProviderError(f"Claude Code gave no usable answer: {(done.stderr or done.stdout)[:200]}") from e
        if out.get("is_error"):
            raise ProviderError(f"Claude Code: {out.get('result')}")
        u, x = self.usage, out.get("usage", {})
        u.calls += 1
        used = out.get("modelUsage") or {}                 # a helper model may be listed too, so take the one that wrote the most
        u.model = max(used, key=lambda m: used[m].get("outputTokens", 0), default=self.model)
        if out.get("total_cost_usd") is not None:
            u.list_price_usd = round((u.list_price_usd or 0) + out["total_cost_usd"], 4)
        u.input_tokens += x.get("input_tokens", 0)
        u.output_tokens += x.get("output_tokens", 0)
        u.cache_read_tokens += x.get("cache_read_input_tokens", 0)
        u.cache_write_tokens += x.get("cache_creation_input_tokens", 0)
        self.turns.append(("assistant", out["result"]))
        return out["result"]


class Scripted:
    """Fixed replies, for tests. Never used for a published result."""
    name, network, programs = "scripted-test-double", False, ()

    def __init__(self, replies):
        self.replies, self.sent = list(replies), []
        self.usage = Usage(model="scripted-test-double")

    def start(self, system: str) -> None:
        self.system = system

    def send(self, text: str) -> str:
        self.sent.append(text)
        self.usage.calls += 1
        r = self.replies.pop(0)
        return r(text) if callable(r) else r if isinstance(r, str) else json.dumps(r)


PROVIDERS = {"claude": ClaudeAPI, "claude-code": ClaudeCode}
