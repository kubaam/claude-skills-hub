#!/usr/bin/env python3
"""
reel.py - the whole /ig-reel gate in one call.

Runs every tool in the pack against a reel work folder and prints one verdict:

    hooks.txt     three spoken hooks, one per line, best guess first
    script.txt    the spoken script, one beat per line, line 1 is the hook
    caption.txt   the caption

    hookscore.py  -> the hook ranking            (gate: top hook >= 50)
    humanize.py   -> script.clean.txt            (gate: no structural tells)
    detect.py     -> human score of the script   (gate: PASS)
    beats.py      -> timed beat sheet            (gate: no blocking notes)
    humanize.py   -> caption.clean.txt           (gate: no structural tells)
    caption.py    -> caption lint                (gate: READY)

The cleaned files are what ships. Exit 0 when every gate passes (READY),
1 when something needs a rewrite (FIX), 2 on bad input.

Usage:
    python reel.py WORKDIR --target 30 --keywords "client contracts,pricing"
    python reel.py WORKDIR --json
"""

import argparse
import json
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
SKILLS = os.path.dirname(HERE)
TOOLS = {
    "hookscore": os.path.join(HERE, "hookscore.py"),
    "beats": os.path.join(HERE, "beats.py"),
    "humanize": os.path.join(SKILLS, "ig-human", "humanize.py"),
    "detect": os.path.join(SKILLS, "ig-human", "detect.py"),
    "caption": os.path.join(SKILLS, "ig-caption", "caption.py"),
}
TOOL_TIMEOUT = 60
MIN_HOOK = 50

# beats.py notes that mean the edit will lose people. The rest are advisory.
BLOCKING_BEAT_NOTES = ("Beat 1 takes", "Beat 1 has no", "Beat(s) ", "Beats ", "No loop")


def tool(name, *args):
    """Run one pack tool with --json and return its parsed output."""
    # -I ignores PYTHONIOENCODING, so UTF-8 mode is forced with -X instead;
    # without it a Windows child writes an em dash as cp1252 and breaks the pipe.
    cmd = [sys.executable, "-I", "-X", "utf8", TOOLS[name], *args, "--json"]
    try:
        proc = subprocess.run(cmd, capture_output=True, encoding="utf-8",
                              timeout=TOOL_TIMEOUT)
    except subprocess.TimeoutExpired as exc:
        raise RuntimeError(f"{name}.py timed out after {TOOL_TIMEOUT}s on {args}") from exc
    try:
        return json.loads(proc.stdout or "")
    except json.JSONDecodeError as exc:
        raise RuntimeError(f"{name}.py exit {proc.returncode} on {args}, "
                           f"no JSON: {proc.stderr.strip() or proc.stdout.strip()}") from exc


def read(path):
    with open(path, encoding="utf-8") as fh:
        return fh.read()


def write(path, text):
    with open(path, "w", encoding="utf-8", newline="\n") as fh:
        fh.write(text)


def clean(src, dst, label, fixes):
    """Humanize src into dst. Structural tells go back as fixes."""
    out = tool("humanize", src)
    write(dst, out["text"])
    rep = out["report"]
    stripped = sum(item["count"] for key in ("invisible", "typographic", "lexical")
                   for item in rep[key])
    for tell in rep["structures"]:
        fixes.append(f"{label}: rewrite structural tell {json.dumps(tell, ensure_ascii=False)}")
    return stripped


