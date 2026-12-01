"""B6: script/shot lint + video QA gates. Run: python -X utf8 tests/test_qa.py"""

from __future__ import annotations

from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))

from PIL import Image  # noqa: E402

from stickstudio.lint import count_words, format_report, lint_script, lint_shots, split_sentences  # noqa: E402
from stickstudio.qa import (black_frames, contact_sheet, flicker, frame_hash, frozen_spans, loudness, probe,  # noqa: E402
                            run_gates, safe_zone)

GOOD_SCRIPT = (
    "A janitor bets his boss 400 dollars he can mop the whole mall in one hour. "
    "The boss laughs and hands him a bucket with exactly 3 holes in it. "
    "\"You could not clean a plate,\" says the manager, pointing at all 90 shops. "
    "The janitor ties two scrubbers to his boots and starts skating down the hall. "
    "The manager clicks his stopwatch and smirks at the dirty first floor. "
    "Then the escalator grabs his boot. "
    "You see, polished floors let a skater glide three times faster than walking. "
    "The stopwatch stops at 58 minutes and the manager drops his coffee. "
    "The janitor folds the 400 dollars into his bucket and skates away whistling."
)

TMP = Path(tempfile.mkdtemp(prefix="stickstudio_qa_"))


def _ff(*args: str) -> None:
    r = subprocess.run(["ffmpeg", "-v", "error", "-y", *args], capture_output=True, timeout=300, check=False)
    assert r.returncode == 0, r.stderr.decode("utf-8", errors="replace")[-600:]


def _replace(old: str, new: str) -> str:
    assert old in GOOD_SCRIPT, old
    return GOOD_SCRIPT.replace(old, new)


# ---------------------------------------------------------------- script lint

def test_good_script_passes() -> None:
    rep = lint_script(GOOD_SCRIPT, 30)
    assert 95 <= count_words(GOOD_SCRIPT) <= 122, count_words(GOOD_SCRIPT)
    assert rep.ok, format_report(rep)
    assert not rep.warnings, format_report(rep)
    assert len(split_sentences(GOOD_SCRIPT)) == 9
    assert lint_script(GOOD_SCRIPT, 30, channel="main").ok


def test_script_rules_fire() -> None:
    cases: dict[str, str] = {
        "hook_question": _replace("in one hour.", "in one hour?"),
        "hook_opener": _replace("A janitor bets", "Why a janitor bets"),
        "hook_length": _replace("A janitor bets his boss 400 dollars he can mop the whole mall in one hour.",
                                "Janitor bets 400."),
        "year": _replace("The boss laughs", "In 1987 the boss laughs"),
        "cta": GOOD_SCRIPT + " Subscribe for part two.",
        "channel_intro": _replace("The boss laughs", "Welcome to the channel, the boss laughs"),
        "moral": GOOD_SCRIPT + " The moral of the story is to never doubt a janitor.",
        "viewer_question": _replace("drops his coffee.", "drops his coffee, can you believe it?"),
        "reveal": _replace("You see, polished", "Polished"),
        "ai_slop": _replace("The boss laughs", "Buckle up, the boss laughs"),
        "banned_word": _replace("polished floors", "robust polished floors"),
        "last_sentence": _replace("skates away whistling.",
                                  "skates away whistling past the shops and the stunned shoppers while the stunned "
                                  "manager stands there with his coffee on his shoes."),
        "forbidden_term": _replace("drops his coffee", "drops his coffee and a spoiler"),
    }
    for rule, text in cases.items():
        rep = lint_script(text, 30, channel="main")
        assert rule in {f.rule_id for f in rep.errors}, (rule, format_report(rep))
    # the hook number is a bonus now (number ladder in the escalation), never an error
    assert "hook_number" not in lint_script(_replace("his boss 400 dollars", "his boss a fortune"), 30).rule_ids()
    # a quoted doubter question is fine; only questions to the viewer fail
    quoted = _replace("\"You could not clean a plate,\"", "\"Could you even clean a plate?\"")
    assert "viewer_question" not in lint_script(quoted, 30).rule_ids()
    assert "year" not in lint_script(_replace("400 dollars he", "4000 dollars he"), 30).rule_ids()


