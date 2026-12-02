#!/usr/bin/env python3
"""
authenticity_gate.py — Anti-Generic & Authorial Voice Quality Gate.

Checks script, bible, words.json, and shots.json against modules/viral/AUTHENTICITY.md:
  * AI-slop & banned openers (zero tolerance)
  * Template-cloning ("You see," underdog formula stack) & vague copy
  * Rhythmic contrast (sentence-length stddev >= 3.0; beat pauses 0.35-1.20s for Tier B)
  * Locked Voice Persona & Authenticity Gate >= 7/10 (when --bible provided)
  * Shot-size variety / no >2 consecutive identical shot_size values (when --shots provided)

Exit 0 = PASS, 1 = FAIL, 2 = input/tool error.
Final stdout line (unless --json): AUTHENTICITY GATE: PASS|FAIL.
"""
from __future__ import annotations

import argparse
import json
import math
import re
import sys
import tempfile
from pathlib import Path
from typing import Any

SLOP_WORDS = (
    "delve",
    "landscape",
    "game-changer",
    "fascinating",
    "incredible",
    "journey",
    "unpack",
    "tapestry",
    "realm",
    "synergy",
    "leverage",
    "unleash",
    "robust",
    "it's worth noting",
    "at the end of the day",
    "in conclusion",
)

BANNED_OPENERS = (
    r"^\s*today\s+we(?:'re| are)\s+going\s+to\b",
    r"^\s*have\s+you\s+ever\s+wondered\b",
    r"^\s*in\s+this\s+video\b",
    r"^\s*welcome\s+back\b",
    r"^\s*did\s+you\s+know\b",
)

VAGUE_QUANTIFIERS = (
    r"\bhundreds\s+of\b",
    r"\bthousands\s+of\b",
    r"\bmany\s+people\b",
    r"\ba\s+lot\s+of\b",
)

INTENSIFIERS_RE = re.compile(r"\b(very|really|so|super)\b", re.IGNORECASE)

PERSONAS = (
    "Deadpan Absurdist",
    "Sardonic Chronicler",
    "Precision Systems Thinker",
    "Calm Primary-Source Investigator",
    "Atmospheric World-Builder",
    "Unfiltered Conversationalist",
)

BEAT_PAUSE_ARCHETYPES = {"deadpan-stick", "tactical-map-history", "atmospheric-doc"}


def _split_sentences(text: str) -> list[str]:
    parts = re.split(r"[.!?]+(?:\s+|$)", text.strip())
    return [p.strip() for p in parts if p.strip()]


def _word_count(text: str) -> int:
    return len(re.findall(r"\b\w+(?:['’-]\w+)?\b", text, flags=re.UNICODE))


def _load_words(words_path: Path) -> list[tuple[float, float]]:
    data = json.loads(words_path.read_text(encoding="utf-8"))
    items = data.get("words", data) if isinstance(data, dict) else data
    out: list[tuple[float, float]] = []
    if not isinstance(items, list):
        return out
    for w in items:
        if not isinstance(w, dict):
            continue
        st = w.get("start", w.get("start_s"))
        en = w.get("end", w.get("end_s"))
        if st is not None and en is not None:
            out.append((float(st), float(en)))
    return out


