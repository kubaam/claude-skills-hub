"""Fully automatic ORB day trading on an Alpaca PAPER account.

Runs the trader-* chain (scan -> entry -> exit -> timemachine -> size -> risk -> ticket)
and places bracket orders on https://paper-api.alpaca.markets only. Live trading is refused.

    autopaper.py tick       # what a scheduler calls every few minutes: trade or flatten by the clock
    autopaper.py trade      # one pass of scan + entries (only inside the entry window)
    autopaper.py flatten    # close the positions this bot opened today and cancel their orders
    autopaper.py report     # end-of-day summary into reports/<day>/paper.md
    autopaper.py status     # account, bot positions, today's log
    autopaper.py selftest   # offline checks of the guards and filters
"""
from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
import time
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any
from zoneinfo import ZoneInfo

import requests

PAPER_URL = "https://paper-api.alpaca.markets"
DATA_URL = "https://data.alpaca.markets"
NY = ZoneInfo("America/New_York")
MODULES = Path(__file__).resolve().parents[1]
DEFAULT_HOME = Path.home() / "trading-paper"
SETTINGS = Path.home() / ".claude" / "settings.json"
ENV_KEYS = ("ALPACA_API_KEY", "ALPACA_SECRET_KEY", "ALPACA_PAPER", "SEC_USER_AGENT", "FMP_API_KEY")
# ticket.py parse_yes needs a reply that starts with "yes" and names no other symbol or amount.
APPROVAL_REPLY = "yes, placed under the standing approval for automatic paper trading"
STEP_TIMEOUT = 600

JSON = dict[str, Any]


class GuardError(RuntimeError):
    """Raised when anything points at a live account."""


@dataclass(frozen=True)
class Edge:
    ok: bool
    why: str


# ---------------------------------------------------------------- env and guard
def load_env() -> None:
    """Scheduled tasks do not get Claude's settings env; fill missing keys from settings.json."""
    missing = [k for k in ENV_KEYS if not os.environ.get(k)]
    if not missing or not SETTINGS.exists():
        return
    env = json.loads(SETTINGS.read_text(encoding="utf-8")).get("env", {})
    for k in missing:
        if isinstance(env.get(k), str):
            os.environ[k] = env[k]
    os.environ.setdefault("PYTHONUTF8", "1")


def paper_guard(env: dict[str, str] | None = None, base_url: str = PAPER_URL) -> None:
    env = dict(os.environ) if env is None else env
    if base_url != PAPER_URL:
        raise GuardError("base URL %s is not the paper endpoint" % base_url)
    if env.get("ALPACA_PAPER", "").lower() != "true":
        raise GuardError("ALPACA_PAPER is not 'true'; refusing to trade")
    key = env.get("ALPACA_API_KEY", "")
    if not key or not env.get("ALPACA_SECRET_KEY"):
        raise GuardError("ALPACA_API_KEY / ALPACA_SECRET_KEY are not set")
    if not key.startswith("PK"):
        raise GuardError("the API key is not a paper key (paper keys start with PK)")


class Alpaca:
    def __init__(self) -> None:
        paper_guard()
        self.s = requests.Session()
        self.s.headers.update({"APCA-API-KEY-ID": os.environ["ALPACA_API_KEY"],
                               "APCA-API-SECRET-KEY": os.environ["ALPACA_SECRET_KEY"]})

    def _req(self, method: str, url: str, **kw: Any) -> Any:
        for attempt in range(4):
            r = self.s.request(method, url, timeout=20, **kw)
            if r.status_code == 429 or r.status_code >= 500:
                wait = float(r.headers.get("Retry-After", 0) or 0) or (2 ** attempt + 0.3 * attempt)
                time.sleep(min(wait, 30))
                continue
            if r.status_code >= 400:
                raise RuntimeError("%s %s -> %d %s" % (method, url, r.status_code, r.text[:300]))
            return r.json() if r.content else None
        raise RuntimeError("%s %s: still failing after retries" % (method, url))

    def get(self, path: str, **params: Any) -> Any:
        return self._req("GET", PAPER_URL + path, params=params or None)

    def post(self, path: str, body: JSON) -> Any:
        return self._req("POST", PAPER_URL + path, json=body)

    def delete(self, path: str) -> Any:
        return self._req("DELETE", PAPER_URL + path)

    def last_price(self, symbol: str) -> float | None:
        d = self._req("GET", "%s/v2/stocks/%s/trades/latest" % (DATA_URL, symbol), params={"feed": "iex"})
        p = (d or {}).get("trade", {}).get("p")
        return float(p) if p else None