def test_script_counts_and_warnings() -> None:
    assert "word_count" in lint_script(GOOD_SCRIPT, 60).rule_ids()
    assert "word_count" in lint_script(GOOD_SCRIPT, 15).rule_ids()
    few = "A janitor bets his boss 400 dollars he can mop the whole mall in one hour. You see, it is easy."
    assert "numbers" in lint_script(few, 6).rule_ids()  # 400 only; "one" does not count
    no_nums = _replace("400 dollars he", "a fortune he").replace("exactly 3 holes", "some holes").replace(
        "all 90 shops", "the shops").replace("two scrubbers", "scrubbers").replace("three times", "much").replace(
        "at 58 minutes", "early").replace("the 400 dollars", "the cash")
    assert "numbers" in lint_script(no_nums, 30).rule_ids()
    no_punch = _replace("Then the escalator grabs his boot.", "Then the moving escalator suddenly grabs his left boot.")
    warns = {f.rule_id for f in lint_script(no_punch, 30).warnings}
    assert "punch_line" in warns, format_report(lint_script(no_punch, 30))
    long_s = _replace("The boss laughs and", "The boss laughs very loudly for a long time in front of everyone and")
    assert "sentence_length" in {f.rule_id for f in lint_script(long_s, 30).warnings}
    assert lint_script(_replace("You see, polished", "Polished"), 30, style="explainer").ok
    assert not lint_script("", 30).ok
    for bad in ((GOOD_SCRIPT, 0, "story"), (GOOD_SCRIPT, 30, "vlog")):
        try:
            lint_script(*bad)
        except ValueError:
            continue
        raise AssertionError(f"expected ValueError for {bad[1:]}")


def test_shot_lint() -> None:
    cams = ["mcu", "wide", "two_shot", "insert", "reaction", "env_move", "low", "ots"]
    good = [{"duration": 3.5, "camera": c, "light": "day", "move": "push_in", "text": "x"} for c in cams]
    good[6]["light"], good[6]["text"] = "night", "You see, it works."
    rep = lint_shots(good)
    assert rep.ok and not rep.warnings, format_report(rep)
    bad = [dict(s) for s in good]
    bad[1]["camera"] = "mcu"  # twice in a row
    bad[2]["duration"] = 7.0
    bad[3]["duration"] = 4.5
    bad[4]["move"] = "static"
    bad[5]["light"] = "neon"
    rep = lint_shots(bad)
    errs, warns = {f.rule_id for f in rep.errors}, {f.rule_id for f in rep.warnings}
    assert {"camera_repeat", "shot_duration", "light"} <= errs, format_report(rep)
    assert {"shot_duration", "hold_creep"} <= warns, format_report(rep)
    few = [{"duration": 3, "camera": c, "move": "push_in"} for c in ["mcu", "wide", "insert"] * 3]
    assert "camera_variety" in lint_shots(few).rule_ids()
    close3 = [{"duration": 3, "camera": c, "move": "push_in"} for c in ["mcu", "insert", "reaction"]]
    assert "shot_size_repeat" in lint_shots(close3).rule_ids()
    reveal_day = [{"duration": 3, "camera": "mcu", "move": "push_in", "light": "day", "text": "You see, it works."}]
    assert "light" in {f.rule_id for f in lint_shots(reveal_day).warnings}
    try:
        lint_shots([{"camera": "mcu"}])
    except ValueError as e:
        assert "duration" in str(e)
    else:
        raise AssertionError("missing duration must raise")


# ---------------------------------------------------------------- video QA

def _sine(seconds: float, gain_db: float) -> list[str]:
    return ["-f", "lavfi", "-i", (f"sine=frequency=440:sample_rate=48000:duration={seconds},volume={gain_db}dB,"
                                  "aformat=channel_layouts=stereo")]


def _make_good() -> Path:
    raw = TMP / "good_raw.mp4"
    out = TMP / "good.mp4"
    _ff("-f", "lavfi", "-i", "testsrc2=s=1080x1920:r=30:d=4", *_sine(4, 0), "-c:v", "libx264", "-preset",
        "ultrafast", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "192k", "-shortest", str(raw))
    gain = -14.0 - loudness(raw).integrated_lufs
    _ff("-f", "lavfi", "-i", "testsrc2=s=1080x1920:r=30:d=4", *_sine(4, gain), "-c:v", "libx264", "-preset",
        "ultrafast", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "192k", "-shortest", str(out))
    return out