def run(workdir, target, wpm, keywords):
    paths = {n: os.path.join(workdir, f"{n}.txt") for n in ("hooks", "script", "caption")}
    missing = [p for p in paths.values() if not os.path.isfile(p)]
    if missing:
        raise FileNotFoundError(f"missing in {workdir}: {', '.join(map(os.path.basename, missing))}")

    fixes, warns = [], []

    hooks = tool("hookscore", paths["hooks"])
    hooks = hooks if isinstance(hooks, list) else [hooks]
    hooks.sort(key=lambda h: h["score"], reverse=True)
    top = hooks[0]
    if top["score"] < MIN_HOOK:
        fixes.append(f"hook: best is {top['score']} {top['verdict']}, under {MIN_HOOK}. "
                     f"Write three new hooks on different formulas.")
    elif top["verdict"] != "STRONG":
        warns.append(f"hook: best is {top['score']} OK, weakest {top['weakest']}")
    for flag in top["flags"]:
        fixes.append(f"hook: {flag}")

    script_lines = [ln.strip() for ln in read(paths["script"]).splitlines() if ln.strip()]
    if not script_lines:
        raise ValueError(f"{paths['script']} is empty")
    if script_lines[0].lower() != top["hook"].strip().lower():
        fixes.append(f"script: line 1 must be the top hook verbatim: \"{top['hook']}\"")

    script_clean = os.path.join(workdir, "script.clean.txt")
    script_stripped = clean(paths["script"], script_clean, "script", fixes)
    human = tool("detect", script_clean)
    if human["verdict"] != "PASS":
        weakest = min(human["checks"].items(), key=lambda kv: kv[1]["score"])
        fixes.append(f"script: human score {human['human_score']} {human['verdict']}, "
                     f"weakest {weakest[0]} ({weakest[1]['detail']})")

    beat_args = [script_clean, "--wpm", str(wpm)] + (["--target", str(target)] if target else [])
    beats = tool("beats", *beat_args)
    for note in beats["notes"]:
        if note.startswith(BLOCKING_BEAT_NOTES) or "over target" in note:
            fixes.append(f"beats: {note}")
        elif note.startswith(("Loops:", "Length is on target")):
            continue
        else:
            warns.append(f"beats: {note}")

    caption_clean = os.path.join(workdir, "caption.clean.txt")
    caption_stripped = clean(paths["caption"], caption_clean, "caption", fixes)
    cap_args = [caption_clean] + (["--keywords", keywords] if keywords else [])
    cap = tool("caption", *cap_args)
    for check in cap["checks"]:
        if check["status"] == "FAIL":
            fixes.append(f"caption: {check['check']} - {check['detail']}")
        elif check["status"] == "WARN":
            warns.append(f"caption: {check['check']} - {check['detail']}")

    return {
        "verdict": "FIX" if fixes else "READY",
        "fixes": fixes,
        "warnings": warns,
        "hooks": [{"score": h["score"], "verdict": h["verdict"], "hook": h["hook"]} for h in hooks],
        "script": {"file": script_clean, "artefacts_stripped": script_stripped,
                   "human_score": human["human_score"], "human_verdict": human["verdict"]},
        "beats": {"total_seconds": beats["total_seconds"], "total_words": beats["total_words"],
                  "count": len(beats["beats"]), "wpm": wpm, "target": target,
                  "sheet": [{"start": b["start"], "dur": b["dur"], "label": b["label"],
                             "text": b["text"]} for b in beats["beats"]]},
        "caption": {"file": caption_clean, "artefacts_stripped": caption_stripped,
                    "verdict": cap["verdict"], "visible": cap["visible"],
                    "characters": cap["characters"], "hashtags": len(cap["hashtags"]),
                    "asks": cap["asks"]},
    }


def stamp(seconds):
    return f"{int(seconds // 60)}:{seconds % 60:04.1f}"


def render(r):
    out = ["", f"REEL PIPELINE  -  {r['verdict']}", "=" * 72, "HOOKS"]
    for i, h in enumerate(r["hooks"]):
        out.append(f"  {'->' if i == 0 else '  '} {h['score']:5.1f} {h['verdict']:<7} {h['hook']}")
    b = r["beats"]
    tgt = f"  target {b['target']}s" if b["target"] else ""
    out += ["", f"BEATS  {b['total_words']} words  ~{b['total_seconds']}s at {b['wpm']:.0f} wpm{tgt}"]
    for beat in b["sheet"]:
        out.append(f"  {stamp(beat['start'])}  {beat['dur']:4.1f}s  {beat['label'] or '':<5} {beat['text']}")
    s, c = r["script"], r["caption"]
    out += ["", f"HUMANIZER  script {s['artefacts_stripped']} stripped, "
                f"score {s['human_score']} {s['human_verdict']}  |  caption {c['artefacts_stripped']} stripped",
            f"CAPTION    {c['characters']} chars, {c['hashtags']} hashtag(s), "
            f"ask: {', '.join(c['asks']) or 'none'}, lint {c['verdict']}"]
    if r["fixes"]:
        out += ["", "FIX BEFORE SHIPPING"] + [f"  - {f}" for f in r["fixes"]]
    if r["warnings"]:
        out += ["", "WARNINGS (decide, do not ignore)"] + [f"  - {w}" for w in r["warnings"]]
    out.append("")
    return "\n".join(out)


def main():
    ap = argparse.ArgumentParser(description="Run the full ig-reel gate on a work folder.")
    ap.add_argument("workdir", help="folder holding hooks.txt, script.txt, caption.txt")
    ap.add_argument("--target", type=float, help="target length in seconds")
    ap.add_argument("--wpm", type=float, default=165, help="speaking rate (default 165)")
    ap.add_argument("--keywords", default="", help="comma-separated caption search terms")
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args()

    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    try:
        result = run(os.path.abspath(args.workdir), args.target, args.wpm, args.keywords)
    except (FileNotFoundError, ValueError, RuntimeError) as exc:
        print(f"reel.py: {exc}", file=sys.stderr)
        sys.exit(2)
    print(json.dumps(result, indent=2, ensure_ascii=False) if args.json else render(result))
    sys.exit(0 if result["verdict"] == "READY" else 1)


if __name__ == "__main__":
    main()
