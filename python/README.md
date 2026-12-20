# younesa

Python client for [Younesa](https://younesa.com): US SEC EDGAR filings, item-level filing text, standardized and as-printed XBRL financial statements (`original` and `latest`), point-in-time restatements, ratios, screener, ownership filings, daily prices, US economic series, and GPU rental prices.

It wraps the Younesa REST API (`https://mcp.younesa.com/v1`) and includes `SandboxClient` for the zero-auth 25-company sandbox (`https://younesa.com/api/sandbox`). Every method returns the API's JSON unchanged, preserving period end dates, filing dates, SEC accession numbers, and source URLs.

- Get an API key (free tier, no card): https://younesa.com/account/
- REST reference: https://younesa.com/docs/integrations/rest-api/
- Pricing and data rights: https://younesa.com/pricing/
- Source and issues: https://github.com/BeyondNoww/younesa-us-stock-data/tree/main/python

> **Information and analysis only.** Younesa returns factual data and mechanically computed ratios from public filings and market feeds. It does not issue buy/sell calls, target prices, or investment advice.

## Install

```bash
pip install younesa            # needs only requests
pip install "younesa[pandas]"  # adds .to_frame()
```

Python 3.9 or newer.

## Quickstart (API key)

```python
from younesa import Client

c = Client()  # reads YOUNESA_API_KEY; or Client(api_key="...")
r = c.statements("AAPL", statement="income", period="annual", basis="latest", limit=3)
for p in r.rows("periods"):
    print(p["period_end"], p["lines"].get("revenue"))
```

## Zero-auth 25-company sandbox

Test real SEC EDGAR statements and restatements without creating an account:

```python
from younesa import SandboxClient

sb = SandboxClient()
restatements = sb.restatements("TSLA")
print(restatements.rows()[:2])
```

## Methods (`Client`)

| Method | REST route | Returns |
| --- | --- | --- |
| `lookup(query, limit)` | `GET /lookup` | Match US companies by ticker, SEC CIK or name |
| `filings(q, forms, date_from, date_to, limit, offset)` | `GET /companies/{q}/filings` | SEC filings list with accession numbers and URLs |
| `filing_text(q, item, report, accession, limit, offset)` | `GET /companies/{q}/filing-text` | Filing text by item (`1A`, `7`, `2.02`) |
| `earnings_filings(query, date_from, date_to, limit, offset)` | `GET /earnings-filings` | Recent earnings announcements filed |
| `ipo_filings(query, include_already_reporting, date_from, date_to, limit, offset)` | `GET /ipo-filings` | IPO registration filings |
| `statements(q, statement, period, basis, limit)` | `GET /companies/{q}/statements` | Standardized XBRL statements (`latest` or `original`) |
| `printed_statements(q, statement, report, accession, limit, offset)` | `GET /companies/{q}/statements/printed` | As-printed financial statement rows |
| `segments(q, breakdown, statement, concept, report, accession, limit, offset)` | `GET /companies/{q}/segments` | Segment, product and geographic breakdowns |
| `debt_maturities(q, reports, limit)` | `GET /companies/{q}/debt-maturities` | Debt due by year |
| `facts(q, concept, taxonomy, unit, period, versions, date_from, date_to, limit, offset)` | `GET /companies/{q}/facts` | Reported XBRL facts with version history |
| `ratios(q, period, basis, limit, offset)` | `GET /companies/{q}/ratios` | Mechanically computed financial ratios |
| `screen(filters, period, fields, sic, currency, period_end_from, sort_by, descending, limit, after)` | `GET /screener` | Filter US companies by financial figures |
| `insider_trades(q, role, report, codes, date_from, date_to, limit, offset)` | `GET /companies/{q}/insider-trades` | Insider trades (Forms 3, 4, 5) |
| `planned_sales(q, role, date_from, date_to, limit, offset)` | `GET /companies/{q}/planned-sales` | Planned insider sales (Form 144) |
| `large_shareholders(q, role, schedule, versions, date_from, date_to, limit, offset)` | `GET /companies/{q}/large-shareholders` | Holders above 5% (Schedules 13D, 13G) |
| `institutional_holdings(q, role, period, limit, offset)` | `GET /companies/{q}/institutional-holdings` | Institutional holdings (Form 13F) |
| `fund_holdings(q, role, report_date, limit, offset)` | `GET /funds/{q}/holdings` | ETF and fund holdings (Form N-PORT) |
| `economic_series(query, category, limit, offset)` | `GET /economy/series` | Search US economic series |
| `economic_data(series, date_from, date_to, as_of, vintages, compute, limit, offset)` | `GET /economy/observations` | US economic observations and vintages |
| `gpu_prices(gpu, provider, kind, date_from, date_to, limit, offset)` | `GET /gpu-prices` | CC BY 4.0 GPU rental prices |
| `prices(q, date_from, date_to, adjusted, source, ticker, limit, offset)` | `GET /companies/{q}/prices` | Daily end-of-day stock prices |
| `corporate_actions(q, kind, date_from, date_to, ticker, limit, offset)` | `GET /companies/{q}/corporate-actions` | Stock splits and dividends |
| `returns(q, as_of, source, ticker)` | `GET /companies/{q}/returns` | Trailing returns, volatility and technical measures |
| `valuation(q, period, as_of, source, ticker)` | `GET /companies/{q}/valuation` | Market cap and valuation multiples |
| `valuation_history(q, frequency, date_from, date_to, source, ticker, limit, offset)` | `GET /companies/{q}/valuation-history` | Valuation multiples over time |
| `get(path, **params)`, `post(path, body)` | any `/v1` route | Direct escape hatch |

## License

MIT. The licence covers this package's source code, not the underlying data; data rights depend on your plan at https://younesa.com/pricing/.
