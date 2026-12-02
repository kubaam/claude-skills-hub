#!/usr/bin/env python3
"""
post_render_learn.py — Automatic Post-Render Self-Improvement Loop.

Runs after every rendered MP4 (render/final.mp4, edit/final.mp4, or master/master.mp4),
measures real media & visual craft telemetry via `qa_check.py` (and `scene_fidelity_gate.py`
when manifest + scene_dir exist), and records deduplicated, actionable lessons into
`state/factory.sqlite` (`lessons` table) so every future video improves automatically.

Usage:
  python -X utf8 scripts/post_render_learn.py --video-id <id> --video <mp4> --db state/factory.sqlite
  python -X utf8 scripts/post_render_learn.py --self-test
"""
from __future__ import annotations

import argparse
import contextlib
import json
import sqlite3
import subprocess
import sys
import tempfile
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

SCRIPTS_DIR = Path(__file__).resolve().parent
QA_SCRIPT = SCRIPTS_DIR / "qa_check.py"
FIDELITY_SCRIPT = SCRIPTS_DIR / "scene_fidelity_gate.py"
AUTH_SCRIPT = SCRIPTS_DIR / "authenticity_gate.py"


def _find_qa_python() -> str:
    candidates = [
        sys.executable,
        str(Path.home() / "Desktop" / "chackere" / "!_AI" / "uzvicneplsnotere" / ".venv" / "Scripts" / "python.exe"),
    ]
    for py in candidates:
        if not py or not Path(py).is_file():
            continue
        r = subprocess.run([py, "-c", "import PIL"], capture_output=True)
        if r.returncode == 0:
            return py
    return sys.executable


def _run_qa(video: Path, platform: str | None, sheet_path: Path, allow_silent: bool, archetype: str = "auto") -> dict[str, Any]:
    py = _find_qa_python()
    cmd = [py, "-X", "utf8", str(QA_SCRIPT), str(video), "--sheet", str(sheet_path), "--archetype", archetype, "--json"]
    if platform:
        cmd.extend(["--platform", platform])
    if allow_silent:
        cmd.append("--allow-silent")
    res = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace")
    if not res.stdout.strip():
        return {"ok": False, "error": res.stderr.strip() or f"qa_check exited {res.returncode}"}
    try:
        return json.loads(res.stdout)
    except json.JSONDecodeError:
        return {"ok": False, "error": res.stdout.strip()[:240]}


def _run_fidelity(manifest: Path, scene_dir: Path) -> dict[str, Any]:
    cmd = [sys.executable, "-X", "utf8", str(FIDELITY_SCRIPT), "--manifest", str(manifest), "--scene-dir", str(scene_dir), "--json"]
    res = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace")
    if not res.stdout.strip():
        return {"ok": False, "issues": []}
    try:
        return json.loads(res.stdout)
    except json.JSONDecodeError:
        return {"ok": False, "issues": []}


def _run_authenticity(script: Path, archetype: str = "auto") -> dict[str, Any]:
    cmd = [sys.executable, "-X", "utf8", str(AUTH_SCRIPT), "--script", str(script), "--archetype", archetype, "--json"]
    res = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace")
    if not res.stdout.strip():
        return {"ok": True, "hard_fails": []}
    try:
        return json.loads(res.stdout)
    except json.JSONDecodeError:
        return {"ok": True, "hard_fails": []}


