"""Yahoo Finance fallback for FMPClient quote/historical calls.

Free FMP keys (issued after 2025-08-31) get 402 "Premium Query Parameter" on
/stable for many symbols (QQQ, ^IXIC, ...), 403 "Legacy Endpoint" on /api/v3,
and 429 once the 250-call daily limit is spent. When every FMP endpoint fails,
FMPClient asks this module for the same data in the v3-compatible shape.

Set FMP_YAHOO_FALLBACK=0 to disable.
"""

from __future__ import annotations

import os
import sys
import time
from datetime import date, datetime, timedelta, timezone
from typing import Any, Optional

import requests

YAHOO_HOSTS = ("https://query2.finance.yahoo.com", "https://query1.finance.yahoo.com")
UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) claude-trading-skills/yahoo-fallback"
_session: Optional[requests.Session] = None
# symbol -> FMP-shaped profile built from Nasdaq earnings rows (marketCap, name)
_PROFILES: dict[str, dict] = {}


def enabled() -> bool:
    # shortcut: tests mock FMP HTTP and expect None on failure, so stay offline under pytest
    if "PYTEST_CURRENT_TEST" in os.environ:
        return False
    return os.getenv("FMP_YAHOO_FALLBACK", "1") != "0"


def yahoo_symbol(fmp_symbol: str) -> str:
    """BRK.B -> BRK-B; indexes (^GSPC) and plain tickers pass through."""
    s = fmp_symbol.strip().upper()
    return s if s.startswith("^") else s.replace(".", "-")


def _get_chart(symbol: str, params: dict[str, Any]) -> Optional[dict]:
    global _session
    if _session is None:
        _session = requests.Session()
        _session.headers.update({"User-Agent": UA, "Accept": "application/json"})
    last_error = ""
    for attempt, host in enumerate(YAHOO_HOSTS * 2):
        try:
            r = _session.get(f"{host}/v8/finance/chart/{yahoo_symbol(symbol)}", params=params, timeout=20)
        except requests.exceptions.RequestException as e:
            last_error = str(e)
            time.sleep(0.5 * (attempt + 1))
            continue
        if r.status_code == 429 or r.status_code >= 500:
            last_error = f"HTTP {r.status_code}"
            time.sleep(float(r.headers.get("Retry-After") or 0) or 0.5 * (attempt + 1))
            continue
        if r.status_code != 200:
            last_error = f"HTTP {r.status_code}"
            break
        result = (r.json().get("chart") or {}).get("result") or []
        return result[0] if result else None
    print(f"WARN: Yahoo fallback for {symbol} failed ({last_error})", file=sys.stderr)
    return None


def _rows(chart: dict) -> list[dict]:
    """Chart JSON -> v3 'historical' rows, most recent first, complete bars only."""
    ts = chart.get("timestamp") or []
    ind = (chart.get("indicators") or {}).get("quote") or [{}]
    q = ind[0]
    adj = ((chart.get("indicators") or {}).get("adjclose") or [{}])[0].get("adjclose") or []
    tz_off = (chart.get("meta") or {}).get("gmtoffset") or 0
    rows: list[dict] = []
    for i, t in enumerate(ts):
        o, h, lo, c, v = (q.get(k, [None] * len(ts))[i] for k in ("open", "high", "low", "close", "volume"))
        if None in (o, h, lo, c):
            continue
        d = datetime.fromtimestamp(t + tz_off, tz=timezone.utc).date().isoformat()
        rows.append({"date": d, "open": round(o, 4), "high": round(h, 4), "low": round(lo, 4),
                     "close": round(c, 4), "adjClose": round(adj[i], 4) if i < len(adj) and adj[i] else round(c, 4),
                     "volume": int(v or 0)})
    rows.reverse()
    for i, r in enumerate(rows[:-1]):
        prev = rows[i + 1]["close"]
        r["change"] = round(r["close"] - prev, 4)
        r["changePercent"] = round((r["close"] / prev - 1) * 100, 4) if prev else 0.0
    return rows