def evaluate_authenticity(
    script_text: str,
    bible_text: str | None = None,
    shots_data: Any = None,
    words_spans: list[tuple[float, float]] | None = None,
    archetype: str = "auto",
) -> dict[str, Any]:
    hard_fails: list[dict[str, str]] = []
    warnings: list[dict[str, str]] = []

    words_total = _word_count(script_text)
    sentences = _split_sentences(script_text)
    sent_lengths = [_word_count(s) for s in sentences]

    # 1. AI-slop & banned openers
    found_slop = [w for w in SLOP_WORDS if re.search(rf"\b{re.escape(w)}\b", script_text, re.IGNORECASE)]
    if found_slop:
        hard_fails.append({
            "check": "ai_slop",
            "detail": f"AI-slop phrases detected: {', '.join(found_slop)}",
            "fix": "Replace each slop phrase with a concrete physical object or measured number.",
        })

    for pat in BANNED_OPENERS:
        if re.search(pat, script_text, re.IGNORECASE):
            hard_fails.append({
                "check": "banned_opener",
                "detail": f"Hook matches banned opener pattern: {pat}",
                "fix": "Delete the generic intro; open mid-action or on a concrete anomaly.",
            })
            break

    # 2. Template cloning & vague copy
    has_you_see = bool(re.search(r"\byou\s+see,", script_text, re.IGNORECASE))
    has_rival_mock = bool(re.search(r"\b(laughs?|mock(?:s|ed|ing)?|scoff(?:s|ed)?|idiot|fool)\b", script_text, re.IGNORECASE))
    if has_you_see and has_rival_mock:
        warnings.append({
            "check": "template_clone",
            "detail": "Script combines 'You see,' transition with mocking-rival cliché.",
            "fix": "Vary structure and reveal mechanism in your locked Authorial Voice Persona.",
        })

    intensifiers = len(INTENSIFIERS_RE.findall(script_text))
    max_intensifiers = max(2, int((words_total / 150.0) * 2))
    if intensifiers > max_intensifiers:
        warnings.append({
            "check": "empty_intensifiers",
            "detail": f"{intensifiers} empty intensifiers (very/really/so/super) in {words_total} words (max {max_intensifiers}).",
            "fix": "Cut empty intensifiers and replace with measured facts.",
        })

    vague_hits = [p for p in VAGUE_QUANTIFIERS if re.search(p, script_text, re.IGNORECASE)]
    if vague_hits:
        warnings.append({
            "check": "vague_quantifiers",
            "detail": f"Vague quantifiers found ({len(vague_hits)} patterns) instead of exact numbers.",
            "fix": "Replace vague quantities with specific verified numbers.",
        })

    # 3. Rhythmic contrast
    sent_std = 0.0
    if len(sent_lengths) >= 5:
        mean_l = sum(sent_lengths) / len(sent_lengths)
        var_l = sum((x - mean_l) ** 2 for x in sent_lengths) / len(sent_lengths)
        sent_std = round(math.sqrt(var_l), 2)
        if sent_std < 3.0:
            warnings.append({
                "check": "flat_cadence",
                "detail": f"Sentence-length stddev {sent_std:.2f} < 3.0 across {len(sent_lengths)} sentences.",
                "fix": "Mix short 3-5 word punch lines with longer descriptive beats.",
            })

    beat_pauses = None
    if words_spans and len(words_spans) >= 2:
        gaps = [words_spans[i + 1][0] - words_spans[i][1] for i in range(len(words_spans) - 1)]
        beat_pauses = sum(1 for g in gaps if 0.35 <= g <= 1.20)
        if archetype in BEAT_PAUSE_ARCHETYPES and beat_pauses == 0:
            hard_fails.append({
                "check": "missing_beat_pauses",
                "detail": f"Archetype '{archetype}' has 0 intentional beat pauses (0.35-1.20s).",
                "fix": "Insert 0.35-0.80s comedic beat drops or 0.6-1.2s documentary holds before reveals.",
            })

    # 4. Bible persona & score check
    matched_persona = None
    bible_score = None
    if bible_text is not None:
        for p in PERSONAS:
            if p.lower() in bible_text.lower():
                matched_persona = p
                break
        if not matched_persona:
            hard_fails.append({
                "check": "missing_persona",
                "detail": "No recognized Authorial Voice Persona locked in bible.md.",
                "fix": f"Lock one Persona from AUTHENTICITY.md: {', '.join(PERSONAS)}.",
            })
        if "motif" not in bible_text.lower() and "metaphor" not in bible_text.lower():
            warnings.append({
                "check": "missing_episode_motif",
                "detail": "bible.md does not explicitly name a Bespoke Episode Visual Motif.",
                "fix": "Add one episode-specific visual motif/counterpoint plan to bible.md.",
            })
        m_score = re.search(r"(?:Authenticity\s+Gate|Authenticity\s+Score|Total)\D{0,25}(\d+)\s*/\s*10", bible_text, re.IGNORECASE)
        if m_score:
            bible_score = int(m_score.group(1))
            if bible_score < 7:
                hard_fails.append({
                    "check": "authenticity_score_low",
                    "detail": f"Authenticity Gate score {bible_score}/10 < 7/10 minimum.",
                    "fix": "Raise weak dimensions per AUTHENTICITY.md §5 before proceeding.",
                })

    # 5. Shots variety check
    consecutive_same = 0
    if isinstance(shots_data, (list, dict)):
        shot_list = shots_data.get("shots", []) if isinstance(shots_data, dict) else shots_data
        prev_size = None
        run_len = 0
        for sh in shot_list:
            if not isinstance(sh, dict):
                continue
            sz = sh.get("shot_size")
            if not sz:
                continue
            if sz == prev_size:
                run_len += 1
                consecutive_same = max(consecutive_same, run_len)
            else:
                prev_size = sz
                run_len = 1
        if consecutive_same > 2:
            warnings.append({
                "check": "shot_size_repetition",
                "detail": f"{consecutive_same} consecutive shots share the same shot_size (max 2).",
                "fix": "Alternate framing (CU / macro board / two-shot / wide) and add counterpoint shots.",
            })

    passed = len(hard_fails) == 0
    return {
        "ok": passed,
        "archetype": archetype,
        "metrics": {
            "word_count": words_total,
            "sentence_count": len(sentences),
            "sentence_len_std": sent_std,
            "intensifiers": intensifiers,
            "beat_pauses_035_120": beat_pauses,
            "locked_persona": matched_persona,
            "bible_authenticity_score": bible_score,
            "max_consecutive_shot_size": consecutive_same,
        },
        "hard_fails": hard_fails,
        "warnings": warnings,
    }


