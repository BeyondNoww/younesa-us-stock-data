"""HTTP clients for the Younesa REST API (https://mcp.younesa.com/v1) and
zero-auth 25-company sandbox (https://younesa.com/api/sandbox).

Every method maps to one REST route using that route's own parameter names and
returns a :class:`~younesa.response.Response` holding the JSON body unchanged.
"""

import os
import time
from typing import Any, Dict, Mapping, Optional, Sequence, Union
from urllib.parse import quote

import requests

from ._version import __version__
from .errors import YounesaError, error_for_status, parse_retry_after
from .response import Response

DEFAULT_BASE_URL = "https://mcp.younesa.com/v1"
DEFAULT_SANDBOX_URL = "https://younesa.com/api/sandbox"
KEYS_URL = "https://younesa.com/account/"


def _quote_q(q: str) -> str:
    return quote(str(q), safe="")


def _clean_params(params: Mapping[str, Any]) -> Dict[str, Any]:
    out: Dict[str, Any] = {}
    for key, value in params.items():
        if value is None:
            continue
        if isinstance(value, bool):
            out[key] = "true" if value else "false"
        elif isinstance(value, (list, tuple)):
            if value:
                out[key] = ",".join(str(v) for v in value)
        else:
            out[key] = value
    return out


def _handle_response(resp: requests.Response) -> Response:
    try:
        body = resp.json()
    except ValueError:
        body = None
    headers = dict(resp.headers)
    if resp.status_code >= 400:
        message = None
        reason = None
        if isinstance(body, dict):
            message = body.get("error") or body.get("message") or body.get("detail")
            reason = body.get("reason_code")
        if not isinstance(message, str):
            message = (resp.text or resp.reason or "request failed").strip()[:500]
        cls = error_for_status(resp.status_code)
        raise cls(
            message,
            status=resp.status_code,
            reason_code=reason,
            body=body if isinstance(body, dict) else None,
            headers=headers,
        )
    if not isinstance(body, dict):
        body = {"data": body}
    return Response(body, headers=headers, status_code=resp.status_code)