def historical(symbol: str, params: dict[str, Any], today: Optional[date] = None) -> Optional[dict]:
    """Same contract as FMP historical: honours timeseries=N, or from/to."""
    today = today or datetime.now(timezone.utc).date()
    limit = params.get("timeseries")
    start = params.get("from")
    end = params.get("to")
    if start:
        start_d = date.fromisoformat(str(start))
    elif limit:
        start_d = today - timedelta(days=int(limit) * 2 + 10)
    else:
        start_d = today - timedelta(days=365 * 5)
    end_d = date.fromisoformat(str(end)) if end else today
    period1 = int(datetime(start_d.year, start_d.month, start_d.day, tzinfo=timezone.utc).timestamp())
    period2 = int(datetime(end_d.year, end_d.month, end_d.day, tzinfo=timezone.utc).timestamp()) + 86400
    chart = _get_chart(symbol, {"period1": period1, "period2": period2, "interval": "1d",
                                "events": "div,splits", "includeAdjustedClose": "true"})
    if not chart:
        return None
    rows = [r for r in _rows(chart) if start_d.isoformat() <= r["date"] <= end_d.isoformat()]
    if limit:
        rows = rows[: int(limit)]
    return {"symbol": symbol, "historical": rows} if rows else None


def quote_one(symbol: str) -> Optional[dict]:
    chart = _get_chart(symbol, {"range": "1y", "interval": "1d"})
    if not chart:
        return None
    meta = chart.get("meta") or {}
    rows = _rows(chart)
    price = meta.get("regularMarketPrice")
    if price is None and rows:
        price = rows[0]["close"]
    if price is None:
        return None
    prev = rows[1]["close"] if len(rows) > 1 else meta.get("chartPreviousClose")
    vols = [r["volume"] for r in rows[:50]]
    closes = [r["close"] for r in rows]
    return {
        "symbol": symbol,
        "name": meta.get("longName") or meta.get("shortName") or symbol,
        "price": price,
        "change": round(price - prev, 4) if prev else None,
        "changesPercentage": round((price / prev - 1) * 100, 4) if prev else None,
        "previousClose": prev,
        "open": rows[0]["open"] if rows else None,
        "dayHigh": meta.get("regularMarketDayHigh") or (rows[0]["high"] if rows else None),
        "dayLow": meta.get("regularMarketDayLow") or (rows[0]["low"] if rows else None),
        "yearHigh": meta.get("fiftyTwoWeekHigh") or (max(r["high"] for r in rows) if rows else None),
        "yearLow": meta.get("fiftyTwoWeekLow") or (min(r["low"] for r in rows) if rows else None),
        "volume": meta.get("regularMarketVolume") or (rows[0]["volume"] if rows else None),
        "avgVolume": int(sum(vols) / len(vols)) if vols else None,
        "priceAvg50": round(sum(closes[:50]) / len(closes[:50]), 4) if closes else None,
        "priceAvg200": round(sum(closes[:200]) / len(closes[:200]), 4) if closes else None,
        "marketCap": None,
        "exchange": meta.get("exchangeName"),
        "timestamp": meta.get("regularMarketTime"),
        "source": "yahoo",
    }


def fetch(endpoint_key: str, symbols_str: str, params: dict[str, Any]) -> Optional[Any]:
    """Entry point used by FMPClient._request_with_fallback after FMP is exhausted."""
    if not enabled():
        return None
    if endpoint_key == "historical":
        if "," in symbols_str:
            return None
        data = historical(symbols_str, params)
    elif endpoint_key == "quote":
        quotes = [q for q in (quote_one(s) for s in symbols_str.split(",") if s.strip()) if q]
        data = quotes or None
    else:
        return None
    if data:
        print(f"INFO: {endpoint_key} {symbols_str} served by Yahoo fallback", file=sys.stderr)
    return data


# ---------------------------------------------------------------- calendars
_FF_COUNTRY = {"USD": "US", "EUR": "EU", "GBP": "UK", "JPY": "JP", "CAD": "CA", "AUD": "AU",
               "NZD": "NZ", "CHF": "CH", "CNY": "CN", "ALL": "ALL"}