def extract_lessons(
    video_id: str,
    qa: dict[str, Any],
    fidelity: dict[str, Any] | None,
    authenticity: dict[str, Any] | None = None,
    archetype: str = "auto",
) -> tuple[list[tuple[str, float | None, str | None, str, str]], float | None, float | None]:
    """Return ([(source, timestamp_s, line_ref, lesson, consumer), ...], contrast_std, craft_score)."""
    lessons: list[tuple[str, float | None, str | None, str, str]] = []
    vc = qa.get("visual_craft") if isinstance(qa.get("visual_craft"), dict) else {}
    contrast = float(vc["contrast_std"]) if isinstance(vc, dict) and vc.get("contrast_std") is not None else None
    craft = float(vc["craft_score_10"]) if isinstance(vc, dict) and vc.get("craft_score_10") is not None else None
    edge_energy = float(vc["edge_energy"]) if isinstance(vc, dict) and vc.get("edge_energy") is not None else None

    if contrast is not None and contrast < 54.0 and archetype != "bespoke-vector-essay":
        lessons.append((
            "post_render_learn:qa",
            None,
            None,
            f"[{video_id}] contrast_std={contrast:.1f} < 54.0 target: deepen background shadows and brighten hero/boards to hit 54-65.",
            "animator",
        ))
    if craft is not None and craft < 7.0:
        lessons.append((
            "post_render_learn:qa",
            None,
            None,
            f"[{video_id}] craft_score_10={craft:.1f} < 7.0 target (edge={edge_energy}): add bevels, ink outlines, Fresnel rim light, and bespoke story props.",
            "animator",
        ))
    if isinstance(vc, dict):
        for w in vc.get("warnings", []) or []:
            if "weak_center_hero" in str(w):
                lessons.append((
                    "post_render_learn:qa",
                    None,
                    None,
                    f"[{video_id}] {w}: tighten framing so hero occupies 40-70% of frame height.",
                    "animator",
                ))

    anomalies = qa.get("anomalies") if isinstance(qa.get("anomalies"), dict) else {}
    for b in (anomalies.get("black_spans") or [])[:3]:
        ts = float(b.get("start", 0.0))
        lessons.append((
            "post_render_learn:qa",
            ts,
            None,
            f"[{video_id}] black frame at {ts:.2f}s ({b.get('dur', 0):.2f}s): eliminate blank transition/start frames.",
            "animator",
        ))
    for fr in (anomalies.get("freeze_spans") or [])[:3]:
        ts = float(fr.get("start", 0.0))
        lessons.append((
            "post_render_learn:qa",
            ts,
            None,
            f"[{video_id}] frozen span at {ts:.2f}s ({fr.get('dur', 0):.2f}s): add continuous camera drift or secondary character/prop motion.",
            "animator",
        ))

    loud = qa.get("loudness") if isinstance(qa.get("loudness"), dict) else {}
    lufs = loud.get("integrated_lufs")
    tp = loud.get("true_peak_dbtp")
    if lufs is not None and abs(float(lufs) + 14.0) > 0.8:
        lessons.append((
            "post_render_learn:qa",
            None,
            None,
            f"[{video_id}] loudness {float(lufs):.1f} LUFS off -14.0 target: enforce two-pass loudnorm in editor.",
            "editor",
        ))
    if tp is not None and float(tp) > -1.0:
        lessons.append((
            "post_render_learn:qa",
            None,
            None,
            f"[{video_id}] true peak {float(tp):.2f} dBTP > -1.0 ceiling: lower limiter ceiling to -1.5 dBTP.",
            "editor",
        ))

    if fidelity and not fidelity.get("ok", True):
        for iss in (fidelity.get("issues") or [])[:5]:
            scope = str(iss.get("scope", ""))
            defect = str(iss.get("defect", ""))
            fix = str(iss.get("fix", ""))
            consumer = "scriptwriter" if ("number" in defect.lower() or "character" in defect.lower() or "keyword" in defect.lower()) else "animator"
            lessons.append((
                "post_render_learn:fidelity",
                None,
                scope or None,
                f"[{video_id}] {scope}: {defect} -> {fix}",
                consumer,
            ))

    if authenticity and not authenticity.get("ok", True):
        for hf in (authenticity.get("hard_fails") or [])[:5]:
            lessons.append((
                "post_render_learn:authenticity",
                None,
                str(hf.get("check", "")),
                f"[{video_id}] authenticity ({hf.get('check')}): {hf.get('detail')} -> {hf.get('fix')}",
                "scriptwriter",
            ))

    if not lessons and contrast is not None and craft is not None:
        lessons.append((
            "post_render_learn:benchmark",
            None,
            None,
            f"[{video_id}] PASS baseline (contrast_std={contrast:.1f}, craft_score_10={craft:.1f}): preserve this lighting, framing, and cut density.",
            "qc",
        ))

    return lessons, contrast, craft