# ---------------------------------------------------------------- files and log
def read_json(path: Path) -> JSON | None:
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError:
        return None


def ny_now() -> datetime:
    return datetime.now(NY)


def log(event: str, **fields: Any) -> None:
    rec = {"at": datetime.now(timezone.utc).isoformat(timespec="seconds"), "event": event, **fields}
    path = Path("trader/state/autopaper.jsonl")
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a", encoding="utf-8") as f:
        f.write(json.dumps(rec) + "\n")
    print("[%s] %s %s" % (rec["at"], event, json.dumps(fields) if fields else ""))


def today_log(day: str) -> list[JSON]:
    path = Path("trader/state/autopaper.jsonl")
    if not path.exists():
        return []
    out = []
    for line in path.read_text(encoding="utf-8").splitlines():
        rec = json.loads(line)
        if rec.get("day") == day:
            out.append(rec)
    return out


def step(script: str, *args: str) -> subprocess.CompletedProcess[str]:
    path = MODULES / script
    proc = subprocess.run([sys.executable, str(path), *args], capture_output=True, text=True,
                          encoding="utf-8", errors="replace", timeout=STEP_TIMEOUT)
    return proc


# ---------------------------------------------------------------- decisions
def in_window(now: datetime, start: str, end: str) -> bool:
    hm = now.strftime("%H:%M")
    return now.weekday() < 5 and start <= hm < end


def edge_ok(tm: JSON, min_sessions: int = 10) -> Edge:
    mc, hist = tm.get("mc") or {}, tm.get("history") or {}
    mc_r, hist_r = mc.get("avg_R"), hist.get("avg_R")
    if mc_r is None or hist_r is None:
        return Edge(False, "timemachine has no avg_R")
    if (hist.get("triggered") or 0) < min_sessions:
        return Edge(False, "only %s triggered sessions in history" % hist.get("triggered"))
    if mc_r <= 0 or hist_r <= 0:
        return Edge(False, "avg_R mc %.3f / history %.3f is not positive" % (mc_r, hist_r))
    return Edge(True, "avg_R mc %.3f / history %.3f over %d sessions" % (mc_r, hist_r, hist["triggered"]))


def price_ok(last: float | None, plan: JSON, max_drift_r: float = 0.25) -> Edge:
    """A trigger from earlier bars is only worth taking while price is still near the planned entry."""
    if last is None:
        return Edge(False, "no last price")
    entry, stop, target = plan["entry"], plan["stop"], plan["target"]
    risk = entry - stop
    if not stop < last < target:
        return Edge(False, "last %.2f is outside stop %.2f / target %.2f" % (last, stop, target))
    if abs(last - entry) > max_drift_r * risk:
        return Edge(False, "last %.2f drifted more than %.2fR from entry %.2f" % (last, max_drift_r, entry))
    return Edge(True, "last %.2f near entry %.2f" % (last, entry))


def bracket_body(order: JSON, client_id: str) -> JSON:
    if order.get("order_class") != "bracket" or order.get("side") != "buy":
        raise ValueError("only long bracket orders are automated, got %s %s" % (order.get("side"), order.get("order_class")))
    return {"symbol": order["symbol"], "qty": str(order["qty"]), "side": "buy", "type": "market",
            "time_in_force": "day", "order_class": "bracket", "client_order_id": client_id,
            "take_profit": {"limit_price": str(order["take_profit_limit_price"])},
            "stop_loss": {"stop_price": str(order["stop_loss_stop_price"])}}


# ---------------------------------------------------------------- trade
def candidates(watchlist: JSON, skip: set[str], limit: int) -> list[str]:
    hits = [h for h in watchlist.get("hits", []) if "orb" in h.get("setups", ["orb"])]
    # freshest breakouts first: older triggers have usually run away from the entry
    hits.sort(key=lambda h: (-int(h.get("bar_index", 0)), h.get("pct_over", 0)))
    out: list[str] = []
    for h in hits:
        if h["symbol"] not in skip and h["symbol"] not in out:
            out.append(h["symbol"])
    return out[:limit]


