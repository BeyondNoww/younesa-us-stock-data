"""Bridge a stdio MCP client to the hosted Younesa Streamable HTTP server.

Some MCP clients can only launch a local command and talk over stdin/stdout.
This module reads JSON-RPC messages line by line from stdin, POSTs each one
to the hosted Streamable HTTP endpoint, and writes every reply back to stdout.
Authentication uses YOUNESA_API_KEY unless targeting the zero-auth sandbox.
"""

import json
import os
import sys
import threading
import urllib.error
import urllib.request

from . import MCP_URL, SANDBOX_MCP_URL, __version__

KEYS_URL = "https://younesa.com/account/"


class Proxy:
    def __init__(self, url, api_key=None):
        self.url = url
        self.api_key = api_key
        self.session_id = None
        self.protocol_version = None
        self._out = threading.Lock()
        self._err = threading.Lock()

    def log(self, text):
        with self._err:
            sys.stderr.write(f"younesa-mcp: {text}\n")
            sys.stderr.flush()

    def emit(self, payload):
        data = json.dumps(payload, separators=(",", ":")) + "\n"
        with self._out:
            sys.stdout.buffer.write(data.encode("utf-8"))
            sys.stdout.buffer.flush()

    def error_reply(self, msg_id, code, text):
        if msg_id is not None:
            self.emit({"jsonrpc": "2.0", "id": msg_id, "error": {"code": code, "message": text}})

    def headers(self):
        h = {
            "content-type": "application/json",
            "accept": "application/json, text/event-stream",
            "user-agent": f"younesa-mcp-proxy/{__version__}",
        }
        if self.api_key:
            h["authorization"] = f"Bearer {self.api_key}"
        if self.session_id:
            h["mcp-session-id"] = self.session_id
        if self.protocol_version:
            h["mcp-protocol-version"] = self.protocol_version
        return h

    def forward(self, raw, message):
        msg_id = message.get("id") if isinstance(message, dict) else None
        is_request = isinstance(message, dict) and "method" in message and msg_id is not None
        req = urllib.request.Request(self.url, data=raw, headers=self.headers(), method="POST")
        try:
            with urllib.request.urlopen(req, timeout=120) as resp:
                sid = resp.headers.get("mcp-session-id")
                if sid:
                    self.session_id = sid
                if resp.status == 202:
                    return
                ctype = resp.headers.get("content-type", "")
                if ctype.lower().startswith("text/event-stream"):
                    self.relay_sse(resp)
                else:
                    body = resp.read()
                    if body.strip():
                        self.relay_json(json.loads(body))
        except urllib.error.HTTPError as exc:
            if exc.code == 401:
                hint = (
                    "Younesa needs an API key for tool calls. Create one at "
                    f"{KEYS_URL} and set it as YOUNESA_API_KEY in this server's env."
                    if not self.api_key
                    else f"Younesa rejected the API key (401). Check YOUNESA_API_KEY or create a new key at {KEYS_URL}."
                )
                self.log(hint)
                if is_request:
                    self.error_reply(msg_id, -32001, hint)
                return
            detail = exc.read().decode("utf-8", "replace")[:300]
            self.log(f"HTTP {exc.code}: {detail}")
            if is_request:
                self.error_reply(msg_id, -32000, f"Younesa returned HTTP {exc.code}: {detail}")
        except (urllib.error.URLError, OSError, ValueError) as exc:
            self.log(f"request failed: {exc}")
            if is_request:
                self.error_reply(msg_id, -32000, f"Could not reach {self.url}: {exc}")

    def relay_json(self, payload):
        for item in payload if isinstance(payload, list) else [payload]:
            self.remember_version(item)
            self.emit(item)

    def relay_sse(self, resp):
        data_lines = []
        for raw_line in resp:
            line = raw_line.decode("utf-8").rstrip("\r\n")
            if line.startswith("data:"):
                data_lines.append(line[5:].lstrip())
            elif not line and data_lines:
                self.relay_json(json.loads("\n".join(data_lines)))
                data_lines = []
        if data_lines:
            self.relay_json(json.loads("\n".join(data_lines)))

    def remember_version(self, item):
        result = item.get("result") if isinstance(item, dict) else None
        if isinstance(result, dict) and "protocolVersion" in result and "serverInfo" in result:
            self.protocol_version = result["protocolVersion"]

    def run(self):
        if not self.api_key and self.url != SANDBOX_MCP_URL:
            self.log(f"YOUNESA_API_KEY is not set; tool calls will fail until you add a key from {KEYS_URL}.")
        workers = []
        for raw in sys.stdin.buffer:
            if not raw.strip():
                continue
            try:
                message = json.loads(raw)
            except ValueError:
                self.log("ignored a line that is not JSON")
                continue
            # Run initialize inline so protocolVersion is recorded before subsequent calls.
            if isinstance(message, dict) and message.get("method") == "initialize":
                self.forward(raw, message)
                continue
            worker = threading.Thread(target=self.forward, args=(raw, message), daemon=True)
            worker.start()
            workers.append(worker)
            workers = [w for w in workers if w.is_alive()]
        for worker in workers:
            worker.join(timeout=120)
        return 0


def run(sandbox=False):
    default_url = SANDBOX_MCP_URL if sandbox else MCP_URL
    url = os.environ.get("YOUNESA_MCP_URL", default_url)
    api_key = None if sandbox else (os.environ.get("YOUNESA_API_KEY", "").strip() or None)
    return Proxy(url, api_key).run()
