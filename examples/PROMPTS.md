# Example prompts

Paste any of these into a client with Younesa connected. Each names the tool the assistant should reach for.

## Financials and filings

- "Show Apple's annual income statement for the last five years and tell me which filing each figure came from." (`get_financial_statement`)
- "Which risk factors did Nvidia add in its latest 10-K compared with the one before?" (`list_filings`, `get_filing_section`)
- "What did Microsoft report for revenue originally in fiscal 2022, and has it been restated since?" (`get_reported_facts`)
- "Break Alphabet's revenue down by segment and by country." (`get_segments`)
- "When does Tesla's debt come due, year by year?" (`get_debt_maturities`)

## Ownership

- "List insider buys and sells at Meta over the last 90 days." (`get_insider_trades`)
- "Who has filed to sell shares of Amazon under Form 144 recently?" (`get_planned_insider_sales`)
- "Which holders own more than 5% of JPMorgan?" (`get_large_shareholders`)
- "What did Berkshire Hathaway's latest 13F show, and what changed from the quarter before?" (`get_institutional_holdings`)
- "Which funds hold the most Netflix among their N-PORT filings?" (`get_fund_holdings`)

## Prices, valuation and screens

- "Compare Costco's price to earnings multiple today with its five-year range." (`get_valuation`, `get_valuation_history`)
- "Return, volatility and beta for AMD over the last year." (`get_price_returns`)
- "Find US companies with a gross margin above 60 percent and revenue growth above 20 percent." (`screen_companies`)

## Macro and other

- "Plot US CPI and the 10-year Treasury yield since 2020." (`search_economic_series`, `get_economic_data`)
- "What does it cost to rent an H100 per hour right now?" (`get_gpu_rental_prices`)
