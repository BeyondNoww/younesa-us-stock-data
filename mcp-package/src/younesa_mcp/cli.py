"""younesa-mcp: connection snippets, an endpoint check, and a stdio proxy for Younesa.

The MCP server runs at https://mcp.younesa.com/mcp. Clients that support remote
Streamable HTTP servers connect directly to that URL and sign in with OAuth.
``younesa-mcp proxy`` is for clients that can only launch a local command; it
forwards stdio JSON-RPC messages to the hosted server using YOUNESA_API_KEY
(or without a key when ``--sandbox`` targets https://younesa.com/mcp/).
"""

import argparse
import json
import sys
import urllib.request

from . import MCP_URL, SANDBOX_MCP_URL, __version__

CLAUDE_DIRECTORY_URL = "https://claude.ai/plugins/id/plugin_01T19o4fjSPaanNg19Kc5Nmc"
KEYS_URL = "https://younesa.com/account/"

SNIPPETS = {
    "claude": (
        f"Claude: install from {CLAUDE_DIRECTORY_URL}\n"
        "Or Settings -> Connectors -> Add custom connector -> paste the URL below -> Connect.\n"
        + MCP_URL
    ),
    "claude-code": f"claude mcp add --transport http younesa {MCP_URL}",
    "codex": f"codex mcp add younesa --url {MCP_URL}\ncodex mcp login younesa",
    "chatgpt": (
        "ChatGPT: Settings -> Apps & Connectors -> Create ->\n"
        f"Server URL {MCP_URL} -> OAuth -> sign in."
    ),
    "cursor": json.dumps({"mcpServers": {"younesa": {"url": MCP_URL}}}, indent=2),
    "vscode": json.dumps({"servers": {"younesa": {"type": "http", "url": MCP_URL}}}, indent=2),
    "windsurf": json.dumps({"mcpServers": {"younesa": {"serverUrl": MCP_URL}}}, indent=2),
    "generic": json.dumps({"mcpServers": {"younesa": {"url": MCP_URL}}}, indent=2),
    "sandbox": f"Zero-auth 25-company sandbox (6 tools, no sign-in):\nclaude mcp add --transport http younesa-sandbox {SANDBOX_MCP_URL}",
    "stdio": (
        "For clients that only launch a local command (Claude Desktop config file, Cline, ...).\n"
        f"Create an API key at {KEYS_URL}, then:\n"
        + json.dumps(
            {
                "mcpServers": {
                    "younesa": {
                        "command": "younesa-mcp",
                        "args": ["proxy"],
                        "env": {"YOUNESA_API_KEY": "<your Younesa API key>"},
                    }
                }
            },
            indent=2,
        )
    ),
}


def _parse_rpc_body(raw_bytes, content_type=""):
    text = raw_bytes.decode("utf-8")
    if content_type.lower().startswith("text/event-stream"):
        data_lines = []
        payload = None
        for line in text.splitlines():
            if line.startswith("data:"):
                data_lines.append(line[5:].lstrip())
            elif not line and data_lines:
                payload = json.loads("\n".join(data_lines))
                data_lines = []
        if data_lines:
            payload = json.loads("\n".join(data_lines))
        if payload is None:
            raise ValueError("empty event stream response")
        return payload
    return json.loads(text)


def _rpc(url, method, params=None, rpc_id=1):
    body = {"jsonrpc": "2.0", "id": rpc_id, "method": method}
    if params is not None:
        body["params"] = params
    req = urllib.request.Request(
        url,
        data=json.dumps(body).encode("utf-8"),
        headers={
            "content-type": "application/json",
            "accept": "application/json, text/event-stream",
            "user-agent": f"younesa-mcp/{__version__}",
        },
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=20) as resp:
        return _parse_rpc_body(resp.read(), resp.headers.get("content-type", ""))


def _target_url(args):
    return SANDBOX_MCP_URL if getattr(args, "sandbox", False) else MCP_URL


def cmd_config(args):
    print(SNIPPETS[args.client])
    return 0


def cmd_check(args):
    url = _target_url(args)
    info = _rpc(
        url,
        "initialize",
        {
            "protocolVersion": "2025-03-26",
            "capabilities": {},
            "clientInfo": {"name": "younesa-mcp", "version": __version__},
        },
    )["result"]
    tools = _rpc(url, "tools/list", rpc_id=2)["result"]["tools"]
    server = info.get("serverInfo", {})
    print(f"{url} answered: {server.get('name')} {server.get('version')}")
    auth_note = "no auth needed for the 25 sandbox companies" if args.sandbox else "tool calls need OAuth or YOUNESA_API_KEY"
    print(f"{len(tools)} tool names visible ({auth_note}).")
    return 0


def cmd_tools(args):
    url = _target_url(args)
    for tool in _rpc(url, "tools/list")["result"]["tools"]:
        print(tool["name"])
    return 0


def cmd_proxy(args):
    from .proxy import run

    return run(sandbox=args.sandbox)


def main(argv=None):
    parser = argparse.ArgumentParser(
        prog="younesa-mcp",
        description="Connect an MCP client to Younesa, the hosted MCP server for US SEC EDGAR filings and stock data.",
    )
    parser.add_argument("--version", action="version", version=__version__)
    sub = parser.add_subparsers(dest="command", required=True)

    p_cfg = sub.add_parser("config", help="print the connection snippet for a client")
    p_cfg.add_argument("client", choices=sorted(SNIPPETS))
    p_cfg.set_defaults(func=cmd_config)

    p_check = sub.add_parser("check", help="check that the hosted endpoint answers")
    p_check.add_argument("--sandbox", action="store_true", help="target the zero-auth 25-company sandbox")
    p_check.set_defaults(func=cmd_check)

    p_tools = sub.add_parser("tools", help="list the tool names the server advertises")
    p_tools.add_argument("--sandbox", action="store_true", help="target the zero-auth 25-company sandbox")
    p_tools.set_defaults(func=cmd_tools)

    p_proxy = sub.add_parser(
        "proxy",
        help="run as a local stdio MCP server that forwards to Younesa (uses YOUNESA_API_KEY unless --sandbox)",
    )
    p_proxy.add_argument("--sandbox", action="store_true", help="forward to the zero-auth 25-company sandbox")
    p_proxy.set_defaults(func=cmd_proxy)

    args = parser.parse_args(argv)
    url = _target_url(args)
    try:
        return args.func(args)
    except OSError as exc:
        print(f"could not reach {url}: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