def record_lessons(
    db_path: Path,
    video_id: str,
    rows: list[tuple[str, float | None, str | None, str, str]],
) -> int:
    ts_utc = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    inserted = 0
    with contextlib.closing(sqlite3.connect(db_path)) as conn:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS lessons (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                ts_utc TEXT NOT NULL,
                source TEXT NOT NULL,
                video_id TEXT,
                timestamp_s REAL,
                line_ref TEXT,
                lesson TEXT NOT NULL,
                consumer TEXT NOT NULL
            )
            """
        )
        existing = {
            (r[0], r[1])
            for r in conn.execute(
                "SELECT lesson, consumer FROM lessons WHERE video_id = ?",
                (video_id,),
            ).fetchall()
        }
        for source, timestamp_s, line_ref, lesson, consumer in rows:
            if (lesson, consumer) in existing:
                continue
            conn.execute(
                "INSERT INTO lessons (ts_utc, source, video_id, timestamp_s, line_ref, lesson, consumer) "
                "VALUES (?, ?, ?, ?, ?, ?, ?)",
                (ts_utc, source, video_id, timestamp_s, line_ref, lesson, consumer),
            )
            existing.add((lesson, consumer))
            inserted += 1
        conn.commit()
    return inserted


def _append_log(log_path: Path, video_id: str, contrast: float | None, craft: float | None, inserted: int, lessons: list[tuple[str, float | None, str | None, str, str]]) -> None:
    log_path.parent.mkdir(parents=True, exist_ok=True)
    ts_utc = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    lines = [
        f"## {ts_utc} — `{video_id}` (contrast={contrast}, craft={craft}, recorded={inserted})",
    ]
    for _, _, _, text, consumer in lessons[:6]:
        lines.append(f"- `{consumer}`: {text}")
    lines.append("")
    with log_path.open("a", encoding="utf-8") as f:
        f.write("\n".join(lines))


def _run_self_test() -> int:
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        db = root / "factory.sqlite"
        qa_mock = {
            "ok": False,
            "visual_craft": {"available": True, "contrast_std": 41.2, "craft_score_10": 5.8, "edge_energy": 10.1, "warnings": ["weak_center_hero"]},
            "anomalies": {"black_spans": [{"start": 1.2, "dur": 0.4}], "freeze_spans": []},
            "loudness": {"integrated_lufs": -16.5, "true_peak_dbtp": -0.5},
        }
        fid_mock = {
            "ok": False,
            "issues": [{"scope": "s02", "defect": "Spoken number '42' missing", "fix": "Add diegetic board"}],
        }
        rows, contrast, craft = extract_lessons("test-vid-1", qa_mock, fid_mock)
        assert contrast == 41.2 and craft == 5.8
        assert len(rows) >= 6
        n1 = record_lessons(db, "test-vid-1", rows)
        n2 = record_lessons(db, "test-vid-1", rows)  # idempotent dedup
        assert n1 == len(rows) and n2 == 0
    print("SELF-TEST: PASS")
    return 0


def main() -> int:
    p = argparse.ArgumentParser(description="Post-render QA/fidelity self-improvement recorder.")
    p.add_argument("--video-id", help="Factory video_id")
    p.add_argument("--video", type=Path, help="Rendered MP4 path")
    p.add_argument("--db", type=Path, help="Path to factory.sqlite")
    p.add_argument("--manifest", type=Path, default=None, help="Optional manifest.json")
    p.add_argument("--scene-dir", type=Path, default=None, help="Optional scene directory")
    p.add_argument("--platform", choices=["shorts", "youtube", "tiktok", "reels"], default=None)
    p.add_argument("--archetype", default="auto", help="75-channel archetype for calibrated QA/authenticity")
    p.add_argument("--script", type=Path, default=None, help="Optional narration script for authenticity_gate.py")
    p.add_argument("--log", type=Path, default=None, help="Optional markdown lessons log")
    p.add_argument("--self-test", action="store_true")
    args = p.parse_args()

    if args.self_test:
        return _run_self_test()

    if not args.video_id or not args.video or not args.db:
        p.error("--video-id, --video, and --db are required unless --self-test is passed.")
        return 2
    if not args.video.is_file():
        print(f"LEARN: FAIL (video not found: {args.video})")
        return 1

    allow_silent = args.video.parent.name == "render"
    with tempfile.TemporaryDirectory() as tmp:
        sheet = Path(tmp) / "qa_sheet.png"
        qa = _run_qa(args.video, args.platform, sheet, allow_silent=allow_silent, archetype=args.archetype)

    fidelity = None
    if args.manifest and args.scene_dir and args.manifest.is_file() and args.scene_dir.is_dir():
        fidelity = _run_fidelity(args.manifest, args.scene_dir)

    authenticity = None
    if args.script and args.script.is_file():
        authenticity = _run_authenticity(args.script, archetype=args.archetype)

    rows, contrast, craft = extract_lessons(args.video_id, qa, fidelity, authenticity=authenticity, archetype=args.archetype)
    inserted = record_lessons(args.db, args.video_id, rows)
    if args.log:
        _append_log(args.log, args.video_id, contrast, craft, inserted, rows)

    print(f"LEARN: OK (recorded={inserted}, contrast={contrast}, craft={craft})")
    return 0


if __name__ == "__main__":
    sys.exit(main())
