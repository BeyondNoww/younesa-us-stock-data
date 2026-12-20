"""The parsed API response.

``Response`` is a plain ``dict`` holding the JSON body exactly as the API sent
it, so filing dates, accession numbers, source URLs and caveats are never
dropped. It adds read-only conveniences and ``to_frame()`` for pandas users.
"""

from typing import Any, Dict, List, Optional

# Keys under ``data`` (or at the top level) that hold the row list, in order.
ROW_KEYS = (
    "candidates",
    "filings",
    "periods",
    "facts",
    "rows",
    "results",
    "trades",
    "sales",
    "holders",
    "holdings",
    "segments",
    "maturities",
    "series",
    "observations",
    "prices",
    "bars",
    "actions",
    "restatements",
    "companies",
    "items",
)


class Response(dict):
    """The JSON body of one API call, unchanged, plus a few helpers."""

    def __init__(self, body: Dict[str, Any], headers: Optional[Dict[str, str]] = None, status_code: int = 200):
        super().__init__(body)
        self.headers: Dict[str, str] = dict(headers or {})
        self.status_code = status_code

    @property
    def data(self) -> Any:
        return self.get("data", self)

    @property
    def meta(self) -> Dict[str, Any]:
        meta = self.get("meta")
        return meta if isinstance(meta, dict) else {}

    def rows(self, key: Optional[str] = None) -> List[Any]:
        """The row list inside ``data`` (or top level if there is no ``data`` wrapper)."""
        payload = self.get("data") if "data" in self else dict(self)
        return extract_rows(payload, key)

    def to_frame(self, key: Optional[str] = None):
        """Return the rows as a pandas DataFrame (needs ``pip install 'younesa[pandas]'``)."""
        return to_frame(self, key)


def extract_rows(data: Any, key: Optional[str] = None) -> List[Any]:
    if data is None:
        return []
    if isinstance(data, list):
        return data
    if not isinstance(data, dict):
        return [data]
    if key is not None:
        value = data.get(key)
        if value is None:
            raise KeyError(f"'{key}' is not in response; keys are: {', '.join(sorted(data))}")
        return value if isinstance(value, list) else [value]
    for candidate in ROW_KEYS:
        value = data.get(candidate)
        if isinstance(value, list):
            return value
    for value in data.values():
        if isinstance(value, list) and value and all(isinstance(item, dict) for item in value):
            return value
    return [data]


def to_frame(body: Any, key: Optional[str] = None):
    """Turn a response (or its ``data``) into a pandas DataFrame."""
    try:
        import pandas as pd
    except ImportError as exc:  # pragma: no cover - exercised only without pandas
        raise ImportError("to_frame() needs pandas: pip install 'younesa[pandas]'") from exc
    data = body.get("data") if isinstance(body, dict) and "data" in body else body
    rows = extract_rows(data, key)
    if rows and all(isinstance(row, dict) for row in rows):
        return pd.json_normalize(rows)
    return pd.DataFrame(rows)
