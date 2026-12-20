# US stock market data MCP server (SEC EDGAR filings)

[![Younesa MCP connector](https://glama.ai/mcp/connectors/com.younesa/mcp/badges/score.svg)](https://glama.ai/mcp/connectors/com.younesa/mcp)

**Younesa is a hosted MCP server and REST API for US company data.** It gives Claude, ChatGPT, Cursor, Claude Code, Windsurf and other MCP clients 25 read-only tools: financial statements as reported, ratios, filings with their text, segments, debt maturities, insider trades (Forms 3, 4, 5 and 144), holders above 5% (13D and 13G), 13F manager holdings, ETF and fund holdings (N-PORT), daily prices, returns, valuations, screens, US economic series and GPU rental prices. Every result carries its source filing and period. It returns evidence, never a buy or sell call.

You do not need a Bloomberg seat or a data-terminal subscription. Add the URL to your client, sign in once, and you are on the free plan.

- MCP endpoint (streamable HTTP): `https://mcp.younesa.com/mcp`
- REST API base: `https://mcp.younesa.com/v1`
- Website and docs: https://younesa.com and https://younesa.com/docs
- MCP Registry name: `com.younesa/mcp`
- Zero-auth demo (25 companies, no sign-in): `https://younesa.com/mcp/`
- Free plan, no card: https://younesa.com/pricing

> **Not investment advice.** Younesa provides data and mechanically computed measures from public filings and end-of-day prices. It does not issue recommendations, target prices or trading signals.

## Why use it

- **Filings, not summaries.** Statements come from SEC XBRL as filed. `get_printed_statement` returns a statement as printed, and `get_filing_section` returns the filing's own text.
- **Point in time.** `get_reported_facts` shows one figure as originally reported and as later restated, so a backtest does not use numbers the market had not seen.
- **Sourced and dated.** Each result states its period, source and caveats, so an assistant can cite the filing instead of guessing.
- **Ownership in one place.** Insiders, planned sales, 5% holders, 13F managers and fund holdings sit behind the same sign-in.
- **Built for agents.** Tool titles say when to use each tool, every tool is read-only, and `initialize` and `tools/list` are open so a client can inspect the server before signing in.
- **One account with DalalOS.** The same sign-in and API key also work on [DalalOS](https://dalalos.in), the Indian (NSE and BSE) equivalent.

## Connect

Younesa uses OAuth: add the URL, sign in once in the browser window your client opens, and you are done. The server URL is always:

```text
https://mcp.younesa.com/mcp
```

### Claude (claude.ai and Claude Desktop)

Install it from the [Claude connectors directory](https://claude.ai/plugins/id/plugin_01T19o4fjSPaanNg19Kc5Nmc), or open **Settings, Connectors, Add custom connector**, paste the URL above and choose **Connect**.

### Claude Code

```bash
claude mcp add --transport http younesa https://mcp.younesa.com/mcp
```

Then run `/mcp` inside Claude Code to finish the browser sign-in.

### ChatGPT

In ChatGPT open **Plugins, Create Plugin**, choose **Server URL**, enter `https://mcp.younesa.com/mcp`, select **OAuth**, create the plugin and complete the sign-in window. Then start a new chat and select it.

### Cursor

Add to `.cursor/mcp.json` (project) or `~/.cursor/mcp.json` (global), then choose OAuth when Cursor offers it:

```json
{
  "mcpServers": {
    "younesa": {
      "url": "https://mcp.younesa.com/mcp"
    }
  }
}
```

### VS Code

Add to `.vscode/mcp.json`:

```json
{
  "servers": {
    "younesa": {
      "type": "http",
      "url": "https://mcp.younesa.com/mcp"
    }
  }
}
```

### Gemini CLI

```bash
gemini extensions install https://github.com/BeyondNoww/younesa-us-stock-data
```

### Codex

```bash
codex mcp add younesa --url https://mcp.younesa.com/mcp
codex mcp login younesa
```

### Windsurf

Add to `~/.codeium/windsurf/mcp_config.json`. Windsurf names the remote-URL field `serverUrl`, not `url`:

```json
{
  "mcpServers": {
    "younesa": {
      "serverUrl": "https://mcp.younesa.com/mcp"
    }
  }
}
```

### Clients that need an API key

Some clients cannot run the OAuth sign-in. Create a key on https://younesa.com/account and send it as a Bearer token:

```json
{
  "mcpServers": {
    "younesa": {
      "type": "streamableHttp",
      "url": "https://mcp.younesa.com/mcp",
      "headers": { "Authorization": "Bearer <your Younesa API key>" }
    }
  }
}
```

Keep keys out of browsers, mobile apps and public repositories.

## Tools

| Tool | What it returns |
|---|---|
| `lookup_company` | Find a US company |
| `list_filings` | List SEC filings |
| `get_financial_statement` | Income, balance sheet, cash flow |
| `get_reported_facts` | One reported figure over time |
| `list_earnings_filings` | Earnings announcements filed |
| `list_ipo_filings` | IPO filings |
| `get_debt_maturities` | Debt due by year |
| `get_financial_ratios` | Financial ratios over time |
| `screen_companies` | Filter companies by figures |
| `search_economic_series` | Find US economic series |
| `get_economic_data` | US economic data over time |
| `get_gpu_rental_prices` | GPU rental prices |
| `get_insider_trades` | Insider trades (Forms 3, 4, 5) |
| `get_planned_insider_sales` | Planned insider sales (Form 144) |
| `get_large_shareholders` | Holders above 5% (13D, 13G) |
| `get_institutional_holdings` | Fund managers' holdings (13F) |
| `get_fund_holdings` | ETF and fund holdings (N-PORT) |
| `get_segments` | Segments, products, countries |
| `get_printed_statement` | A statement as printed |
| `get_filing_section` | Read a filing's text |
| `get_price_history` | Daily stock prices |
| `get_corporate_actions` | Stock splits and dividends |
| `get_price_returns` | Returns, volatility, technicals |
| `get_valuation` | Market cap and valuation multiples |
| `get_valuation_history` | Valuation multiples over time |

Tool descriptions and input schemas are served by the endpoint itself (`tools/list` needs no sign-in). A machine-readable list is in [`capabilities.json`](capabilities.json). Example questions are in [`examples/PROMPTS.md`](examples/PROMPTS.md).

## REST API

The same data is available as JSON over HTTPS for scripts and apps. Authenticate with `Authorization: Bearer <key>`.

```bash
curl -H "Authorization: Bearer $YOUNESA_API_KEY" \
  "https://mcp.younesa.com/v1/lookup?query=AAPL"

curl -H "Authorization: Bearer $YOUNESA_API_KEY" \
  "https://mcp.younesa.com/v1/companies/AAPL/statements?statement=income&period=annual"
```

Endpoint reference: https://younesa.com/docs/integrations/rest-api

## Python client and MCP CLI

This repository also ships two small MIT-licensed Python packages (ready for PyPI):

- [`python/`](python/) (`younesa`): REST client wrapping all 25 `/v1` endpoints on `https://mcp.younesa.com/v1`, plus `SandboxClient` for the zero-auth 25-company sandbox at `https://younesa.com/api/sandbox`.
- [`mcp-package/`](mcp-package/) (`younesa-mcp`): stdlib-only CLI (`config`, `check`, `tools`, `proxy`) and stdio-to-Streamable-HTTP bridge for `https://mcp.younesa.com/mcp` (and `--sandbox` for `https://younesa.com/mcp/`).

```bash
pip install younesa       # REST client (+ SandboxClient)
pip install younesa-mcp   # CLI snippets, check/tools, and stdio proxy
```

## Plans

| Plan | Price | Requests | Allowed use |
|---|---|---|---|
| Free | $0 | 500 a month | Personal |
| Starter | $15 a month | 3,000 a month | Internal |
| Launch | $35 a month | 25,000 a month | One product that displays the data |
| Scale | $99 a month | 100,000 a month | Three products |

Current prices and rights are on https://younesa.com/pricing. They are the source of truth if this table is out of date.

## Boundaries

- US-listed companies only. For India, use [DalalOS](https://dalalos.in).
- End-of-day prices. There are no intraday quotes.
- No media reporting, no analyst estimates, no ratings, no target prices.
- Read-only: no tool places orders or changes an account.

## Discovery files

| File | URL |
|---|---|
| Server card | https://younesa.com/.well-known/mcp/server-card.json |
| AI catalog | https://younesa.com/.well-known/ai-catalog.json |
| OAuth protected-resource metadata | https://mcp.younesa.com/.well-known/oauth-protected-resource |
| llms.txt | https://younesa.com/llms.txt |

## What is in this repository

This repository holds public integration material only: connection snippets, registry metadata and examples. The service is hosted separately at https://younesa.com and https://mcp.younesa.com.

## Support

Questions, bugs and data corrections: `hello@dalalos.in`, or open an issue here. Security reports go to the same address, see [SECURITY.md](SECURITY.md).

## License

MIT, see [LICENSE](LICENSE). The licence covers this repository's files, not the data. Data rights depend on your plan: https://younesa.com/pricing.