def try_symbol(api: Alpaca, sym: str, day: str) -> bool:
    for f in ("entry.json", "plan.json", "timemachine.json", "orders.json"):
        Path("trader", f).unlink(missing_ok=True)
    step("trader-entry/entry.py", "check", sym, "--write")
    entry = read_json(Path("trader/entry.json"))
    if not entry or entry.get("status") != "triggered":
        status = (entry or {}).get("status", "missing")
        log("skip", day=day, symbol=sym, why="entry %s" % status, final=status == "expired")
        return False
    p = step("trader-exit/exit.py", "plan", "--from", "trader/entry.json", "--write")
    plan = read_json(Path("trader/plan.json"))
    if not plan:
        log("skip", day=day, symbol=sym, why="exit plan failed: %s" % p.stderr.strip()[-200:])
        return False
    step("trader-timemachine/timemachine.py", "run", "--plan", "trader/plan.json", "--write")
    tm = read_json(Path("trader/timemachine.json"))
    edge = edge_ok(tm or {})
    if not edge.ok:
        log("skip", day=day, symbol=sym, why=edge.why, final=True)
        return False
    px = price_ok(api.last_price(sym), tm["plan"])
    if not px.ok:
        log("skip", day=day, symbol=sym, why=px.why)
        return False
    step("trader-budget/size.py", "--write")
    orders = read_json(Path("trader/orders.json"))
    if not orders or not orders.get("orders"):
        log("skip", day=day, symbol=sym, why="size.py wrote no order")
        return False
    step("trader-risk/check.py")
    risk = read_json(Path("trader/state/risk.json")) or {}
    res = (risk.get("results") or [{}])[0]
    if res.get("verdict") != "PASS":
        log("skip", day=day, symbol=sym, why="risk %s: %s" % (res.get("verdict"), res.get("reasons")))
        return False
    ap = step("trader-broker/ticket.py", "approve", "--index", "1", "--reply", APPROVAL_REPLY)
    if ap.returncode != 0:
        log("skip", day=day, symbol=sym, why="ticket approve refused: %s" % (ap.stdout + ap.stderr).strip()[-300:])
        return False
    order = orders["orders"][0]
    body = bracket_body(order, "ap-%s-%s" % (day, res["fingerprint"]))
    try:
        placed = api.post("/v2/orders", body)
    except RuntimeError as e:
        step("trader-broker/ticket.py", "result", "--index", "1", "--status", "failed", "--note", str(e)[:200])
        log("order_failed", day=day, symbol=sym, error=str(e))
        return False
    filled = wait_fill(api, placed["id"])
    args = ["result", "--index", "1", "--status", "placed", "--broker-id", placed["id"]]
    if filled:
        args += ["--filled-qty", filled[0], "--filled-price", filled[1]]
    step("trader-broker/ticket.py", *args)
    log("placed", day=day, symbol=sym, order_id=placed["id"], qty=body["qty"],
        stop=body["stop_loss"]["stop_price"], target=body["take_profit"]["limit_price"],
        fill=filled, edge=edge.why)
    return True


def wait_fill(api: Alpaca, order_id: str, seconds: int = 15) -> tuple[str, str] | None:
    for _ in range(seconds):
        o = api.get("/v2/orders/%s" % order_id)
        if o.get("status") == "filled":
            return str(o["filled_qty"]), str(o["filled_avg_price"])
        time.sleep(1)
    return None


def cmd_trade(a: argparse.Namespace) -> int:
    api = Alpaca()
    cfg = read_json(Path("trader/config.json")) or {}
    now = ny_now()
    day = now.strftime("%Y-%m-%d")
    if not api.get("/v2/clock").get("is_open"):
        print("market closed")
        return 0
    if not in_window(now, cfg.get("no_entries_before", "09:45"), cfg.get("no_entries_after", "15:30")):
        print("outside the entry window")
        return 0
    acct = api.get("/v2/account")
    day_pl = float(acct["equity"]) - float(acct["last_equity"])
    if day_pl <= -float(cfg.get("max_daily_loss_usd", 150)):
        print("daily loss limit hit: %.2f" % day_pl)
        return 0
    placed_today = [r for r in today_log(day) if r["event"] == "placed"]
    if len(placed_today) >= int(cfg.get("max_trades_per_day", 3)):
        print("max trades for today reached")
        return 0
    held = {p["symbol"] for p in api.get("/v2/positions")} | {o["symbol"] for o in api.get("/v2/orders", status="open")}
    tried = {r["symbol"] for r in today_log(day) if r["event"] in ("placed", "skip") and r.get("final")}
    scan = step("trader-scanner/scan.py", "orb", "--watchlist", str(Path(a.symbols).resolve()), "--quiet")
    wl = read_json(Path("trader/watchlist.json"))
    if not wl or wl.get("mode") != "orb":
        log("scan_failed", day=day, out=(scan.stdout + scan.stderr).strip()[-300:])
        return 1
    syms = candidates(wl, held | {r["symbol"] for r in placed_today} | tried, a.max_candidates)
    log("scan", day=day, hits=len(wl.get("hits", [])), candidates=syms)
    for sym in syms:
        if try_symbol(api, sym, day):
            return 0
    return 0