def _run_self_test() -> int:
    slop_script = (
        "Have you ever wondered why trains are so amazing? "
        "Let us delve into the fascinating landscape of this game-changer journey. "
        "It is very really super interesting for many people."
    )
    bad = evaluate_authenticity(slop_script, archetype="deadpan-stick")
    assert not bad["ok"], f"Expected generic slop script to FAIL, got: {bad}"

    good_script = (
        "In 1912, three French customs clerks measured a giraffe with a baker's broom. "
        "It worked. "
        "Nobody expected a six-foot wooden handle to settle a border dispute across four alpine passes. "
        "Wait for the receipt. "
        "By noon, forty-seven goats were stamped, weighed, and officially listed as maritime cargo."
    )
    good_bible = (
        "# Project Bible\n"
        "- Voice Persona: Deadpan Absurdist\n"
        "- Bespoke Episode Visual Motif: Rubber stamp ledger\n"
        "- Authenticity Gate: Total 9/10\n"
    )
    good_words = [(0.1, 0.5), (0.55, 0.9), (1.40, 1.8), (1.85, 2.3), (2.90, 3.3)]
    good_shots = [{"shot_size": "cu"}, {"shot_size": "macro"}, {"shot_size": "wide"}]
    good = evaluate_authenticity(
        good_script,
        bible_text=good_bible,
        shots_data=good_shots,
        words_spans=good_words,
        archetype="deadpan-stick",
    )
    assert good["ok"], f"Expected authentic script to PASS, got: {good}"
    print("SELF-TEST: PASS")
    return 0


def main() -> int:
    p = argparse.ArgumentParser(
        description="Gate G2/G8 Authenticity Check — detect generic AI-slop, flat cadence, and missing Voice Persona.",
        formatter_class=argparse.ArgumentDefaultsHelpFormatter,
    )
    p.add_argument("--script", type=Path, default=None, help="Path to plain-text narration script")
    p.add_argument("--bible", type=Path, default=None, help="Optional path to bible.md")
    p.add_argument("--shots", type=Path, default=None, help="Optional path to shots.json")
    p.add_argument("--words", type=Path, default=None, help="Optional path to words.json")
    p.add_argument("--archetype", default="auto", help="Target 75-channel archetype name")
    p.add_argument("--json", action="store_true", help="Print JSON only")
    p.add_argument("--self-test", action="store_true", help="Run built-in unit self-test")
    args = p.parse_args()

    if args.self_test:
        return _run_self_test()

    if not args.script or not args.script.is_file():
        msg = "Missing or unreadable --script file"
        print(json.dumps({"ok": False, "error": msg}))
        if not args.json:
            print(f"AUTHENTICITY GATE: FAIL ({msg})")
        return 2

    script_text = args.script.read_text(encoding="utf-8", errors="replace")
    bible_text = args.bible.read_text(encoding="utf-8", errors="replace") if args.bible and args.bible.is_file() else None
    shots_data = json.loads(args.shots.read_text(encoding="utf-8")) if args.shots and args.shots.is_file() else None
    words_spans = _load_words(args.words) if args.words and args.words.is_file() else None

    report = evaluate_authenticity(
        script_text=script_text,
        bible_text=bible_text,
        shots_data=shots_data,
        words_spans=words_spans,
        archetype=args.archetype,
    )

    if args.json:
        print(json.dumps(report, indent=2, ensure_ascii=False))
    else:
        for hf in report["hard_fails"]:
            print(f"FAIL [{hf['check']}]: {hf['detail']} -> FIX: {hf['fix']}")
        for w in report["warnings"]:
            print(f"WARN [{w['check']}]: {w['detail']} -> FIX: {w['fix']}")
        status = "PASS" if report["ok"] else "FAIL"
        print(f"AUTHENTICITY GATE: {status}")

    return 0 if report["ok"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
