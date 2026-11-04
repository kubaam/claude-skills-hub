"""Yahoo fallback used by FMPClient when every FMP endpoint fails (free-tier 402/403/429)."""

from datetime import date
from unittest.mock import patch

import _yahoo_fallback as yf
from fmp_client import FMPClient

# 2026-10-29..2026-11-02 trading days at 09:30 ET (13:30 UTC), gmtoffset -18000 / -14400
CHART = {
    "meta": {"gmtoffset": -18000, "regularMarketPrice": 104.0, "longName": "Test Corp",
             "fiftyTwoWeekHigh": 120.0, "fiftyTwoWeekLow": 80.0, "regularMarketVolume": 900},
    "timestamp": [1761744600, 1761831000, 1761917400, 1762180200],
    "indicators": {
        "quote": [{"open": [99.0, 100.0, None, 102.0], "high": [101.0, 102.0, None, 105.0],
                   "low": [98.0, 99.0, None, 101.0], "close": [100.0, 101.0, None, 104.0],
                   "volume": [1000, 2000, None, 3000]}],
        "adjclose": [{"adjclose": [100.0, 101.0, None, 104.0]}],
    },
}


def test_symbol_mapping():
    assert yf.yahoo_symbol("brk.b") == "BRK-B"
    assert yf.yahoo_symbol("^GSPC") == "^GSPC"


def test_rows_skip_incomplete_bars_and_sort_newest_first():
    rows = yf._rows(CHART)
    assert [r["date"] for r in rows] == ["2025-11-03", "2025-10-30", "2025-10-29"]
    assert rows[0]["change"] == 3.0 and round(rows[0]["changePercent"], 4) == round(3 / 101 * 100, 4)
    assert "change" not in rows[-1]


def test_historical_honours_timeseries_limit():
    with patch.object(yf, "_get_chart", return_value=CHART):
        data = yf.historical("TST", {"timeseries": 2}, today=date(2025, 11, 3))
    assert data["symbol"] == "TST" and len(data["historical"]) == 2


def test_historical_none_when_no_rows():
    with patch.object(yf, "_get_chart", return_value=None):
        assert yf.historical("TST", {"timeseries": 2}) is None


def test_disabled_under_pytest_and_by_env(monkeypatch):
    assert yf.fetch("historical", "TST", {}) is None
    monkeypatch.delenv("PYTEST_CURRENT_TEST", raising=False)
    monkeypatch.setenv("FMP_YAHOO_FALLBACK", "0")
    assert yf.fetch("historical", "TST", {}) is None


def test_client_uses_yahoo_after_all_fmp_endpoints_fail(monkeypatch):
    monkeypatch.delenv("PYTEST_CURRENT_TEST", raising=False)
    monkeypatch.delenv("FMP_YAHOO_FALLBACK", raising=False)
    client = FMPClient(api_key="test")
    with patch.object(client, "_rate_limited_get", return_value=None), \
            patch.object(yf, "_get_chart", return_value=CHART):
        quotes = client.get_quote("TST")
        hist = client.get_historical_prices("TST", days=400)  # window must reach the 2025 fixture bars
    assert quotes[0]["price"] == 104.0 and quotes[0]["changesPercentage"] is not None
    assert hist["historical"][0]["close"] == 104.0


def test_nasdaq_earnings_rows_seed_profiles(monkeypatch):
    monkeypatch.delenv("PYTEST_CURRENT_TEST", raising=False)
    monkeypatch.delenv("FMP_YAHOO_FALLBACK", raising=False)
    payload = {"data": {"rows": [{"symbol": "ARM", "name": "Arm", "time": "time-after-hours",
                                   "marketCap": "$219,163,460,000", "epsForecast": "$0.33"}]}}
    with patch.object(yf, "_get_json", return_value=payload):
        rows = yf.earnings_calendar("2026-11-04", "2026-11-04")
    assert rows[0]["time"] == "amc" and rows[0]["epsEstimated"] == 0.33
    assert yf.cached_profile("ARM")["marketCap"] == 219163460000.0


def test_sec_q4_eps_from_net_income(monkeypatch):
    monkeypatch.delenv("PYTEST_CURRENT_TEST", raising=False)
    monkeypatch.delenv("FMP_YAHOO_FALLBACK", raising=False)

    def fact(start, end, val, filed="2025-03-01"):
        return {"start": start, "end": end, "val": val, "form": "10-K", "filed": filed}
    qs = [("2024-01-01", "2024-03-31"), ("2024-04-01", "2024-06-30"), ("2024-07-01", "2024-09-30")]
    facts = {"facts": {"us-gaap": {
        # Q1 originally reported pre-split (10.0), restated later to 1.0: the newest filing must win
        "EarningsPerShareDiluted": {"units": {"USD/shares": [
            fact(*qs[0], 10.0, "2024-05-01"), fact(*qs[0], 1.0), fact(*qs[1], 1.0), fact(*qs[2], 1.0),
            fact("2024-01-01", "2024-12-31", 5.0)]}},
        "NetIncomeLoss": {"units": {"USD": [fact(*q, 100.0) for q in qs] + [fact("2024-01-01", "2024-12-31", 500.0)]}},
    }}}
    with patch.object(yf, "_facts", return_value=facts):
        q = yf.income_statement("TST", "quarter", 4)
    assert q[0]["date"] == "2024-12-31" and round(q[0]["eps"], 4) == 2.0  # 200 NI * 5.0 / 500
    assert q[-1]["eps"] == 1.0


def test_sic_sector_prefers_narrow_range():
    assert yf.sic_sector("3674") == "Technology"
    assert yf.sic_sector("2834") == "Healthcare"
    assert yf.sic_sector("1311") == "Energy"
    assert yf.sic_sector(None) == "Unknown"
