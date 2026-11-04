"""Daily regime/research batch: runs every free-data research module into ~/trading-paper/reports/<date>/.

FMP free quota is used first; Yahoo / Nasdaq / ForexFactory / SEC fallbacks cover the rest.
"""

from __future__ import annotations

import argparse
import subprocess
import sys
from datetime import date, timedelta
from pathlib import Path

MODULES = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(Path(__file__).resolve().parent))
from autopaper import load_env  # noqa: E402
LIQUID = Path(__file__).resolve().parent / "liquid.txt"


def run(name: str, args: list[str], out: Path, timeout: int = 900) -> tuple[str, int, str]:
    log = out / f"{name}.log"
    try:
        p = subprocess.run([sys.executable, *args], cwd=out, capture_output=True, text=True,
                           encoding="utf-8", errors="replace", timeout=timeout)
        code, text = p.returncode, p.stdout + "\n--- stderr ---\n" + p.stderr
    except subprocess.TimeoutExpired:
        code, text = -1, f"timeout after {timeout}s"
    log.write_text(text, encoding="utf-8")
    tail = "\n".join(l for l in p.stdout.splitlines()[-6:]) if code != -1 else text
    return name, code, tail


def latest_json(folder: Path) -> str | None:
    files = sorted(folder.glob("*.json"), key=lambda f: f.stat().st_mtime)
    return str(files[-1]) if files else None


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--home", default=str(Path.home() / "trading-paper"))
    a = ap.parse_args()
    load_env()  # scheduled tasks do not inherit Claude settings env (FMP key, SEC UA)
    today = date.today()
    out = Path(a.home) / "reports" / today.isoformat()
    out.mkdir(parents=True, exist_ok=True)
    m = lambda rel: str(MODULES / rel)  # noqa: E731
    d = lambda sub: str(out / sub)  # noqa: E731
    universe = LIQUID.read_text(encoding="utf-8").split()
    steps = [
        ("breadth", [m("market-breadth-analyzer/scripts/market_breadth_analyzer.py"), "--output-dir", d("breadth")]),
        ("uptrend", [m("uptrend-analyzer/scripts/uptrend_analyzer.py"), "--output-dir", d("uptrend")]),
        ("market_top", [m("market-top-detector/scripts/market_top_detector.py"), "--output-dir", d("market_top")]),
        ("ftd", [m("ftd-detector/scripts/ftd_detector.py"), "--output-dir", d("ftd")]),
        ("ibd", [m("ibd-distribution-day-monitor/scripts/ibd_monitor.py"), "--output-dir", d("ibd")]),
        ("macro", [m("macro-regime-detector/scripts/macro_regime_detector.py"), "--output-dir", d("macro")]),
        ("economic_calendar", [m("economic-calendar-fetcher/scripts/get_economic_calendar.py"),
                               "--from", today.isoformat(), "--to", (today + timedelta(days=7)).isoformat(),
                               "--output", d("economic_calendar.md")]),
        ("earnings_calendar", [m("earnings-calendar/scripts/fetch_earnings_fmp.py"),
                               today.isoformat(), (today + timedelta(days=7)).isoformat()]),
        ("pead", [m("pead-screener/scripts/screen_pead.py"), "--output-dir", d("pead")]),
        ("earnings_trades", [m("earnings-trade-analyzer/scripts/analyze_earnings_trades.py"), "--output-dir", d("earnings_trades")]),
        ("momentum_burst", [m("stockbee-momentum-burst-screener/scripts/screen_momentum_burst.py"),
                            "--universe-file", str(LIQUID), "--output-dir", d("momentum_burst")]),
        ("vcp", [m("vcp-screener/scripts/screen_vcp.py"), "--universe", *universe, "--output-dir", d("vcp")]),
    ]
    for n, args in steps:
        if "--output-dir" in args:
            Path(args[args.index("--output-dir") + 1]).mkdir(exist_ok=True)
    results = [run(n, args, out) for n, args in steps]
    coach = [m("exposure-coach/scripts/calculate_exposure.py"), "--output-dir", d("exposure")]
    for flag, sub in (("--breadth", "breadth"), ("--uptrend", "uptrend"), ("--top-risk", "market_top"),
                      ("--ftd", "ftd"), ("--regime", "macro")):
        j = latest_json(out / sub)
        if j:
            coach += [flag, j]
    results.append(run("exposure", coach, out))
    lines = [f"# Daily research {today.isoformat()}", "", "| step | exit | |", "|---|---|---|"]
    lines += [f"| {n} | {c} | [{n}.log]({n}.log) |" for n, c, _ in results]
    for n, c, tail in results:
        lines += ["", f"## {n}", "```", tail, "```"]
    (out / "summary.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(out / "summary.md")
    return 0 if all(c == 0 for _, c, _ in results) else 1


if __name__ == "__main__":
    sys.exit(main())