# ---------------------------------------------------------------- flatten
def cmd_flatten(_: argparse.Namespace) -> int:
    api = Alpaca()
    day = ny_now().strftime("%Y-%m-%d")
    mine = {r["symbol"] for r in today_log(day) if r["event"] == "placed"}
    if not mine:
        print("nothing opened by the bot today")
        return 0
    for o in api.get("/v2/orders", status="open", nested="true"):
        if o["symbol"] in mine:
            api.delete("/v2/orders/%s" % o["id"])
            log("cancelled", day=day, symbol=o["symbol"], order_id=o["id"])
    positions = {p["symbol"]: p for p in api.get("/v2/positions")}
    for sym in sorted(mine & positions.keys()):
        res = api.delete("/v2/positions/%s" % sym)
        log("flattened", day=day, symbol=sym, qty=positions[sym]["qty"],
            unrealized_pl=positions[sym]["unrealized_pl"], order_id=(res or {}).get("id"))
    return 0


def cmd_tick(a: argparse.Namespace) -> int:
    cfg = read_json(Path("trader/config.json")) or {}
    now = ny_now()
    if now.weekday() >= 5:
        return 0
    hm = now.strftime("%H:%M")
    if cfg.get("flat_by", "15:55") <= hm < "16:30":
        cmd_flatten(a)
        return cmd_report(a) if hm >= "16:05" else 0
    return cmd_trade(a)


def cmd_report(_: argparse.Namespace) -> int:
    """End-of-day summary -> reports/<day>/paper.md (written once per day)."""
    api = Alpaca()
    day = ny_now().strftime("%Y-%m-%d")
    out = Path("reports", day, "paper.md")
    if out.exists():
        return 0
    acct = api.get("/v2/account")
    equity, last = float(acct["equity"]), float(acct["last_equity"])
    events = today_log(day)
    mine = {r["symbol"] for r in events if r["event"] == "placed"}
    after = datetime(*map(int, day.split("-")), tzinfo=NY).isoformat()
    fills = [o for o in api.get("/v2/orders", status="closed", after=after, limit=500, nested="true")
             if o["symbol"] in mine and o.get("filled_at")]
    lines = ["# Paper trading %s" % day, "",
             "Equity %.2f, day P/L %+.2f (%+.2f %%)." % (equity, equity - last, (equity / last - 1) * 100 if last else 0),
             "", "## Fills", ""]
    for o in fills:
        lines.append("- %s %s %s %s @ %s (%s)" % (o["filled_at"][11:16], o["side"], o["filled_qty"], o["symbol"],
                                                  o["filled_avg_price"], o["type"]))
        for leg in o.get("legs") or []:
            if leg.get("filled_at"):
                lines.append("  - %s %s %s @ %s (%s)" % (leg["filled_at"][11:16], leg["side"], leg["filled_qty"],
                                                         leg["filled_avg_price"], leg["type"]))
    if not fills:
        lines.append("- none")
    skips = [r for r in events if r["event"] == "skip"]
    lines += ["", "## Decisions", "", "- placed: %s" % (", ".join(sorted(mine)) or "none"),
              "- skipped %d checks; last reasons:" % len(skips)]
    lines += ["  - %s: %s" % (r["symbol"], r["why"]) for r in skips[-8:]]
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text("\n".join(lines) + "\n", encoding="utf-8")
    log("report", day=day, path=str(out.resolve()), day_pl=round(equity - last, 2))
    return 0


