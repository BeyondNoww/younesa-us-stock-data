# younesa-mcp

Connect Claude, ChatGPT, Cursor, Codex, Windsurf, VS Code or any MCP client to [Younesa](https://younesa.com), the hosted MCP server for US SEC EDGAR filings, XBRL financial statements, point-in-time restatements, ratios, screener, ownership filings, daily prices, US economic series, and GPU rental prices.

**The server runs at `https://mcp.younesa.com/mcp`** (Streamable HTTP, OAuth sign-in in the browser, free plan with 500 requests/month, no card). If your AI client accepts a remote server URL, connect directly to that URL and sign in. If your client can only launch a local command, `younesa-mcp proxy` bridges stdio to the hosted server using `YOUNESA_API_KEY` (or `--sandbox` for the zero-auth 25-company sandbox at `https://younesa.com/mcp/`).

> **Information and analysis only.** Younesa returns factual data and mechanically computed ratios from public filings and market feeds. It does not issue buy/sell calls, target prices, or investment advice.

## Install

```bash
pip install younesa-mcp
# or run without installing globally:
uvx younesa-mcp check
```

Requires Python 3.9 or newer. Zero third-party runtime dependencies.

## Commands

```bash
younesa-mcp config claude-code   # print the connection snippet for a client
younesa-mcp check                # confirm the hosted endpoint answers
younesa-mcp tools                # list the tool names it advertises
younesa-mcp proxy                # local stdio server (needs YOUNESA_API_KEY)

# Zero-auth 25-company sandbox (no sign-in or API key):
younesa-mcp check --sandbox
younesa-mcp tools --sandbox
younesa-mcp proxy --sandbox
```

Supported `config` targets: `claude`, `claude-code`, `codex`, `chatgpt`, `cursor`, `vscode`, `windsurf`, `generic`, `sandbox`, `stdio`.

## Local stdio configuration (for command-only clients)

Create an API key at https://younesa.com/account/, then add:

```json
{
  "mcpServers": {
    "younesa": {
      "command": "younesa-mcp",
      "args": ["proxy"],
      "env": { "YOUNESA_API_KEY": "<your Younesa API key>" }
    }
  }
}
```

## Links

- Website & docs: https://younesa.com/docs/integrations/mcp-server/
- Official MCP Registry: https://registry.modelcontextprotocol.io/v0/servers/com.younesa%2Fmcp/versions/latest
- Glama connector: https://glama.ai/mcp/connectors/com.younesa/mcp
- Source & issues: https://github.com/BeyondNoww/younesa-us-stock-data

## License

MIT.
