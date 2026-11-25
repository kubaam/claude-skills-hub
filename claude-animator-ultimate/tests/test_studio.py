"""studio.py CLI: doctor, templates, validation, director output, vocabularies. Run: python -X utf8 tests/test_studio.py"""

from __future__ import annotations

import json
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

import studio

CLI = [sys.executable, "-X", "utf8", str(ROOT / "scripts" / "studio.py")]
EXAMPLES = ("story-30s", "explainer-45s", "whatif-30s")
TMP = Path(tempfile.mkdtemp(prefix="studio_test_"))
CLI_TIMEOUT_S = 300


def _run(*args: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run([*CLI, *args], capture_output=True, text=True, encoding="utf-8", timeout=CLI_TIMEOUT_S,
                          check=False)


def test_doctor_prints_table() -> None:
    r = _run("doctor")
    assert r.returncode in (0, 1), r.stderr
    assert r.stdout.startswith("CHECK"), r.stdout
    for name in ("python", "Pillow", "ffmpeg", "blender", "write", "schema"):
        assert f"\n{name}" in r.stdout, (name, r.stdout)
    assert r.stdout.rstrip().splitlines()[-1].startswith("=> "), r.stdout
    assert (r.returncode == 1) == (" FAIL " in r.stdout or "=> FAIL" in r.stdout), r.stdout


def test_new_then_validate_each_template() -> None:
    for template in studio.TEMPLATES:
        out = TMP / "new" / f"{template}.json"
        r = _run("new", str(out), "--template", template)
        assert r.returncode == 0, r.stderr
        data = json.loads(out.read_text("utf-8"))
        assert (data.get("shots") or data.get("chapters")) and data["$schema"].endswith("film.schema.json"), data["$schema"]
        v = _run("validate", str(out))
        assert v.returncode == 0 and v.stdout.rstrip().endswith("=> PASS"), v.stdout
        again = _run("new", str(out), "--template", template)
        assert again.returncode == 1 and "exists" in again.stderr, again.stderr


def test_examples_validate() -> None:
    for name in EXAMPLES:
        res = studio.validate_spec(ROOT / "examples" / f"{name}.json")
        text = "\n".join(res.lines)
        assert res.ok, text
        assert "HOOK   PASS" in text and "SCRIPT PASS" in text, text


def test_examples_are_canonically_formatted_and_inlined_in_guide() -> None:
    guide = (ROOT / "references" / "authoring-guide.md").read_text("utf-8")
    for name in EXAMPLES:
        raw = (ROOT / "examples" / f"{name}.json").read_text("utf-8")
        assert studio.dump_spec(json.loads(raw)) == raw, f"{name}.json is not in dump_spec format"
        assert f"```json\n{raw.rstrip()}\n```" in guide, f"authoring-guide.md copy of {name}.json is stale"


def test_validate_reports_path_and_fails() -> None:
    data = json.loads((ROOT / "examples" / "story-30s.json").read_text("utf-8"))
    data["shots"][1]["actors"][0]["pose"] = "pointing"
    data["shots"][2]["sfx"] = [{"name": "whoosh", "at": "word:nowhere"}]
    bad = TMP / "bad.json"
    bad.write_text(json.dumps(data), "utf-8")
    r = _run("validate", str(bad))
    assert r.returncode == 1, r.stdout
    assert "shots[1].actors[0].pose: unknown pose 'pointing'" in r.stdout, r.stdout
    assert "shots[2].sfx[0].at" in r.stdout, r.stdout
    missing = _run("validate", str(TMP / "missing.json"))
    assert missing.returncode == 1 and "spec file not found" in missing.stdout, missing.stdout


def test_validate_fails_weak_script() -> None:
    data = json.loads((ROOT / "examples" / "story-30s.json").read_text("utf-8"))
    data["shots"][0]["text"] = "How does a car work?"
    weak = TMP / "weak.json"
    weak.write_text(json.dumps(data), "utf-8")
    res = studio.validate_spec(weak)
    text = "\n".join(res.lines)
    assert not res.ok, text
    assert "hook_question" in text and "HOOK   FAIL" in text, text


def test_direct_output_validates() -> None:
    for name in EXAMPLES:
        out = TMP / "direct" / f"{name}.directed.json"
        out.parent.mkdir(parents=True, exist_ok=True)
        r = _run("direct", str(ROOT / "examples" / f"{name}.json"), "-o", str(out))
        assert r.returncode == 0, r.stderr
        assert "camera.move" in r.stdout, r.stdout
        directed = json.loads(out.read_text("utf-8"))
        assert all("move" in s["camera"] for s in directed["shots"]), name
        res = studio.validate_spec(out)
        assert res.ok, "\n".join(res.lines)
        again = _run("direct", str(out), "-o", str(TMP / "direct" / f"{name}.twice.json"))
        edits = [ln for ln in again.stdout.splitlines()[1:] if not ln.strip().startswith(("hint:", "warn:"))]
        assert again.returncode == 0 and not edits, again.stdout  # the director pass is idempotent


def test_vocab_commands_print_lists() -> None:
    expected = {"poses": "stand", "expressions": "neutral", "accessories": "cap", "sfx": "whoosh",
                "moods": "curious:", "sets": "road: width=7.0, z=0.0, start!, end!"}
    for cmd, needle in expected.items():
        r = _run(cmd)
        assert r.returncode == 0, (cmd, r.stderr)
        lines = [ln for ln in r.stdout.splitlines() if ln.strip() and not ln.startswith("#")]
        assert len(lines) >= 5, (cmd, r.stdout)
        assert any(ln.startswith(needle) for ln in lines), (cmd, needle, r.stdout)
    sets = studio.set_builders()
    assert len(sets) == 20 + 72, len(sets)  # build.py + kit_props.py
    assert sets["gauge"][:2] == ["at!", "z=0.0"] and "value=0.15" in sets["gauge"]  # kit root fields + its own
    assert "text" in sets["crate"] and "text!" not in sets["crate"]  # guarded item["text"] stays optional
    # every set type a spec may use is buildable, and every builder is allowed by the schema
    schema = json.loads((ROOT / "schema" / "film.schema.json").read_text("utf-8"))
    assert set(schema["$defs"]["setItem"]["properties"]["type"]["enum"]) == set(sets)


def test_schema_and_delegation() -> None:
    r = _run("schema")
    assert r.returncode == 0 and r.stdout.strip().endswith("film.schema.json"), r.stdout
    j = _run("schema", "--json")
    assert json.loads(j.stdout)["title"] == "stickstudio film spec"
    s = _run("search", "stickman", "--limit", "1")
    assert s.returncode == 0 and "stickman" in s.stdout.lower(), s.stdout + s.stderr


def test_dump_spec_round_trip() -> None:
    data = {"a": [1, 2], "b": {"c": ["x", "y, z"], "d": [{"e": 1}]}, "long": ["w" * 40, "w" * 40, "w" * 40]}
    text = studio.dump_spec(data)
    assert json.loads(text) == data and text.endswith("\n")
    assert '"a": [1, 2]' in text and max(len(ln) for ln in text.splitlines()) <= studio.SPEC_LINE_WIDTH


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
