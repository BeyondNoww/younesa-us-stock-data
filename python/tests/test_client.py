import json
from unittest.mock import MagicMock, patch

import pytest

from younesa import (
    AuthenticationError,
    Client,
    NotFoundError,
    RateLimitError,
    Response,
    SandboxClient,
    ServerError,
    YounesaError,
)


def _mock_response(status=200, body=None, headers=None, text=""):
    resp = MagicMock()
    resp.status_code = status
    resp.headers = headers or {}
    resp.text = text
    resp.reason = "error"
    if body is None:
        resp.json.side_effect = ValueError("not json")
    else:
        resp.json.return_value = body
    return resp


def test_missing_api_key_raises(monkeypatch):
    monkeypatch.delenv("YOUNESA_API_KEY", raising=False)
    with pytest.raises(YounesaError, match="YOUNESA_API_KEY"):
        Client()


def test_client_headers_and_lookup():
    session = MagicMock()
    session.headers = {}
    session.request.return_value = _mock_response(
        200,
        {"company": {"ticker": "AAPL"}, "candidates": [{"cik": 320193}]},
    )
    c = Client(api_key="test-key", session=session)
    assert session.headers["Authorization"] == "Bearer test-key"
    r = c.lookup("AAPL", limit=5)
    assert isinstance(r, Response)
    assert r.rows() == [{"cik": 320193}]
    session.request.assert_called_once_with(
        "GET",
        "https://mcp.younesa.com/v1/lookup",
        params={"query": "AAPL", "limit": 5},
        json=None,
        timeout=30.0,
    )


def test_url_encodes_ticker_and_cleans_params():
    session = MagicMock()
    session.headers = {}
    session.request.return_value = _mock_response(200, {"filings": []})
    c = Client(api_key="k", session=session)
    c.filings("BRK B", forms=["10-K", "10-Q"], limit=10)
    session.request.assert_called_once_with(
        "GET",
        "https://mcp.younesa.com/v1/companies/BRK%20B/filings",
        params={"forms": "10-K,10-Q", "limit": 10},
        json=None,
        timeout=30.0,
    )


def test_bool_serialization_and_all_route_groups():
    session = MagicMock()
    session.headers = {}
    session.request.return_value = _mock_response(200, {"rows": []})
    c = Client(api_key="k", session=session)

    c.screen(filters=["net_margin>=0.2", "revenue>1e9"], descending=True, limit=5)
    c.filing_text("NVDA", item="1A", report="annual")
    c.statements("MSFT", statement="income", period="annual", basis="original", limit=3)
    c.printed_statements("AAPL", statement="balance")
    c.segments("AMZN", breakdown="product")
    c.debt_maturities("JPM", reports=1)
    c.facts("TSLA", concept="NetIncomeLoss", versions=True)
    c.ratios("META", period="annual", basis="latest")
    c.earnings_filings(query="AAPL")
    c.ipo_filings(include_already_reporting=False)
    c.insider_trades("NVDA", codes=["P", "S"])
    c.planned_sales("NVDA")
    c.large_shareholders("AAPL", schedule="13G", versions=True)
    c.institutional_holdings("AAPL", period="2026-09-30")
    c.fund_holdings("SPY")
    c.economic_series(query="CPI")
    c.economic_data("CPIAUCSL", vintages=True)
    c.gpu_prices(gpu="H100")
    c.prices("AAPL", adjusted=True)
    c.corporate_actions("NVDA", kind="split")
    c.returns("AAPL")
    c.valuation("AAPL", period="ttm")
    c.valuation_history("AAPL", frequency="monthly")

    calls = [(call.args[1], call.kwargs["params"]) for call in session.request.call_args_list]
    assert calls[0] == (
        "https://mcp.younesa.com/v1/screener",
        {"filters": "net_margin>=0.2,revenue>1e9", "descending": "true", "limit": 5},
    )
    assert calls[1][0].endswith("/companies/NVDA/filing-text")
    assert calls[6] == (
        "https://mcp.younesa.com/v1/companies/TSLA/facts",
        {"concept": "NetIncomeLoss", "versions": "true"},
    )
    assert calls[9][1] == {"include_already_reporting": "false"}
    assert calls[14][0].endswith("/funds/SPY/holdings")
    assert calls[16][0].endswith("/economy/observations")
    assert calls[22][0].endswith("/companies/AAPL/valuation-history")
    assert len(calls) == 23


def test_error_mapping():
    session = MagicMock()
    session.headers = {}
    c = Client(api_key="k", max_retries=0, session=session)

    for status, exc_cls in (
        (401, AuthenticationError),
        (404, NotFoundError),
        (429, RateLimitError),
        (503, ServerError),
    ):
        session.request.return_value = _mock_response(
            status,
            {"error": f"boom {status}", "reason_code": f"code_{status}"},
            headers={"Retry-After": "2"} if status == 429 else {},
        )
        with pytest.raises(exc_cls) as exc_info:
            c.lookup("AAPL")
        assert exc_info.value.status == status
        assert exc_info.value.reason_code == f"code_{status}"
        if status == 429:
            assert exc_info.value.retry_after == 2.0


def test_retries_429_with_retry_after():
    session = MagicMock()
    session.headers = {}
    session.request.side_effect = [
        _mock_response(429, {"error": "slow down"}, headers={"Retry-After": "0"}),
        _mock_response(200, {"candidates": [{"cik": 1}]}),
    ]
    c = Client(api_key="k", max_retries=1, session=session)
    with patch("younesa.client.time.sleep") as mock_sleep:
        r = c.lookup("AAPL")
    mock_sleep.assert_called_once_with(0.0)
    assert r.rows() == [{"cik": 1}]


def test_sandbox_client_routes():
    session = MagicMock()
    session.headers = {}
    session.request.return_value = _mock_response(200, {"data": {"restatements": [{"ticker": "TSLA"}]}})
    sb = SandboxClient(session=session)
    r = sb.restatements("TSLA", statement="cash_flow", limit=5)
    assert r.rows() == [{"ticker": "TSLA"}]
    assert "Authorization" not in session.headers
    session.request.assert_called_with(
        "GET",
        "https://younesa.com/api/sandbox/restatements/",
        params={"q": "TSLA", "statement": "cash_flow", "limit": 5},
        timeout=30.0,
    )
    sb.companies()
    sb.statements("AAPL", statement="income", period_type="annual", basis="original")
    sb.ratios("AAPL")
    sb.facts("AAPL", concept="Revenues")
    sb.filings("AAPL", forms=["10-K"])
    urls = [call.args[1] for call in session.request.call_args_list]
    assert urls == [
        "https://younesa.com/api/sandbox/restatements/",
        "https://younesa.com/api/sandbox/companies/",
        "https://younesa.com/api/sandbox/statements/",
        "https://younesa.com/api/sandbox/ratios/",
        "https://younesa.com/api/sandbox/facts/",
        "https://younesa.com/api/sandbox/filings/",
    ]


def test_response_rows_explicit_key_and_missing():
    r = Response({"data": {"items": [1, 2], "other": "x"}})
    assert r.rows("items") == [1, 2]
    with pytest.raises(KeyError, match="nope"):
        r.rows("nope")
    assert json.loads(json.dumps(r))["data"]["items"] == [1, 2]