def cmd_status(_: argparse.Namespace) -> int:
    api = Alpaca()
    acct = api.get("/v2/account")
    day = ny_now().strftime("%Y-%m-%d")
    print("account %s equity %s cash %s" % (acct["status"], acct["equity"], acct["cash"]))
    for p in api.get("/v2/positions"):
        print("position %s %s @ %s  P/L %s" % (p["symbol"], p["qty"], p["avg_entry_price"], p["unrealized_pl"]))
    for r in today_log(day):
        print(json.dumps(r))
    return 0


# ---------------------------------------------------------------- selftest
def cmd_selftest(_: argparse.Namespace) -> int:
    sys.path.insert(0, str(MODULES / "trader-broker"))
    import ticket  # noqa: PLC0415 - the module lives next to this one, not on the path

    order = {"symbol": "AMZN", "side": "buy", "qty": "11", "type": "market", "order_class": "bracket",
             "take_profit_limit_price": "258.87", "stop_loss_stop_price": "246.33"}
    ok, why = ticket.parse_yes(APPROVAL_REPLY, order, ["AMZN", "MSFT"])
    assert ok, why
    good = {"ALPACA_PAPER": "true", "ALPACA_API_KEY": "PKX", "ALPACA_SECRET_KEY": "s"}
    paper_guard(good)
    for env, url in ((dict(good, ALPACA_PAPER="false"), PAPER_URL), (dict(good, ALPACA_API_KEY="AKX"), PAPER_URL),
                     (good, "https://api.alpaca.markets"), ({}, PAPER_URL)):
        try:
            paper_guard(env, url)
        except GuardError:
            continue
        raise AssertionError("guard let %s %s through" % (env.get("ALPACA_API_KEY"), url))
    assert not edge_ok({"mc": {"avg_R": 0.04}, "history": {"avg_R": -0.03, "triggered": 34}}).ok
    assert not edge_ok({"mc": {"avg_R": 0.04}, "history": {"avg_R": 0.1, "triggered": 5}}).ok
    assert edge_ok({"mc": {"avg_R": 0.04}, "history": {"avg_R": 0.1, "triggered": 34}}).ok
    plan = {"entry": 100.0, "stop": 98.0, "target": 104.0}
    assert price_ok(100.4, plan).ok and not price_ok(100.6, plan).ok and not price_ok(97.0, plan).ok
    assert not price_ok(None, plan).ok
    t = datetime(2026, 11, 3, 9, 44, tzinfo=NY)
    assert not in_window(t, "09:45", "15:30") and in_window(t.replace(minute=45), "09:45", "15:30")
    assert not in_window(datetime(2026, 11, 7, 10, 0, tzinfo=NY), "09:45", "15:30")  # Saturday
    body = bracket_body(order, "ap-x")
    assert body["stop_loss"] == {"stop_price": "246.33"} and body["take_profit"] == {"limit_price": "258.87"}
    try:
        bracket_body(dict(order, side="sell"), "ap-x")
    except ValueError:
        pass
    else:
        raise AssertionError("short bracket was accepted")
    wl = {"hits": [{"symbol": "A", "bar_index": 3, "pct_over": 1}, {"symbol": "B", "bar_index": 9, "pct_over": 2},
                   {"symbol": "C", "bar_index": 9, "pct_over": 0.5}]}
    assert candidates(wl, {"C"}, 5) == ["B", "A"]
    print("selftest OK")
    return 0


def main() -> int:
    load_env()
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--home", default=str(DEFAULT_HOME), help="folder that holds trader/ (default ~/trading-paper)")
    ap.add_argument("--symbols", default=str(Path(__file__).with_name("liquid.txt")), help="tickers to scan")
    ap.add_argument("--max-candidates", type=int, default=6)
    sub = ap.add_subparsers(dest="cmd", required=True)
    for name in ("tick", "trade", "flatten", "report", "status", "selftest"):
        sub.add_parser(name)
    a = ap.parse_args()
    if a.cmd == "selftest":
        return cmd_selftest(a)
    home = Path(a.home)
    if not (home / "trader" / "config.json").exists():
        raise SystemExit("no %s; copy a trader/config.json with paper: true there" % (home / "trader" / "config.json"))
    os.chdir(home)
    if (read_json(Path("trader/config.json")) or {}).get("paper") is not True:
        raise GuardError("trader/config.json does not say paper: true")
    return {"tick": cmd_tick, "trade": cmd_trade, "flatten": cmd_flatten, "report": cmd_report,
            "status": cmd_status}[a.cmd](a)


if __name__ == "__main__":
    sys.exit(main())