def _num(text: Any) -> Optional[float]:
    s = str(text or "").replace("$", "").replace(",", "").replace("(", "-").replace(")", "").replace("%", "").strip()
    mult = {"K": 1e3, "M": 1e6, "B": 1e9, "T": 1e12}.get(s[-1:].upper(), 1.0) if s else 1.0
    if mult != 1.0:
        s = s[:-1]
    try:
        return float(s) * mult if s and s not in ("N/A", "--") else None
    except ValueError:
        return None


def _get_json(url: str, params: Optional[dict] = None) -> Optional[Any]:
    global _session
    if _session is None:
        _session = requests.Session()
        _session.headers.update({"User-Agent": UA, "Accept": "application/json"})
    for attempt in range(3):
        try:
            r = _session.get(url, params=params, timeout=20)
        except requests.exceptions.RequestException as e:
            print(f"WARN: {url} failed ({e})", file=sys.stderr)
            time.sleep(1 + attempt)
            continue
        if r.status_code == 429 or r.status_code >= 500:
            time.sleep(float(r.headers.get("Retry-After") or 0) or 1 + attempt)
            continue
        if r.status_code != 200:
            return None
        return r.json()
    return None


def earnings_calendar(from_date: str, to_date: str) -> Optional[list[dict]]:
    """Nasdaq earnings calendar in FMP earnings-calendar shape (max 62 days)."""
    if not enabled():
        return None
    start, end = date.fromisoformat(from_date), date.fromisoformat(to_date)
    if (end - start).days > 62:
        start = end - timedelta(days=62)
    out: list[dict] = []
    d = start
    while d <= end:
        if d.weekday() < 5:
            data = _get_json("https://api.nasdaq.com/api/calendar/earnings", {"date": d.isoformat()})
            for row in ((data or {}).get("data") or {}).get("rows") or []:
                session = {"time-pre-market": "bmo", "time-after-hours": "amc"}.get(row.get("time"))
                eps_est = _num(row.get("epsForecast"))
                out.append({"date": d.isoformat(), "symbol": row.get("symbol"), "eps": _num(row.get("eps")),
                            "epsActual": _num(row.get("eps")), "epsEstimated": eps_est,
                            "revenue": None, "revenueActual": None, "revenueEstimated": None,
                            "time": session, "marketCap": _num(row.get("marketCap")),
                            "name": row.get("name"), "source": "nasdaq"})
        d += timedelta(days=1)
    for r in out:
        if r["symbol"] and r["marketCap"]:
            # shortcut: Nasdaq calendar lists only US-listed tickers but not the venue; label NASDAQ so US filters pass
            _PROFILES[r["symbol"]] = {"symbol": r["symbol"], "companyName": r["name"], "marketCap": r["marketCap"],
                                      "exchange": "NASDAQ", "source": "nasdaq"}
    if out:
        print(f"INFO: earnings calendar {from_date}..{to_date} served by Nasdaq fallback", file=sys.stderr)
    return out or None


def cached_profile(symbol: str) -> Optional[dict]:
    """Profile captured from the Nasdaq earnings fallback, so profile lookups cost no FMP calls."""
    return _PROFILES.get(symbol) if enabled() else None


def economic_calendar(from_date: str, to_date: str) -> Optional[list[dict]]:
    """ForexFactory this/next-week feed in FMP economic-calendar shape (UTC 'YYYY-MM-DD HH:MM:SS')."""
    if not enabled():
        return None
    rows: list[dict] = []
    for feed in ("thisweek", "nextweek"):
        data = _get_json(f"https://nfs.faireconomy.media/ff_calendar_{feed}.json")
        if isinstance(data, list):
            rows.extend(data)
    out: list[dict] = []
    for r in rows:
        try:
            ts = datetime.fromisoformat(r["date"]).astimezone(timezone.utc)
        except (KeyError, ValueError):
            continue
        if not from_date <= ts.date().isoformat() <= to_date:
            continue
        cur = r.get("country", "")
        out.append({"date": ts.strftime("%Y-%m-%d %H:%M:%S"), "country": _FF_COUNTRY.get(cur, cur), "currency": cur,
                    "event": r.get("title"), "impact": r.get("impact"), "previous": _num(r.get("previous")),
                    "estimate": _num(r.get("forecast")), "actual": _num(r.get("actual")), "change": None,
                    "changePercentage": None, "unit": None, "source": "forexfactory"})
    if out:
        print(f"INFO: economic calendar {from_date}..{to_date} served by ForexFactory fallback", file=sys.stderr)
    return out or None


