"""Reference style gate: verdict thresholds, words/s from directed.json, and a smoke measure on a synthetic clip."""
import importlib.util
import json
import subprocess
from pathlib import Path

QA = Path(__file__).resolve().parents[1] / "scripts" / "qa" / "style_gate.py"
OUT = Path(__file__).resolve().parent / "_out" / "style_gate"
spec = importlib.util.spec_from_file_location("style_gate", QA)
assert spec is not None and spec.loader is not None
gate = importlib.util.module_from_spec(spec)
spec.loader.exec_module(gate)

GOOD = {"dur": 62.0, "cuts_per_10s": 4.6, "view_changes_per_10s": 5.7, "motion_mad": 15.0, "caption_frames_pct": 98,
        "lufs": -14.1, "subj_area": 0.4, "bright": 160.0, "words_per_s": 3.1}


def test_reference_median_passes_every_metric() -> None:
    assert all(ok for *_, ok in gate.verdict(GOOD))


def test_our_old_whale_fails_on_cuts_brightness_and_subject() -> None:
    whale = {**GOOD, "dur": 38.2, "cuts_per_10s": 1.05, "view_changes_per_10s": 1.57, "motion_mad": 1.49,
             "caption_frames_pct": 71, "subj_area": 0.098, "bright": 46.4, "words_per_s": 2.69}
    failed = {k for k, _, _, _, ok in gate.verdict(whale) if not ok}
    assert failed == {k for k, *_ in gate.GATE} - {"lufs"}  # its loudness was already right


def test_missing_metric_is_not_a_failure() -> None:
    assert all(ok for *_, ok in gate.verdict({**GOOD, "words_per_s": None}))


def test_words_per_s_reads_directed_json(tmp_path: Path) -> None:
    (tmp_path / "directed.json").write_text(json.dumps({"shots": [{"text": "one two three"}, {"text": "four five"}]}))
    assert gate.directed_wps(tmp_path / "film.mp4", 2.0) == 2.5
    assert gate.directed_wps(tmp_path / "none" / "film.mp4", 2.0) is None


def test_measure_runs_on_a_synthetic_vertical_clip() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    clip = OUT / "clip.mp4"
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", "testsrc2=size=540x960:rate=30:duration=3",
                    "-f", "lavfi", "-i", "sine=frequency=330:duration=3", "-shortest", "-c:v", "libx264",
                    "-pix_fmt", "yuv420p", "-c:a", "aac", str(clip)], check=True, timeout=120)
    m = gate.measure(clip)
    assert m["w"] == 540 and m["h"] == 960 and abs(m["dur"] - 3.0) < 0.2
    assert m["lufs"] is not None and m["motion_mad"] > 0