class Client:
    """Younesa REST API client for ``https://mcp.younesa.com/v1``.

    >>> from younesa import Client
    >>> c = Client()  # reads YOUNESA_API_KEY
    >>> c.statements("AAPL", statement="income", period="annual")
    """

    def __init__(
        self,
        api_key: Optional[str] = None,
        *,
        base_url: Optional[str] = None,
        timeout: float = 30.0,
        max_retries: int = 2,
        max_retry_wait: float = 60.0,
        session: Optional[requests.Session] = None,
    ) -> None:
        key = api_key if api_key is not None else os.environ.get("YOUNESA_API_KEY")
        if not key:
            raise YounesaError(
                f"No API key. Pass api_key= or set YOUNESA_API_KEY. Create a free key at {KEYS_URL}"
            )
        self.base_url = (base_url or os.environ.get("YOUNESA_BASE_URL") or DEFAULT_BASE_URL).rstrip("/")
        self.timeout = timeout
        self.max_retries = max(0, int(max_retries))
        self.max_retry_wait = max_retry_wait
        self.session = session if session is not None else requests.Session()
        self.session.headers["Authorization"] = f"Bearer {key}"
        self.session.headers.setdefault("Accept", "application/json")
        self.session.headers["User-Agent"] = f"younesa-python/{__version__}"

    def __repr__(self) -> str:
        return f"Client(base_url={self.base_url!r})"

    def close(self) -> None:
        self.session.close()

    def __enter__(self) -> "Client":
        return self

    def __exit__(self, *exc: Any) -> None:
        self.close()

    # ------------------------------------------------------------------ core

    def get(self, path: str, **params: Any) -> Response:
        """GET any /v1 route."""
        return self._request("GET", path, params=params)

    def post(self, path: str, body: Optional[Mapping[str, Any]] = None) -> Response:
        """POST JSON to any /v1 route."""
        return self._request("POST", path, json_body=dict(body or {}))

    def _request(
        self,
        method: str,
        path: str,
        params: Optional[Mapping[str, Any]] = None,
        json_body: Optional[Mapping[str, Any]] = None,
    ) -> Response:
        url = self.base_url + "/" + path.lstrip("/")
        query = _clean_params(params or {})
        attempt = 0
        while True:
            resp = self.session.request(method, url, params=query, json=json_body, timeout=self.timeout)
            if resp.status_code == 429 and attempt < self.max_retries:
                wait = parse_retry_after(resp.headers.get("Retry-After") or resp.headers.get("retry-after"))
                wait = 1.0 if wait is None else wait
                if wait <= self.max_retry_wait:
                    attempt += 1
                    time.sleep(wait)
                    continue
            return _handle_response(resp)

    # -------------------------------------------------------------- companies

    def lookup(self, query: str, *, limit: Optional[int] = None) -> Response:
        """Find a US company by ticker, SEC CIK or name (``GET /lookup``)."""
        return self.get("/lookup", query=query, limit=limit)

    # ---------------------------------------------------------------- filings

    def filings(
        self,
        q: str,
        *,
        forms: Optional[Union[str, Sequence[str]]] = None,
        date_from: Optional[str] = None,
        date_to: Optional[str] = None,
        limit: Optional[int] = None,
        offset: Optional[int] = None,
    ) -> Response:
        """List SEC filings for a company (``GET /companies/{q}/filings``)."""
        return self.get(
            f"/companies/{_quote_q(q)}/filings",
            forms=forms,
            date_from=date_from,
            date_to=date_to,
            limit=limit,
            offset=offset,
        )

    def filing_text(
        self,
        q: str,
        *,
        item: Optional[str] = None,
        report: Optional[str] = None,
        accession: Optional[str] = None,
        limit: Optional[int] = None,
        offset: Optional[int] = None,
    ) -> Response:
        """Read a filing's text by item number (``GET /companies/{q}/filing-text``)."""
        return self.get(
            f"/companies/{_quote_q(q)}/filing-text",
            item=item,
            report=report,
            accession=accession,
            limit=limit,
            offset=offset,
        )

    def earnings_filings(
        self,
        *,
        query: Optional[str] = None,
        date_from: Optional[str] = None,
        date_to: Optional[str] = None,
        limit: Optional[int] = None,
        offset: Optional[int] = None,
    ) -> Response:
        """List recent earnings announcements filed (``GET /earnings-filings``)."""
        return self.get(
            "/earnings-filings",
            query=query,
            date_from=date_from,
            date_to=date_to,
            limit=limit,
            offset=offset,
        )

    def ipo_filings(
        self,
        *,
        query: Optional[str] = None,
        include_already_reporting: Optional[bool] = None,
        date_from: Optional[str] = None,
        date_to: Optional[str] = None,
        limit: Optional[int] = None,
        offset: Optional[int] = None,
    ) -> Response:
        """List IPO filings (``GET /ipo-filings``)."""
        return self.get(
            "/ipo-filings",
            query=query,
            include_already_reporting=include_already_reporting,
            date_from=date_from,
            date_to=date_to,
            limit=limit,
            offset=offset,
        )

    # ------------------------------------------------------------- financials

    def statements(
        self,
        q: str,
        *,
        statement: Optional[str] = None,
        period: Optional[str] = None,
        basis: Optional[str] = None,
        limit: Optional[int] = None,
    ) -> Response:
        """Standardized XBRL financial statements (``GET /companies/{q}/statements``)."""
        return self.get(
            f"/companies/{_quote_q(q)}/statements",
            statement=statement,
            period=period,
            basis=basis,
            limit=limit,
        )

    def printed_statements(
        self,
        q: str,
        *,
        statement: Optional[str] = None,
        report: Optional[str] = None,
        accession: Optional[str] = None,
        limit: Optional[int] = None,
        offset: Optional[int] = None,
    ) -> Response:
        """As-printed financial statement rows (``GET /companies/{q}/statements/printed``)."""
        return self.get(
            f"/companies/{_quote_q(q)}/statements/printed",
            statement=statement,
            report=report,
            accession=accession,
            limit=limit,
            offset=offset,
        )

    def segments(
        self,
        q: str,
        *,
        breakdown: Optional[str] = None,
        statement: Optional[str] = None,
        concept: Optional[str] = None,
        report: Optional[str] = None,
        accession: Optional[str] = None,
        limit: Optional[int] = None,
        offset: Optional[int] = None,
    ) -> Response:
        """Revenue and reporting segments (``GET /companies/{q}/segments``)."""
        return self.get(
            f"/companies/{_quote_q(q)}/segments",
            breakdown=breakdown,
            statement=statement,
            concept=concept,
            report=report,
            accession=accession,
            limit=limit,
            offset=offset,
        )

    def debt_maturities(
        self,
        q: str,
        *,
        reports: Optional[int] = None,
        limit: Optional[int] = None,
    ) -> Response:
        """Debt maturities by year (``GET /companies/{q}/debt-maturities``)."""
        return self.get(
            f"/companies/{_quote_q(q)}/debt-maturities",
            reports=reports,
            limit=limit,
        )

    def facts(
        self,
        q: str,
        *,
        concept: Optional[str] = None,
        taxonomy: Optional[str] = None,
        unit: Optional[str] = None,
        period: Optional[str] = None,
        versions: Optional[bool] = None,
        date_from: Optional[str] = None,
        date_to: Optional[str] = None,
        limit: Optional[int] = None,
        offset: Optional[int] = None,
    ) -> Response:
        """Point-in-time reported XBRL facts (``GET /companies/{q}/facts``)."""
        return self.get(
            f"/companies/{_quote_q(q)}/facts",
            concept=concept,
            taxonomy=taxonomy,
            unit=unit,
            period=period,
            versions=versions,
            date_from=date_from,
            date_to=date_to,
            limit=limit,
            offset=offset,
        )

    def ratios(
        self,
        q: str,
        *,
        period: Optional[str] = None,
        basis: Optional[str] = None,
        limit: Optional[int] = None,
        offset: Optional[int] = None,
    ) -> Response:
        """Mechanically computed financial ratios (``GET /companies/{q}/ratios``)."""
        return self.get(
            f"/companies/{_quote_q(q)}/ratios",
            period=period,
            basis=basis,
            limit=limit,
            offset=offset,
        )

    def screen(
        self,
        *,
        filters: Optional[Union[str, Sequence[str]]] = None,
        period: Optional[str] = None,
        fields: Optional[Union[str, Sequence[str]]] = None,
        sic: Optional[str] = None,
        currency: Optional[str] = None,
        period_end_from: Optional[str] = None,
        sort_by: Optional[str] = None,
        descending: Optional[bool] = None,
        limit: Optional[int] = None,
        after: Optional[int] = None,
    ) -> Response:
        """Filter US companies by financial figures (``GET /screener``)."""
        return self.get(
            "/screener",
            filters=filters,
            period=period,
            fields=fields,
            sic=sic,
            currency=currency,
            period_end_from=period_end_from,
            sort_by=sort_by,
            descending=descending,
            limit=limit,
            after=after,
        )

    # -------------------------------------------------------------- ownership

    def insider_trades(
        self,
        q: str,
        *,
        role: Optional[str] = None,
        report: Optional[str] = None,
        codes: Optional[Union[str, Sequence[str]]] = None,
        date_from: Optional[str] = None,
        date_to: Optional[str] = None,
        limit: Optional[int] = None,
        offset: Optional[int] = None,
    ) -> Response:
        """Insider trades from Forms 3, 4 and 5 (``GET /companies/{q}/insider-trades``)."""
        return self.get(
            f"/companies/{_quote_q(q)}/insider-trades",
            role=role,
            report=report,
            codes=codes,
            date_from=date_from,
            date_to=date_to,
            limit=limit,
            offset=offset,
        )

    def planned_sales(
        self,
        q: str,
        *,
        role: Optional[str] = None,
        date_from: Optional[str] = None,
        date_to: Optional[str] = None,
        limit: Optional[int] = None,
        offset: Optional[int] = None,
    ) -> Response:
        """Planned insider sales from Form 144 (``GET /companies/{q}/planned-sales``)."""
        return self.get(
            f"/companies/{_quote_q(q)}/planned-sales",
            role=role,
            date_from=date_from,
            date_to=date_to,
            limit=limit,
            offset=offset,
        )

    def large_shareholders(
        self,
        q: str,
        *,
        role: Optional[str] = None,
        schedule: Optional[str] = None,
        versions: Optional[bool] = None,
        date_from: Optional[str] = None,
        date_to: Optional[str] = None,
        limit: Optional[int] = None,
        offset: Optional[int] = None,
    ) -> Response:
        """Holders above 5% from Schedules 13D and 13G (``GET /companies/{q}/large-shareholders``)."""
        return self.get(
            f"/companies/{_quote_q(q)}/large-shareholders",
            role=role,
            schedule=schedule,
            versions=versions,
            date_from=date_from,
            date_to=date_to,
            limit=limit,
            offset=offset,
        )

    def institutional_holdings(
        self,
        q: str,
        *,
        role: Optional[str] = None,
        period: Optional[str] = None,
        limit: Optional[int] = None,
        offset: Optional[int] = None,
    ) -> Response:
        """Institutional holdings from Form 13F (``GET /companies/{q}/institutional-holdings``)."""
        return self.get(
            f"/companies/{_quote_q(q)}/institutional-holdings",
            role=role,
            period=period,
            limit=limit,
            offset=offset,
        )

    def fund_holdings(
        self,
        q: str,
        *,
        role: Optional[str] = None,
        report_date: Optional[str] = None,
        limit: Optional[int] = None,
        offset: Optional[int] = None,
    ) -> Response:
        """ETF and mutual fund holdings from Form N-PORT (``GET /funds/{q}/holdings``)."""
        return self.get(
            f"/funds/{_quote_q(q)}/holdings",
            role=role,
            report_date=report_date,
            limit=limit,
            offset=offset,
        )

    # ------------------------------------------------------------- macro/gpu

    def economic_series(
        self,
        *,
        query: Optional[str] = None,
        category: Optional[str] = None,
        limit: Optional[int] = None,
        offset: Optional[int] = None,
    ) -> Response:
        """Search US economic data series (``GET /economy/series``)."""
        return self.get(
            "/economy/series",
            query=query,
            category=category,
            limit=limit,
            offset=offset,
        )

    def economic_data(
        self,
        series: str,
        *,
        date_from: Optional[str] = None,
        date_to: Optional[str] = None,
        as_of: Optional[str] = None,
        vintages: Optional[bool] = None,
        compute: Optional[str] = None,
        limit: Optional[int] = None,
        offset: Optional[int] = None,
    ) -> Response:
        """US economic observations and vintages (``GET /economy/observations``)."""
        return self.get(
            "/economy/observations",
            series=series,
            date_from=date_from,
            date_to=date_to,
            as_of=as_of,
            vintages=vintages,
            compute=compute,
            limit=limit,
            offset=offset,
        )

    def gpu_prices(
        self,
        *,
        gpu: Optional[str] = None,
        provider: Optional[str] = None,
        kind: Optional[str] = None,
        date_from: Optional[str] = None,
        date_to: Optional[str] = None,
        limit: Optional[int] = None,
        offset: Optional[int] = None,
    ) -> Response:
        """GPU rental prices (``GET /gpu-prices``)."""
        return self.get(
            "/gpu-prices",
            gpu=gpu,
            provider=provider,
            kind=kind,
            date_from=date_from,
            date_to=date_to,
            limit=limit,
            offset=offset,
        )

    # ----------------------------------------------------------------- market

    def prices(
        self,
        q: str,
        *,
        date_from: Optional[str] = None,
        date_to: Optional[str] = None,
        adjusted: Optional[bool] = None,
        source: Optional[str] = None,
        ticker: Optional[str] = None,
        limit: Optional[int] = None,
        offset: Optional[int] = None,
    ) -> Response:
        """Daily end-of-day stock prices (``GET /companies/{q}/prices``)."""
        return self.get(
            f"/companies/{_quote_q(q)}/prices",
            date_from=date_from,
            date_to=date_to,
            adjusted=adjusted,
            source=source,
            ticker=ticker,
            limit=limit,
            offset=offset,
        )

    def corporate_actions(
        self,
        q: str,
        *,
        kind: Optional[str] = None,
        date_from: Optional[str] = None,
        date_to: Optional[str] = None,
        ticker: Optional[str] = None,
        limit: Optional[int] = None,
        offset: Optional[int] = None,
    ) -> Response:
        """Stock splits and dividends (``GET /companies/{q}/corporate-actions``)."""
        return self.get(
            f"/companies/{_quote_q(q)}/corporate-actions",
            kind=kind,
            date_from=date_from,
            date_to=date_to,
            ticker=ticker,
            limit=limit,
            offset=offset,
        )

    def returns(
        self,
        q: str,
        *,
        as_of: Optional[str] = None,
        source: Optional[str] = None,
        ticker: Optional[str] = None,
    ) -> Response:
        """Trailing returns, volatility and technical measures (``GET /companies/{q}/returns``)."""
        return self.get(
            f"/companies/{_quote_q(q)}/returns",
            as_of=as_of,
            source=source,
            ticker=ticker,
        )

    def valuation(
        self,
        q: str,
        *,
        period: Optional[str] = None,
        as_of: Optional[str] = None,
        source: Optional[str] = None,
        ticker: Optional[str] = None,
    ) -> Response:
        """Market cap and valuation multiples (``GET /companies/{q}/valuation``)."""
        return self.get(
            f"/companies/{_quote_q(q)}/valuation",
            period=period,
            as_of=as_of,
            source=source,
            ticker=ticker,
        )

    def valuation_history(
        self,
        q: str,
        *,
        frequency: Optional[str] = None,
        date_from: Optional[str] = None,
        date_to: Optional[str] = None,
        source: Optional[str] = None,
        ticker: Optional[str] = None,
        limit: Optional[int] = None,
        offset: Optional[int] = None,
    ) -> Response:
        """Historical valuation multiples (``GET /companies/{q}/valuation-history``)."""
        return self.get(
            f"/companies/{_quote_q(q)}/valuation-history",
            frequency=frequency,
            date_from=date_from,
            date_to=date_to,
            source=source,
            ticker=ticker,
            limit=limit,
            offset=offset,
        )