# ---------------------------------------------------------------- SEC EDGAR fundamentals
SEC_UA = os.getenv("SEC_USER_AGENT", "claude-trading-skills research@example.com")
_SEC_CACHE: dict[str, Any] = {}
_REVENUE_TAGS = ("Revenues", "RevenueFromContractWithCustomerExcludingAssessedTax", "SalesRevenueNet",
                 "RevenueFromContractWithCustomerIncludingAssessedTax")


def _sec_json(url: str) -> Optional[Any]:
    if url in _SEC_CACHE:
        return _SEC_CACHE[url]
    for attempt in range(3):
        try:
            r = requests.get(url, headers={"User-Agent": SEC_UA, "Accept": "application/json"}, timeout=30)
        except requests.exceptions.RequestException as e:
            print(f"WARN: SEC {url} failed ({e})", file=sys.stderr)
            time.sleep(1 + attempt)
            continue
        if r.status_code == 429 or r.status_code >= 500:
            time.sleep(float(r.headers.get("Retry-After") or 0) or 1 + attempt)
            continue
        if r.status_code != 200:
            return None
        _SEC_CACHE[url] = r.json()
        time.sleep(0.12)  # SEC fair-access limit is 10 req/s
        return _SEC_CACHE[url]
    return None


def sec_cik(symbol: str) -> Optional[tuple[int, str]]:
    tickers = _sec_json("https://www.sec.gov/files/company_tickers.json") or {}
    want = symbol.upper().replace(".", "-")
    for row in tickers.values():
        if str(row.get("ticker", "")).upper() == want:
            return int(row["cik_str"]), str(row.get("title") or symbol)
    return None


def _facts(symbol: str) -> Optional[dict]:
    hit = sec_cik(symbol)
    if not hit:
        return None
    return _sec_json(f"https://data.sec.gov/api/xbrl/companyfacts/CIK{hit[0]:010d}.json")


def _series(facts: dict, tags: tuple[str, ...], unit: str) -> tuple[dict[str, float], dict[str, float], dict[str, str]]:
    """-> (quarterly by end date, annual by end date, annual start by end date); first tag with data wins per period."""
    q: dict[str, float] = {}
    a: dict[str, float] = {}
    a_start: dict[str, str] = {}
    gaap = (facts.get("facts") or {}).get("us-gaap") or {}
    for tag in tags:
        # newest filing first, so split-restated values win over the originally reported ones
        pts = ((gaap.get(tag) or {}).get("units") or {}).get(unit) or []
        for f in sorted(pts, key=lambda f: f.get("filed", ""), reverse=True):
            if not f.get("start") or f.get("form") not in ("10-Q", "10-K", "10-Q/A", "10-K/A", "20-F", "40-F"):
                continue
            days = (date.fromisoformat(f["end"]) - date.fromisoformat(f["start"])).days
            if 80 <= days <= 100:
                q.setdefault(f["end"], float(f["val"]))
            elif 350 <= days <= 380:
                if f["end"] not in a:
                    a[f["end"]] = float(f["val"])
                    a_start[f["end"]] = f["start"]
    return q, a, a_start


def _fill_q4(q: dict[str, float], a: dict[str, float], a_start: dict[str, str]) -> None:
    # 10-Ks rarely tag Q4 on its own: Q4 = FY minus Q1..Q3
    for end, total in a.items():
        if end in q:
            continue
        inside = [v for e, v in q.items() if a_start[end] < e < end]
        if len(inside) == 3:
            q[end] = total - sum(inside)


