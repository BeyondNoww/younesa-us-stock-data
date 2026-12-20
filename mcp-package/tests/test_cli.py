import io
import json
import urllib.error
from unittest.mock import MagicMock, patch

from younesa_mcp import MCP_URL, SANDBOX_MCP_URL
from younesa_mcp.cli import SNIPPETS, _parse_rpc_body, main
from younesa_mcp.proxy import Proxy


def _fake_http_response(body_bytes, content_type="application/json", status=200, headers=None):
    resp = MagicMock()
    resp.status = status
    resp.headers = {"content-type": content_type, **(headers or {})}
    resp.read.return_value = body_bytes
    resp.__enter__.return_value = resp
    resp.__exit__.return_value = False
    resp.__iter__.return_value = iter(body_bytes.splitlines(keepends=True))
    return resp


def test_all_config_snippets_print(capsys):
    for client in sorted(SNIPPETS):
        assert main(["config", client]) == 0
        out = capsys.readouterr().out
        if client == "sandbox":
            assert SANDBOX_MCP_URL in out
        else:
            assert MCP_URL in out or "younesa-mcp" in out


def test_parse_rpc_json_and_sse():
    raw_json = json.dumps({"jsonrpc": "2.0", "id": 1, "result": {"ok": True}}).encode("utf-8")
    assert _parse_rpc_body(raw_json, "application/json")["result"] == {"ok": True}

    raw_sse = (
        b"event: message\n"
        b'data: {"jsonrpc":"2.0","id":1,"result":{"tools":[{"name":"lookup_company"}]}}\n\n'
    )
    parsed = _parse_rpc_body(raw_sse, "text/event-stream; charset=utf-8")
    assert parsed["result"]["tools"][0]["name"] == "lookup_company"


def test_check_and_tools_commands(capsys):
    init_body = json.dumps(
        {
            "jsonrpc": "2.0",
            "id": 1,
            "result": {
                "protocolVersion": "2025-03-26",
                "serverInfo": {"name": "younesa", "version": "1.0.0"},
            },
        }
    ).encode("utf-8")
    tools_body = json.dumps(
        {
            "jsonrpc": "2.0",
            "id": 2,
            "result": {"tools": [{"name": "lookup_company"}, {"name": "list_filings"}]},
        }
    ).encode("utf-8")

    with patch(
        "younesa_mcp.cli.urllib.request.urlopen",
        side_effect=[_fake_http_response(init_body), _fake_http_response(tools_body)],
    ):
        assert main(["check"]) == 0
    out = capsys.readouterr().out
    assert "younesa 1.0.0" in out
    assert "2 tool names visible" in out

    with patch(
        "younesa_mcp.cli.urllib.request.urlopen",
        return_value=_fake_http_response(
            b"data: " + tools_body + b"\n\n",
            content_type="text/event-stream",
        ),
    ):
        assert main(["tools", "--sandbox"]) == 0
    assert capsys.readouterr().out.splitlines() == ["lookup_company", "list_filings"]


def test_proxy_forwards_json_and_tracks_session_and_version():
    proxy = Proxy(MCP_URL, api_key="secret-key")
    emitted = []
    proxy.emit = emitted.append

    reply = json.dumps(
        {
            "jsonrpc": "2.0",
            "id": 1,
            "result": {"protocolVersion": "2025-03-26", "serverInfo": {"name": "younesa"}},
        }
    ).encode("utf-8")
    msg = {"jsonrpc": "2.0", "id": 1, "method": "initialize"}
    with patch(
        "younesa_mcp.proxy.urllib.request.urlopen",
        return_value=_fake_http_response(reply, headers={"mcp-session-id": "sess-123"}),
    ) as mock_open:
        proxy.forward(json.dumps(msg).encode("utf-8"), msg)

    req = mock_open.call_args.args[0]
    assert req.get_header("Authorization") == "Bearer secret-key"
    assert proxy.session_id == "sess-123"
    assert proxy.protocol_version == "2025-03-26"
    assert emitted[0]["id"] == 1


def test_proxy_handles_401_error():
    proxy = Proxy(MCP_URL, api_key=None)
    emitted = []
    proxy.emit = emitted.append
    msg = {"jsonrpc": "2.0", "id": 7, "method": "tools/call"}
    err = urllib.error.HTTPError(MCP_URL, 401, "Unauthorized", {}, io.BytesIO(b""))
    with patch("younesa_mcp.proxy.urllib.request.urlopen", side_effect=err):
        proxy.forward(json.dumps(msg).encode("utf-8"), msg)

    assert emitted[0]["id"] == 7
    assert emitted[0]["error"]["code"] == -32001
    assert "YOUNESA_API_KEY" in emitted[0]["error"]["message"]