class SandboxClient:
    """Zero-auth client for the 25-company US SEC EDGAR sandbox at
    ``https://younesa.com/api/sandbox``.

    No API key is required.
    """

    def __init__(
        self,
        *,
        base_url: str = DEFAULT_SANDBOX_URL,
        timeout: float = 30.0,
        session: Optional[requests.Session] = None,
    ) -> None:
        self.base_url = base_url.rstrip("/")
        self.timeout = timeout
        self.session = session if session is not None else requests.Session()
        self.session.headers.setdefault("Accept", "application/json")
        self.session.headers["User-Agent"] = f"younesa-python/{__version__}"

    def __repr__(self) -> str:
        return f"SandboxClient(base_url={self.base_url!r})"

    def close(self) -> None:
        self.session.close()

    def __enter__(self) -> "SandboxClient":
        return self

    def __exit__(self, *exc: Any) -> None:
        self.close()

    def _get(self, route: str, **params: Any) -> Response:
        url = self.base_url + "/" + route.lstrip("/")
        resp = self.session.request("GET", url, params=_clean_params(params), timeout=self.timeout)
        return _handle_response(resp)

    def companies(self, q: Optional[str] = None, *, limit: Optional[int] = None) -> Response:
        """List all 25 sandbox companies or search by ticker, CIK or name."""
        return self._get("companies/", q=q, limit=limit)

    def statements(
        self,
        q: str,
        *,
        statement: str = "income",
        period_type: str = "annual",
        basis: str = "latest",
        limit: Optional[int] = None,
    ) -> Response:
        """Get standardized income, balance sheet or cash flow statements."""
        return self._get(
            "statements/",
            q=q,
            statement=statement,
            period_type=period_type,
            basis=basis,
            limit=limit,
        )

    def ratios(self, q: str, *, limit: Optional[int] = None) -> Response:
        """Get mechanically computed financial ratios."""
        return self._get("ratios/", q=q, limit=limit)

    def restatements(
        self,
        q: Optional[str] = None,
        *,
        statement: Optional[str] = None,
        limit: Optional[int] = None,
    ) -> Response:
        """Inspect differences between originally filed and later comparative SEC filings."""
        return self._get("restatements/", q=q, statement=statement, limit=limit)

    def facts(
        self,
        q: str,
        *,
        concept: Optional[str] = None,
        limit: Optional[int] = None,
    ) -> Response:
        """Inspect reported XBRL facts for a sandbox company."""
        return self._get("facts/", q=q, concept=concept, limit=limit)

    def filings(
        self,
        q: str,
        *,
        forms: Optional[Union[str, Sequence[str]]] = None,
        date_from: Optional[str] = None,
        date_to: Optional[str] = None,
        limit: Optional[int] = None,
    ) -> Response:
        """List SEC filings for a sandbox company."""
        return self._get(
            "filings/",
            q=q,
            forms=forms,
            date_from=date_from,
            date_to=date_to,
            limit=limit,
        )
