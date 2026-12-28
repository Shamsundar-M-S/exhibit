"""The Claude connection, against a local stand-in for the API. No key and no real model involved."""
import json
import threading
from http.server import BaseHTTPRequestHandler, HTTPServer

import pytest

anthropic = pytest.importorskip("anthropic")
from exhibit.providers import ClaudeAPI, ProviderError  # noqa: E402


@pytest.fixture
def api():
    seen, plan = [], {"stop": "end_turn", "code": 200}

    class H(BaseHTTPRequestHandler):
        def log_message(self, *a):
            pass

        def do_POST(self):
            seen.append(json.loads(self.rfile.read(int(self.headers["Content-Length"]))))
            if plan["code"] != 200:
                body = json.dumps({"type": "error", "error": {"type": "authentication_error", "message": "bad key"}}).encode()
                self.send_response(plan["code"])
                self.send_header("Content-Type", "application/json")
                self.send_header("Content-Length", str(len(body)))
                self.end_headers()
                return self.wfile.write(body)
            events = [("message_start", {"message": {"id": "m", "type": "message", "role": "assistant", "model": "served-model", "content": [], "stop_reason": None,
                                                     "stop_sequence": None, "usage": {"input_tokens": 100, "output_tokens": 1, "cache_read_input_tokens": 40}}}),
                      ("content_block_start", {"index": 0, "content_block": {"type": "text", "text": ""}}),
                      ("content_block_delta", {"index": 0, "delta": {"type": "text_delta", "text": '{"thought": "hi"}'}}),
                      ("content_block_stop", {"index": 0}),
                      ("message_delta", {"delta": {"stop_reason": plan["stop"], "stop_sequence": None}, "usage": {"output_tokens": 7}}), ("message_stop", {})]
            self.send_response(200)
            self.send_header("Content-Type", "text/event-stream")
            self.end_headers()
            for n, d in events:
                self.wfile.write(f"event: {n}\ndata: {json.dumps({'type': n, **d})}\n\n".encode())
    s = HTTPServer(("127.0.0.1", 0), H)
    threading.Thread(target=s.serve_forever, daemon=True).start()
    p = ClaudeAPI(client=anthropic.Anthropic(api_key="test", base_url=f"http://127.0.0.1:{s.server_port}", max_retries=0))
    p.start("rules")
    yield p, seen, plan
    s.shutdown()
    s.server_close()


def test_sends_history_and_counts_tokens(api):
    p, seen, _ = api
    assert p.send("one") == '{"thought": "hi"}'
    p.send("two")
    assert [m["role"] for m in seen[1]["messages"]] == ["user", "assistant", "user"]
    assert seen[0]["model"] == "claude-opus-5-6" and seen[0]["output_config"] == {"effort": "medium"} and "temperature" not in seen[0]
    assert (p.usage.calls, p.usage.input_tokens, p.usage.output_tokens, p.usage.cache_read_tokens, p.usage.model) == (2, 200, 14, 80, "served-model")


def test_refusal_and_bad_key_are_clear_errors(api):
    p, _, plan = api
    plan["stop"] = "refusal"
    with pytest.raises(ProviderError, match="refusal"):
        p.send("x")
    plan["code"] = 401
    with pytest.raises(ProviderError, match="credentials"):
        p.send("x")