def _make_bad() -> Path:
    """360x640 @ 25 fps, no audio: 1.5 s motion, 0.5 s black, 1 s motion then 1 s frozen, 1 s motion."""
    out = TMP / "bad.mp4"
    s = "s=360x640:r=25"
    graph = (f"testsrc2={s}:d=1.5[a];color=black:{s}:d=0.5[b];"
             f"testsrc2={s}:d=1,tpad=stop_mode=clone:stop_duration=1[c];testsrc2={s}:d=1[d];"
             "[a][b][c][d]concat=n=4:v=1:a=0,format=yuv420p[v]")
    _ff("-filter_complex", graph, "-map", "[v]", "-c:v", "libx264", "-preset", "ultrafast", str(out))
    return out


def _make_flicker() -> Path:
    out = TMP / "flicker.mp4"
    _ff("-f", "lavfi", "-i", "testsrc2=s=192x342:r=30:d=4",
        "-vf", "geq=lum='if(eq(mod(N\\,4)\\,0)\\,lum(X\\,Y)*0.4\\,lum(X\\,Y))':cb='cb(X\\,Y)':cr='cr(X\\,Y)',"
               "format=yuv420p",
        "-c:v", "libx264", "-preset", "ultrafast", str(out))
    return out


def test_video_gates() -> None:
    good, bad, flick = _make_good(), _make_bad(), _make_flicker()

    info = probe(good)
    assert (info.width, info.height, round(info.fps), info.has_audio) == (1080, 1920, 30, True), info
    ld = loudness(good)
    assert abs(ld.integrated_lufs + 14) <= 0.5 and ld.true_peak_dbtp <= -1.0, ld
    rep = run_gates(good, {"duration": 4.0})
    assert rep.passed, rep.format()
    assert not run_gates(good, {"duration": 5.0}).gate("duration").passed

    bi = probe(bad)
    assert (bi.width, bi.height, bi.has_audio) == (360, 640, False), bi
    blacks = black_frames(bad)
    assert any(abs(s.start - 1.5) < 0.1 and abs(s.end - 2.0) < 0.1 for s in blacks), blacks
    frozen = frozen_spans(bad)
    assert any(abs(s.start - 3.0) < 0.15 and s.duration >= 0.8 for s in frozen), frozen
    rep = run_gates(bad, {"flicker": False})
    failed = {g.name for g in rep.gates if not g.passed}
    assert {"resolution", "fps", "audio", "loudness", "black_frames", "frozen"} <= failed, rep.format()
    assert run_gates(bad, {"flicker": False, "allow_black": [(1.5, 2.0)]}).gate("black_frames").passed

    fl = flicker(flick)
    assert fl.stride, fl.output
    assert not flicker(good).stride
    assert not run_gates(flick, {"width": 192, "height": 342}).gate("flicker").passed

    # determinism helper: same frame -> same hash, different frames differ
    assert frame_hash(good, 1.0) == frame_hash(good, 1.0)
    assert frame_hash(good, 1.0) != frame_hash(good, 2.0)

    sheet = contact_sheet(good, TMP / "sheet.png", n=12)
    with Image.open(sheet) as im:
        assert im.size == (4 * 270, 3 * 480), im.size

    try:
        run_gates(good, {"widht": 1080})
    except ValueError:
        pass
    else:
        raise AssertionError("unknown expect key must raise")


def test_safe_zone() -> None:
    frame = TMP / "frame.png"
    Image.new("RGB", (1080, 1920), (90, 140, 200)).save(frame)
    assert safe_zone(frame, (100, 1100, 900, 1300)) == []
    problems = safe_zone(frame, (40, 1700, 1050, 1800))
    assert len(problems) == 3, problems  # left, right buttons, bottom title block
    assert safe_zone(frame, (100, 50, 900, 200))  # under the top bar


if __name__ == "__main__":
    n = 0
    try:
        for k, fn in list(globals().items()):
            if k.startswith("test_") and callable(fn):
                fn()
                n += 1
                print("ok", k)
    finally:
        shutil.rmtree(TMP, ignore_errors=True)
    print(f"{n} tests passed")