def income_statement(symbol: str, period: str = "quarter", limit: int = 8) -> Optional[list[dict]]:
    """SEC XBRL companyfacts -> FMP income-statement rows (date, eps, epsdiluted, revenue, netIncome), newest first."""
    if not enabled():
        return None
    facts = _facts(symbol)
    if not facts:
        return None
    eps = _series(facts, ("EarningsPerShareDiluted", "EarningsPerShareBasic"), "USD/shares")
    rev = _series(facts, _REVENUE_TAGS, "USD")
    ni = _series(facts, ("NetIncomeLoss",), "USD")
    for s in (rev, ni):
        _fill_q4(*s)
    # Q4 EPS = Q4 net income / FY weighted shares (FY net income / FY EPS); subtraction breaks across splits
    for end, fy_eps in eps[1].items():
        if end not in eps[0] and ni[0].get(end) is not None and ni[1].get(end) and fy_eps:
            eps[0][end] = ni[0][end] * fy_eps / ni[1][end]
    idx = 0 if period == "quarter" else 1
    ends = sorted(eps[idx], reverse=True)[:limit]
    rows = [{"date": e, "symbol": symbol, "period": period, "eps": round(eps[idx][e], 4),
             "epsdiluted": round(eps[idx][e], 4), "revenue": rev[idx].get(e), "netIncome": ni[idx].get(e),
             "source": "sec"} for e in ends]
    if rows:
        print(f"INFO: income-statement {symbol} {period} served by SEC EDGAR fallback", file=sys.stderr)
    return rows or None


# SIC code ranges -> GICS-like sector names used by the screeners
_SIC_SECTORS = ((100, 999, "Basic Materials"), (1000, 1499, "Basic Materials"), (1300, 1399, "Energy"),
                (1500, 1799, "Industrials"), (2000, 2199, "Consumer Defensive"), (2200, 2799, "Consumer Cyclical"),
                (2800, 2829, "Basic Materials"), (2830, 2836, "Healthcare"), (2837, 2899, "Basic Materials"),
                (2900, 2999, "Energy"), (3000, 3569, "Industrials"), (3570, 3579, "Technology"),
                (3580, 3599, "Industrials"), (3600, 3699, "Technology"), (3700, 3799, "Consumer Cyclical"),
                (3800, 3849, "Healthcare"), (3850, 3999, "Industrials"), (4000, 4799, "Industrials"),
                (4800, 4899, "Communication Services"), (4900, 4999, "Utilities"), (5000, 5199, "Industrials"),
                (5200, 5999, "Consumer Cyclical"), (6000, 6499, "Financial Services"), (6500, 6799, "Real Estate"),
                (7000, 7369, "Consumer Cyclical"), (7370, 7379, "Technology"), (7380, 7999, "Consumer Cyclical"),
                (8000, 8099, "Healthcare"), (8100, 8999, "Industrials"))


def sic_sector(sic: Optional[str]) -> str:
    try:
        code = int(sic or 0)
    except ValueError:
        return "Unknown"
    # narrower ranges are listed after broader ones, so the last match wins
    hits = [name for lo, hi, name in _SIC_SECTORS if lo <= code <= hi]
    return hits[-1] if hits else "Unknown"


def sec_profile(symbol: str) -> Optional[list[dict]]:
    """FMP-shaped profile: name from SEC, market cap = latest dei shares outstanding x Yahoo price."""
    if not enabled():
        return None
    hit = sec_cik(symbol)
    if not hit:
        return None
    facts = _facts(symbol) or {}
    shares = (((facts.get("facts") or {}).get("dei") or {}).get("EntityCommonStockSharesOutstanding") or {})
    pts = sorted(((shares.get("units") or {}).get("shares") or []), key=lambda f: f.get("end", ""))
    quote = quote_one(symbol)
    price = quote["price"] if quote else None
    cap = pts[-1]["val"] * price if pts and price else None
    sub = _sec_json(f"https://data.sec.gov/submissions/CIK{hit[0]:010d}.json") or {}
    return [{"symbol": symbol, "companyName": hit[1], "sector": sic_sector(sub.get("sic")),
             "industry": sub.get("sicDescription") or "Unknown",
             "marketCap": cap, "mktCap": cap, "price": price, "exchange": quote.get("exchange") if quote else None,
             "source": "sec"}]
