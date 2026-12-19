#!/usr/bin/env python3
"""stickstudio CLI: one entry point for narrated cartoon Shorts made entirely from code.

    python -X utf8 scripts/studio.py <command> [args]

Commands
  doctor                       check Python deps, ffmpeg/ffprobe, Blender, GPU, fonts, write access
  schema [--json]              print the film schema path (or its JSON)
  new OUT.json [--template T]  write a complete, gate-passing starter spec (story | explainer | whatif)
  validate SPEC [--voice]      schema + references + script/shot lint + hook/script retention scores
  direct SPEC [-o OUT]         write the retention director pass of SPEC and list its changes
  storyboard SPEC OUT.png      middle frame of every shot in one labelled sheet (Blender, preview size)
  make SPEC [--out DIR] [--final] [--force] [--shots 0,2]
                               full render: voice, Blender, captions, mix, H.264, QA + pacing gates
  qa MP4 [--spec SPEC]         technical QA gates + pacing gate + contact sheet on a rendered video
  package SPEC OUT_DIR [--video MP4]
                               Shorts upload package: 5 titles, description, hashtags, tags, cover + thumbnail
  auto "TOPIC" | --brief B.json [--llm-cmd CMD] [--format short|long] [--no-render]
                               one prompt -> film: research (proven facts), brief, compose, gates, render
  brief-form                   print the fill-in brief form any AI (even a small one) can complete
  poses | expressions | accessories | sets | sfx | moods
                               list the vocabularies a spec may use
  search | read | ship         delegate to scripts/animator-ultimate.py (knowledge base and noter2 ship)

Exit codes: 0 pass, 1 error or failed gate, 2 rendered but QA/pacing failed.
"""

from __future__ import annotations

import argparse
import ast
import importlib
import importlib.metadata
import json
import os
import shutil
import subprocess
import sys
import tempfile
from collections.abc import Callable, Sequence
from dataclasses import dataclass
from pathlib import Path

# Auto-relaunch into the ready venv when invoked from system python lacking scipy/edge_tts/PIL
if __name__ == "__main__" and not os.environ.get("STICKSTUDIO_NO_VENV"):
    try:
        import PIL, numpy, scipy, edge_tts  # noqa: F401
    except ImportError:
        _home = Path.home()
        for _vp in (
            _home / "Desktop" / "chackere" / "!_AI" / "nOTERINO" / ".venv" / "Scripts" / "python.exe",
            _home / "Desktop" / "chackere" / "!_AI" / "nenoter" / ".venv" / "Scripts" / "python.exe",
        ):
            if _vp.is_file() and Path(sys.executable).resolve() != _vp.resolve():
                _env = dict(os.environ, STICKSTUDIO_NO_VENV="1")
                raise SystemExit(subprocess.call([str(_vp), "-X", "utf8", str(Path(__file__).resolve()), *sys.argv[1:]], env=_env))

SCRIPTS = Path(__file__).resolve().parent
ROOT = SCRIPTS.parent
EXAMPLES = ROOT / "examples"
OUT_ROOT = EXAMPLES / "_out"
BUILD_PY = SCRIPTS / "blender" / "build.py"
LEGACY_CLI = SCRIPTS / "animator-ultimate.py"
TEMPLATES: dict[str, str] = {"story": "story-30s.json", "explainer": "explainer-45s.json", "whatif": "whatif-30s.json",
                             "long": "long-8min.json"}
DELEGATED: tuple[str, ...] = ("search", "read", "ship")
TOOL_TIMEOUT_S = 30.0
BLENDER_VERSION_TIMEOUT_S = 180.0
DELEGATE_TIMEOUT_S = 3600.0
MIN_PYTHON = (3, 10)
SPEC_LINE_WIDTH = 116

sys.path.insert(0, str(SCRIPTS))


class CliError(RuntimeError):
    """A command failed; the message says what and why."""


# ---------------------------------------------------------------- helpers
def _rel(p: Path) -> str:
    try:
        return str(p.resolve().relative_to(Path.cwd().resolve()))
    except ValueError:
        return str(p)


def _run_tool(cmd: Sequence[str], timeout: float) -> tuple[int, str]:
    """(exit code, stdout+stderr) of a short external probe; raises CliError on timeout or a missing binary."""
    try:
        r = subprocess.run(list(cmd), capture_output=True, timeout=timeout, check=False)
    except subprocess.TimeoutExpired as exc:
        raise CliError(f"{cmd[0]} did not answer within {timeout:.0f} s") from exc
    except OSError as exc:
        raise CliError(f"cannot run {cmd[0]}: {exc}") from exc
    return r.returncode, (r.stdout + r.stderr).decode("utf-8", errors="replace")


def _first_line(text: str) -> str:
    return next((ln.strip() for ln in text.splitlines() if ln.strip()), "")


def _spec_error_text(exc: Exception) -> str:
    from stickstudio.spec import SpecError

    if isinstance(exc, SpecError):
        return "\n".join(f"  {p or '<root>'}: {m}" for p, m in exc.errors)
    return f"  {exc}"


def dump_spec(data: object, indent: int = 0) -> str:
    """Spec JSON, 2-space indent; any value that fits on one line of SPEC_LINE_WIDTH stays on one line."""
    pad = " " * indent
    flat = json.dumps(data, ensure_ascii=False)
    if not isinstance(data, (dict, list)) or len(pad) + len(flat) <= SPEC_LINE_WIDTH - 8:
        return flat if indent else flat + "\n"
    inner = " " * (indent + 2)
    if isinstance(data, dict):
        rows = [f"{inner}{json.dumps(k, ensure_ascii=False)}: {dump_spec(v, indent + 2)}" for k, v in data.items()]
        open_, close = "{", "}"
    else:
        rows = [inner + dump_spec(v, indent + 2) for v in data]
        open_, close = "[", "]"
    body = open_ + "\n" + ",\n".join(rows) + "\n" + pad + close
    return body if indent else body + "\n"


def _parse_shots(text: str) -> list[int]:
    try:
        return [int(x) for x in text.split(",") if x.strip()]
    except ValueError as exc:
        raise argparse.ArgumentTypeError(f"--shots wants comma-separated integers like 0,2; got {text!r}") from exc


# ---------------------------------------------------------------- doctor
@dataclass(frozen=True)
class Check:
    name: str
    status: str  # PASS | WARN | FAIL
    detail: str


def _module_check(module: str, dist: str, required: bool, why: str) -> Check:
    try:
        importlib.import_module(module)
    except ImportError as exc:
        return Check(dist, "FAIL" if required else "WARN", f"not importable ({exc.msg}); pip install {dist} - {why}")
    try:
        ver = importlib.metadata.version(dist)
    except importlib.metadata.PackageNotFoundError:
        ver = "version unknown"
    return Check(dist, "PASS", ver)


def _binary_check(name: str) -> Check:
    exe = shutil.which(name)
    if exe is None:
        return Check(name, "FAIL", "not on PATH (winget install Gyan.FFmpeg)")
    try:
        code, out = _run_tool([exe, "-hide_banner", "-version"] if name == "ffprobe" else [exe, "-version"],
                              TOOL_TIMEOUT_S)
    except CliError as exc:
        return Check(name, "FAIL", str(exc))
    line = _first_line(out).split(" Copyright")[0]
    return Check(name, "PASS" if code == 0 else "FAIL", f"{line} ({exe})" if code == 0 else f"exit {code}: {line}")


def _blender_check() -> Check:
    if not BUILD_PY.is_file():
        return Check("blender", "FAIL", f"scene builder missing: {BUILD_PY}")
    try:
        from stickstudio.blender import BlenderError, find_blender
    except ImportError as exc:
        return Check("blender", "FAIL", f"cannot import stickstudio.blender ({exc}); fix the Python deps first")
    try:
        exe = find_blender()
    except BlenderError as exc:
        return Check("blender", "FAIL", str(exc))
    try:
        code, out = _run_tool([str(exe), "--background", "--factory-startup", "--version"], BLENDER_VERSION_TIMEOUT_S)
    except CliError as exc:
        return Check("blender", "FAIL", f"{exe}: {exc}")
    line = next((ln.strip() for ln in out.splitlines() if ln.strip().startswith("Blender")), _first_line(out))
    return Check("blender", "PASS" if code == 0 else "FAIL", f"{line} ({exe})" if code == 0 else f"exit {code}: {line}")


def _gpu_check() -> Check:
    exe = shutil.which("nvidia-smi")
    if exe is None:
        return Check("gpu", "WARN", "nvidia-smi not found; no NVIDIA GPU detected (renders still work, slower)")
    try:
        code, out = _run_tool([exe, "--query-gpu=name,memory.total", "--format=csv,noheader"], TOOL_TIMEOUT_S)
    except CliError as exc:
        return Check("gpu", "WARN", str(exc))
    names = [ln.strip() for ln in out.splitlines() if ln.strip()]
    return Check("gpu", "PASS" if code == 0 and names else "WARN", "; ".join(names) if code == 0 else f"exit {code}")


def _font_checks() -> list[Check]:
    try:
        from stickstudio.captions import CaptionStyle
        from stickstudio.draw import FONT_DIRS, FONT_FAMILIES
    except ImportError as exc:
        return [Check("fonts", "FAIL", f"cannot import stickstudio.draw/captions ({exc})")]

    def find(names: Sequence[str]) -> Path | None:
        for n in names:
            for d in FONT_DIRS:
                if (d / n).is_file():
                    return d / n
        return None

    out: list[Check] = []
    cap = find(CaptionStyle().font_files)
    out.append(Check("font:captions", "PASS" if cap else "FAIL",
                     str(cap) if cap else f"none of {CaptionStyle().font_files} in {[str(d) for d in FONT_DIRS]}"))
    for family in ("bold", "impact", "hand"):
        f = find(FONT_FAMILIES[family])
        out.append(Check(f"font:{family}", "PASS" if f else "WARN",
                         str(f) if f else f"none of {FONT_FAMILIES[family]}; Pillow's default font is used"))
    return out


def _write_check(where: Path) -> Check:
    try:
        where.mkdir(parents=True, exist_ok=True)
        with tempfile.NamedTemporaryFile("w", dir=where, prefix=".doctor_", suffix=".tmp", delete=True,
                                         encoding="utf-8") as fh:
            fh.write("ok")
    except OSError as exc:
        return Check("write", "FAIL", f"cannot write to {where}: {exc}")
    return Check("write", "PASS", str(where))


def _schema_check() -> Check:
    from stickstudio.spec import SCHEMA_PATH

    try:
        json.loads(SCHEMA_PATH.read_text("utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        return Check("schema", "FAIL", f"{SCHEMA_PATH}: {exc}")
    return Check("schema", "PASS", str(SCHEMA_PATH))


def cmd_doctor(_: argparse.Namespace) -> int:
    py_ok = sys.version_info[:2] >= MIN_PYTHON
    checks = [Check("python", "PASS" if py_ok else "FAIL",
                    f"{sys.version.split()[0]} ({sys.executable})" + ("" if py_ok else f"; need >= 3.{MIN_PYTHON[1]}"))]
    checks += [
        _module_check("PIL", "Pillow", True, "drawing, cards, captions"),
        _module_check("numpy", "numpy", True, "audio, pacing gate"),
        _module_check("jsonschema", "jsonschema", False, "optional; a built-in validator applies the same rules"),
        _module_check("edge_tts", "edge-tts", False, "needed for narration (voice.enabled = true)"),
        _binary_check("ffmpeg"),
        _binary_check("ffprobe"),
        _blender_check(),
        _gpu_check(),
        *_font_checks(),
        _write_check(OUT_ROOT),
        _schema_check(),
    ]
    w = max(len(c.name) for c in checks)
    print(f"{'CHECK':<{w}}  STATUS  DETAIL")
    for c in checks:
        print(f"{c.name:<{w}}  {c.status:<6}  {c.detail}")
    fails = sum(c.status == "FAIL" for c in checks)
    warns = sum(c.status == "WARN" for c in checks)
    print(f"=> {'FAIL' if fails else 'PASS'} ({fails} fail, {warns} warn)")
    return 1 if fails else 0


# ---------------------------------------------------------------- schema / new
def cmd_schema(a: argparse.Namespace) -> int:
    from stickstudio.spec import SCHEMA_PATH

    print(SCHEMA_PATH.read_text("utf-8") if a.json else SCHEMA_PATH)
    return 0


def cmd_new(a: argparse.Namespace) -> int:
    src = EXAMPLES / TEMPLATES[a.template]
    out = Path(a.out)
    if out.suffix.lower() != ".json":
        raise CliError(f"output must be a .json file, got {out}")
    if out.exists() and not a.overwrite:
        raise CliError(f"{out} exists; pass --overwrite to replace it")
    try:
        data = json.loads(src.read_text("utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise CliError(f"template {src} is unreadable: {exc}") from exc
    from stickstudio.spec import SCHEMA_PATH

    out.parent.mkdir(parents=True, exist_ok=True)
    try:
        data["$schema"] = Path(os.path.relpath(SCHEMA_PATH, out.resolve().parent)).as_posix()
    except ValueError:  # different drive on Windows
        data["$schema"] = SCHEMA_PATH.as_uri()
    out.write_text(dump_spec(data), "utf-8")
    n_shots = len(data["shots"]) if "shots" in data else sum(len(c["shots"]) for c in data.get("chapters", []))
    print(f"wrote {out} (template {a.template}: {data['title']!r}, {n_shots} shots)")
    print(f"next: python -X utf8 {_rel(Path(__file__))} validate {out}")
    return 0


# ---------------------------------------------------------------- validate / direct
@dataclass
class Validation:
    ok: bool
    lines: list[str]


def validate_spec(spec_path: Path, voice: bool = False) -> Validation:
    """Every pre-render gate make() applies, on the directed spec, with estimated (or real TTS) timing."""
    from stickstudio import retention
    from stickstudio.lint import LintReport
    from stickstudio.plan import WORDS_PER_S, shot_timings
    from stickstudio.render import directed, lint_film, prepare
    from stickstudio.spec import SpecError

    lines: list[str] = []
    try:
        film, _, changes = directed(spec_path)
    except SpecError as exc:
        return Validation(False, [f"SPEC   FAIL {spec_path}", _spec_error_text(exc)])
    if voice:
        work = Path(tempfile.mkdtemp(prefix="studio_voice_"))
        try:
            timings, _, _ = prepare(film, work)
        finally:
            shutil.rmtree(work, ignore_errors=True)
        how = f"timed by TTS voice {film.voice.voice} {film.voice.rate}"
    else:
        timings = shot_timings(film, None)
        from stickstudio.plan import EST_WORDS_PER_S

        how = (f"estimated at {EST_WORDS_PER_S.get(film.format.kind, WORDS_PER_S):g} words/s; real TTS timing is "
               "checked again by make (or use --voice)")
    total = sum(t.duration for t in timings)
    words = len(film.narration.split())
    lines.append(f"SPEC   PASS {spec_path} ({film.format.kind}, {len(film.shots)} shots, {len(film.chapters)} chapters, "
                 f"{words} words, {total:.1f} s {how})")
    script_rep, shot_rep = lint_film(film, timings)

    def lint_lines(name: str, rep: LintReport) -> list[str]:
        head = f"LINT   {'PASS' if rep.ok else 'FAIL'} {name}: {len(rep.errors)} error(s), {len(rep.warnings)} warning(s)"
        body = [f"  {f.level.upper():5} {f.rule_id}" + (f" #{f.sentence_index}" if f.sentence_index is not None else "")
                + f": {f.message}" for f in rep.findings]
        return [head, *body]

    lines += lint_lines("script", script_rep) + lint_lines("shots (after director pass)", shot_rep)
    from stickstudio.render import predicted_duration

    score = retention.score_script(film.narration, predicted_duration(film, timings) if film.format.kind == "long"
                                   else total, film.format.kind)
    hook_parts = " ".join(f"{k}={v}" for k, v in score.hook.parts.items())
    parts = " ".join(f"{k}={v}" for k, v in score.parts.items())
    lines.append(f"HOOK   {'PASS' if score.hook.passed else 'FAIL'} {score.hook.total}/100 (gate {retention.HOOK_GATE}) "
                 f"{hook_parts}")
    lines.append(f"SCRIPT {'PASS' if score.total >= retention.SCRIPT_GATE else 'FAIL'} {score.total}/100 "
                 f"(gate {retention.SCRIPT_GATE}) {parts}; {score.words_per_s:.2f} words/s; verdict: {score.verdict}")
    if score.fixes:
        lines.append("FIXES  (ranked by points lost)")
        lines += [f"  {i}. {f}" for i, f in enumerate(score.fixes, 1)]
    edits = [c for c in changes if not c.startswith(("warn:", "hint:"))]
    advice = [c for c in changes if c.startswith(("warn:", "hint:"))]
    lines.append(f"DIRECT {len(edits)} automatic change(s) at render time (see: studio.py direct {spec_path})")
    lines += [f"  {c}" for c in advice]
    ok = script_rep.ok and shot_rep.ok and (score.passed or film.language != "en")
    if film.language != "en":
        lines.append(f"NOTE   language {film.language}: HOOK/SCRIPT above are English-only scores and do not gate; "
                     "the English master passed them")
    lines.append(f"=> {'PASS' if ok else 'FAIL'}")
    return Validation(ok, lines)


def cmd_validate(a: argparse.Namespace) -> int:
    res = validate_spec(Path(a.spec), voice=a.voice)
    print("\n".join(res.lines))
    return 0 if res.ok else 1


def cmd_direct(a: argparse.Namespace) -> int:
    from stickstudio import retention
    from stickstudio.spec import SpecError, parse, read

    src = Path(a.spec)
    try:
        raw = read(src)
        parse(raw)
        out_spec, changes = retention.direct_with_changes(raw)
        parse(out_spec)
    except SpecError as exc:
        raise CliError(f"{src} is not a valid spec:\n{_spec_error_text(exc)}") from exc
    out = Path(a.output) if a.output else src.with_name(f"{src.stem}.directed.json")
    out.write_text(dump_spec(out_spec), "utf-8")
    print(f"wrote {out} ({len(changes)} change(s))")
    for c in changes:
        print(f"  {c}")
    return 0


# ---------------------------------------------------------------- storyboard / make / qa
def _render_errors() -> tuple[type[BaseException], ...]:
    from stickstudio.blender import BlenderError
    from stickstudio.qa import QAError
    from stickstudio.render import EncodeError
    from stickstudio.voice import VoiceUnavailableError

    return BlenderError, EncodeError, QAError, VoiceUnavailableError, subprocess.TimeoutExpired


def cmd_storyboard(a: argparse.Namespace) -> int:
    from stickstudio.render import storyboard
    from stickstudio.spec import SpecError

    shots: list[int] | None = a.shots
    if a.chapters is not None:
        from stickstudio.spec import SpecError as _SE, load

        try:
            film = load(Path(a.spec))
        except _SE as exc:
            raise CliError(f"{a.spec} is not a valid spec: {_spec_error_text(exc)}") from exc
        starts = [i for i, _ in film.chapters]
        if not starts:
            raise CliError(f"{a.spec} has no chapters")
        bad = [c for c in a.chapters if not 0 <= c < len(starts)]
        if bad:
            raise CliError(f"chapter indices {bad} outside 0..{len(starts) - 1}")
        ends = [*starts[1:], len(film.shots)]
        shots = [i for c in a.chapters for i in range(starts[c], ends[c])]
    try:
        out = storyboard(Path(a.spec), Path(a.out), shots=shots, estimate=a.chapters is not None)
    except SpecError as exc:
        raise CliError(f"{a.spec} is not a valid spec:\n{_spec_error_text(exc)}") from exc
    except _render_errors() as exc:
        raise CliError(f"storyboard failed: {exc}") from exc
    print(f"storyboard: {out}")
    wc = out.with_suffix("") / "world_check.json"
    if wc.is_file():
        for g in json.loads(wc.read_text("utf-8")):
            print(f"{'PASS' if g['passed'] else 'FAIL'} {g['name']}: {g['detail']}")
    print("review: hook frame readable? one idea per shot? characters framed, not cut by props? no repeated angle?")
    return 0


def _gate_lines(title: str, block: object) -> list[str]:
    if not isinstance(block, dict):
        return [f"{title}: not run"]
    gates = block.get("gates", [])
    out = [f"{title}: {'PASS' if block.get('passed') else 'FAIL'}"]
    for g in gates if isinstance(gates, list) else []:
        if isinstance(g, dict):
            out.append(f"  {'PASS' if g.get('passed') else 'FAIL'} {g.get('name')}: {g.get('detail')}")
    return out


def cmd_make(a: argparse.Namespace) -> int:
    from stickstudio.render import FilmLintError, make
    from stickstudio.spec import SpecError, read

    src = Path(a.spec)
    out_dir = Path(a.out) if a.out else OUT_ROOT / src.stem
    spec_path = src
    if a.final:
        try:
            raw = read(src)
        except SpecError as exc:
            raise CliError(_spec_error_text(exc)) from exc
        raw["quality"] = "final"
        out_dir.mkdir(parents=True, exist_ok=True)
        spec_path = out_dir / f"{src.stem}.final.json"
        spec_path.write_text(dump_spec(raw), "utf-8")
    try:
        res = make(spec_path, out_dir, shots=a.shots, force=a.force)
    except SpecError as exc:
        raise CliError(f"{src} is not a valid spec:\n{_spec_error_text(exc)}") from exc
    except FilmLintError as exc:
        raise CliError(f"gates failed before rendering (report: {out_dir / 'report.json'}):\n{exc}\n"
                       "fix the script (studio.py validate) or pass --force") from exc
    except _render_errors() as exc:
        raise CliError(f"render failed: {exc}") from exc
    report = json.loads(res.report.read_text("utf-8"))
    print(f"report: {res.report}")
    ret = report.get("retention", {}).get("script", {})
    print(f"script: {ret.get('verdict')} (script {ret.get('total')}, hook {ret.get('hook')}, "
          f"{ret.get('words_per_s')} words/s); lint {'PASS' if report.get('lint', {}).get('ok') else 'FAIL'}")
    print("\n".join(_gate_lines("QA", report.get("qa"))))
    print("\n".join(_gate_lines("PACING", report.get("pacing"))))
    if "qa_error" in report:
        print(f"QA error: {report['qa_error']}")
    if res.contact:
        print(f"contact sheet: {res.contact}")
    print(f"video: {res.video}")
    print(f"=> {'PASS' if res.qa_passed else 'FAIL'}")
    return 0 if res.qa_passed else 2


def _validate_gate(path: Path) -> tuple[bool, list[str]]:
    res = validate_spec(path)
    return res.ok, res.lines


def _voice_gate(path: Path) -> tuple[bool, list[str]]:
    res = validate_spec(path, voice=True)
    return res.ok, res.lines


def _storyboard_gate(path: Path) -> tuple[bool, list[str]]:
    from stickstudio.render import storyboard

    try:
        out = storyboard(path, path.with_suffix(".board.png"))
    except _render_errors() as exc:
        return False, [f"STORYBOARD FAIL {exc}"]
    lines = [f"storyboard: {out}"]
    wc = out.with_suffix("") / "world_check.json"
    gates = json.loads(wc.read_text("utf-8")) if wc.is_file() else []
    lines += [f"{'PASS' if g['passed'] else 'FAIL'} {g['name']}: {g['detail']}" for g in gates]
    return bool(gates) and all(g["passed"] for g in gates), lines


def _make_gate(final: bool) -> Callable[[Path], tuple[bool, list[str]]]:
    def gate(path: Path) -> tuple[bool, list[str]]:
        from stickstudio.render import FilmLintError, make

        spec_path = path
        if final:
            raw = json.loads(path.read_text("utf-8"))
            raw["quality"] = "final"
            spec_path = path.with_name(path.stem + ".final.json")
            spec_path.write_text(dump_spec(raw), "utf-8")
        out_dir = path.parent / "render"
        try:
            res = make(spec_path, out_dir)
        except FilmLintError as exc:
            return False, [f"MAKE   FAIL gates before rendering: {exc}"]
        except _render_errors() as exc:
            return False, [f"MAKE   FAIL render: {exc}"]
        report = json.loads(res.report.read_text("utf-8"))
        lines = _gate_lines("QA", report.get("qa")) + _gate_lines("PACING", report.get("pacing"))
        lines.append(f"video: {res.video}")
        if res.qa_passed:
            pk = argparse.Namespace(spec=str(path), out_dir=str(out_dir / "package"), video=str(res.video),
                                    style="story", font=None, cover_text=None)
            cmd_package(pk)
        return res.qa_passed, lines

    return gate


def cmd_brief_form(_: argparse.Namespace) -> int:
    from stickstudio.brief import form

    print(form())
    return 0


def cmd_auto(a: argparse.Namespace) -> int:
    from stickstudio import auto

    if not a.topic and not a.brief:
        raise CliError("give a TOPIC or --brief B.json")
    slug = "".join(c if c.isalnum() else "-" for c in (a.topic or Path(a.brief).stem).lower()).strip("-")[:48]
    work = Path(a.out) if a.out else OUT_ROOT / "auto" / (slug or "film")
    try:
        llm = None if a.brief else auto.llm_from_env(a.llm_cmd)
        res = auto.run(work, topic=a.topic, brief_path=Path(a.brief) if a.brief else None, llm=llm,
                       fmt=a.format, style=a.style, rounds=a.rounds, validate=_validate_gate,
                       storyboard=None if a.no_storyboard else _storyboard_gate,
                       make=None if a.no_render else _make_gate(a.final), factcheck=not a.no_factcheck,
                       sources=a.source or (), voice=None if a.no_render else _voice_gate, lang=a.lang,
                       vision=auto.cmd_vision(a.llm_cmd) if a.llm_cmd and not a.brief else None)
    except auto.AutoError as exc:
        raise CliError(str(exc)) from exc
    print("\n".join(res.log))
    print(f"brief: {res.brief_path}\nspec: {res.spec_path}\nwork: {work}")
    return 0 if res.ok else 1


def cmd_qa(a: argparse.Namespace) -> int:
    from stickstudio import retention
    from stickstudio.qa import QAError, contact_sheet, run_gates
    from stickstudio.render import directed
    from stickstudio.spec import SpecError

    mp4 = Path(a.mp4)
    expect: dict[str, object] = {}
    timing = None
    if a.spec:
        try:
            film, spec_dict, _ = directed(Path(a.spec))
        except SpecError as exc:
            raise CliError(f"{a.spec} is not a valid spec:\n{_spec_error_text(exc)}") from exc
        expect = {"width": film.format.width, "height": film.format.height, "fps": float(film.format.fps)}
        timing = retention.spec_timing(spec_dict)
    try:
        qa = run_gates(mp4, expect)
        pace = retention.pacing(mp4, timing)
        sheet = contact_sheet(mp4, mp4.with_suffix(".contact.png"))
    except (QAError, FileNotFoundError) as exc:
        raise CliError(f"qa failed: {exc}") from exc
    print(qa.format())
    print(pace.format())
    print(f"contact sheet: {sheet}")
    ok = qa.passed and pace.passed
    print(f"=> {'PASS' if ok else 'FAIL'}")
    return 0 if ok else 1


def cmd_package(a: argparse.Namespace) -> int:
    from stickstudio.package import PackageError, make_package
    from stickstudio.spec import SpecError

    try:
        path = make_package(Path(a.spec), Path(a.out_dir), video=Path(a.video) if a.video else None, style=a.style,
                            font=a.font, overlay=a.cover_text)
    except SpecError as exc:
        raise CliError(f"{a.spec} is not a valid spec:\n{_spec_error_text(exc)}") from exc
    except (PackageError, FileNotFoundError, ValueError) as exc:
        raise CliError(f"package failed: {exc}") from exc
    pkg = json.loads(path.read_text("utf-8"))
    print("titles:")
    for t in pkg["titles"]:
        print(f"  {t}")
    print(f"description:\n  {pkg['description'].replace(chr(10), chr(10) + '  ')}")
    print(f"tags: {', '.join(pkg['tags'])}")
    cover = pkg["cover"]
    if cover.get("files"):
        print(f"cover: frame {cover['time_s']} s (score {cover['score']}), overlay {cover['overlay']!r}")
        for name in cover["files"].values():
            print(f"  {path.parent / name}")
    else:
        print(f"cover: skipped ({cover['note']})")
    print(f"package: {path}")
    return 0


# ---------------------------------------------------------------- vocabularies
KIT_PY = SCRIPTS / "blender" / "kit_props.py"
KIT_ROOT_FIELDS = ("at!", "z=0.0", "yaw=0.0", "scale=1.0", "id")  # read by kit_props._root for every kit prop


def _constants(tree: ast.Module) -> dict[str, str]:
    """Module-level string constants (kit colour names such as WOOD = "#a8774a"), for readable defaults."""
    out: dict[str, str] = {}
    for n in tree.body:
        if isinstance(n, ast.Assign) and len(n.targets) == 1:
            t, v = n.targets[0], n.value
            pairs = (zip(t.elts, v.elts) if isinstance(t, ast.Tuple) and isinstance(v, ast.Tuple)
                     else [(t, v)])
            for name, val in pairs:
                if isinstance(name, ast.Name) and isinstance(val, ast.Constant) and isinstance(val.value, str):
                    out[name.id] = repr(val.value)
    return out


def _item_fields(fn: ast.FunctionDef | None, consts: dict[str, str] | None = None) -> dict[str, str]:
    """Fields a builder reads: item.get("k", d) / item["k"] / kit helpers _f(item, "k", d) and _c(item, "k", d).
    A key read as item["k"] behind an `if "k" in item` guard or also read with .get() stays optional."""
    consts = consts or {}
    fields: dict[str, str] = {}
    subs: list[str] = []
    guarded = {str(n.left.value) for n in ast.walk(fn) if fn and isinstance(n, ast.Compare)
               and isinstance(n.left, ast.Constant) and any(isinstance(op, ast.In) for op in n.ops)
               and any(isinstance(c, ast.Name) and c.id == "item" for c in n.comparators)} if fn else set()

    def default(node: ast.expr) -> str:
        return consts.get(node.id, node.id) if isinstance(node, ast.Name) else ast.unparse(node)

    for n in ast.walk(fn) if fn else []:
        if (isinstance(n, ast.Call) and isinstance(n.func, ast.Attribute) and n.func.attr == "get"
                and isinstance(n.func.value, ast.Name) and n.func.value.id == "item"
                and n.args and isinstance(n.args[0], ast.Constant)):
            key = str(n.args[0].value)
            fields.setdefault(key, f"{key}={default(n.args[1])}" if len(n.args) > 1 else key)
        elif (isinstance(n, ast.Call) and isinstance(n.func, ast.Name) and n.func.id in ("_f", "_c")
              and len(n.args) >= 3 and isinstance(n.args[0], ast.Name) and n.args[0].id == "item"
              and isinstance(n.args[1], ast.Constant)):
            key = str(n.args[1].value)
            fields.setdefault(key, f"{key}={default(n.args[2])}")
        elif (isinstance(n, ast.Subscript) and isinstance(n.value, ast.Name) and n.value.id == "item"
              and isinstance(n.slice, ast.Constant)):
            subs.append(str(n.slice.value))
    for key in subs:  # item["k"] is required unless it is also read with .get() or behind an `in` guard
        if key not in fields:
            fields[key] = key if key in guarded else f"{key}!"
    return fields


def set_builders() -> dict[str, list[str]]:
    """Set item types from build.py BUILDERS and kit_props.py BUILDERS with the item fields each builder reads
    (field=default, field! = required); kit props also take at!, z, yaw, scale, id.

    shortcut: reads `item.get("k", default)` / `item["k"]` / `_f|_c(item, "k", default)` calls in the builder
    functions; a builder that reads fields another way will list fewer fields (upgrade: an explicit field table)."""
    tree = ast.parse(BUILD_PY.read_text("utf-8"), filename=str(BUILD_PY))
    names: tuple[str, ...] = ()
    funcs: dict[str, ast.FunctionDef] = {}
    for node in tree.body:
        if isinstance(node, ast.Assign) and any(isinstance(t, ast.Name) and t.id == "BUILDERS" for t in node.targets):
            value = ast.literal_eval(node.value)
            if not isinstance(value, tuple):
                raise CliError(f"{BUILD_PY}: BUILDERS is not a tuple")
            names = tuple(str(v) for v in value)
        elif isinstance(node, ast.FunctionDef):
            funcs[node.name] = node
    if not names:
        raise CliError(f"{BUILD_PY}: BUILDERS not found")
    out: dict[str, list[str]] = {name: list(_item_fields(funcs.get(name)).values()) for name in names}
    kit = ast.parse(KIT_PY.read_text("utf-8"), filename=str(KIT_PY))
    kit_funcs = {n.name: n for n in kit.body if isinstance(n, ast.FunctionDef)}
    consts = _constants(kit)
    table = next((n.value for n in kit.body if isinstance(n, ast.AnnAssign) and isinstance(n.target, ast.Name)
                  and n.target.id == "BUILDERS" and isinstance(n.value, ast.Dict)), None)
    if table is None:
        raise CliError(f"{KIT_PY}: BUILDERS dict not found")
    for k, v in zip(table.keys, table.values):
        if isinstance(k, ast.Constant) and isinstance(v, ast.Name):
            fields = _item_fields(kit_funcs.get(v.id), consts)
            root = [f for f in KIT_ROOT_FIELDS if f.split("=")[0].rstrip("!") not in fields]
            out.setdefault(str(k.value), root + list(fields.values()))
    return out


def cmd_vocab(a: argparse.Namespace) -> int:
    kind: str = a.cmd
    if kind == "poses":
        from stickstudio.poses import POSES

        print("\n".join(POSES))
    elif kind == "expressions":
        from stickstudio.figure import EXPRESSIONS

        print("\n".join(EXPRESSIONS))
    elif kind == "accessories":
        from stickstudio.figure import ACCESSORIES

        print("\n".join(ACCESSORIES))
    elif kind == "sets":
        print("# set item types (scripts/blender/build.py + kit_props.py); field! = required, field=default; "
              "metres, Z up")
        for name, fields in set_builders().items():
            print(f"{name}: {', '.join(fields) or '(no fields)'}")
    elif kind == "sfx":
        from stickstudio.sfx import REGISTRY

        for name in sorted(REGISTRY):
            doc = _first_line(REGISTRY[name].__doc__ or "")
            print(f"{name}: {doc}" if doc else name)
    else:
        from stickstudio.music import MOODS

        for name, m in MOODS.items():
            print(f"{name}: {m.tempo} bpm, {'minor' if 3 in m.scale else 'major'} pentatonic")
    return 0


# ---------------------------------------------------------------- delegation
def delegate(cmd: str, args: Sequence[str]) -> int:
    """Run scripts/animator-ultimate.py <cmd> <args> (same argv) and pass its exit code through."""
    if not LEGACY_CLI.is_file():
        raise CliError(f"{LEGACY_CLI} not found")
    try:
        r = subprocess.run([sys.executable, "-X", "utf8", str(LEGACY_CLI), cmd, *args], timeout=DELEGATE_TIMEOUT_S,
                           check=False)
    except subprocess.TimeoutExpired as exc:
        raise CliError(f"animator-ultimate.py {cmd} exceeded {DELEGATE_TIMEOUT_S:.0f} s") from exc
    return r.returncode


# ---------------------------------------------------------------- argparse
def build_parser() -> argparse.ArgumentParser:
    ap = argparse.ArgumentParser(prog="studio.py", description=__doc__.split("\n\n")[0],
                                 epilog="Workflow: doctor -> new -> validate -> storyboard -> make -> deliver.")
    sub = ap.add_subparsers(dest="cmd", required=True, metavar="command")

    def add(name: str, fn: Callable[[argparse.Namespace], int], help_: str) -> argparse.ArgumentParser:
        p = sub.add_parser(name, help=help_, description=help_)
        p.set_defaults(func=fn)
        return p

    add("doctor", cmd_doctor, "check deps, ffmpeg, Blender, GPU, fonts, write access (exit 1 on FAIL)")
    p = add("schema", cmd_schema, "print the film schema path (or --json for its content)")
    p.add_argument("--json", action="store_true")
    p = add("new", cmd_new, "write a complete starter spec that passes every pre-render gate")
    p.add_argument("out", help="output .json path")
    p.add_argument("--template", choices=sorted(TEMPLATES), default="story")
    p.add_argument("--overwrite", action="store_true")
    p = add("validate", cmd_validate, "schema + lint + hook/script retention scores (exit 1 on any error)")
    p.add_argument("spec")
    p.add_argument("--voice", action="store_true", help="time shots with the real TTS voice (needs edge-tts + network)")
    p = add("direct", cmd_direct, "write the director-pass spec and list its changes")
    p.add_argument("spec")
    p.add_argument("-o", "--output", help="default: <spec>.directed.json next to the spec")
    p = add("storyboard", cmd_storyboard, "render the middle frame of every shot into one sheet")
    p.add_argument("spec")
    p.add_argument("out", help="output .png")
    p.add_argument("--chapters", type=_parse_shots, help="long form: only these chapter indices (e.g. 0,3), "
                                                          "timed at the script estimate (no TTS)")
    p.add_argument("--shots", type=_parse_shots, help="only these shot indices")
    p = add("make", cmd_make, "render the film: voice, Blender, captions, mix, encode, QA + pacing")
    p.add_argument("spec")
    p.add_argument("--out", help=f"output dir (default {_rel(OUT_ROOT)}/<spec name>)")
    p.add_argument("--final", action="store_true", help="quality final (full Blender samples) instead of the spec's")
    p.add_argument("--force", action="store_true", help="render even when lint or the retention gate fails")
    p.add_argument("--shots", type=_parse_shots, help="re-render only these shot indices (others reuse the cache)")
    p = add("auto", cmd_auto, "one prompt -> film: proven facts, brief, compose, every gate, storyboard, render")
    p.add_argument("topic", nargs="?", help="what the video is about (needs a language model)")
    p.add_argument("--brief", help="a filled brief JSON (no language model needed)")
    p.add_argument("--lang", default="en", choices=["en", "cs", "es", "de", "fr", "pt"],
                   help="the film's main spoken language (written and gated in English, then translated)")
    p.add_argument("--llm-cmd", help="shell command that reads a prompt on stdin and prints the answer "
                                     "(default: STICKSTUDIO_LLM_CMD, or STICKSTUDIO_LLM_URL for an OpenAI-compatible API)")
    p.add_argument("--format", choices=("short", "long"), default="short")
    p.add_argument("--style", choices=("story", "explainer", "whatif"), default="story")
    p.add_argument("--rounds", type=int, default=12, help="model retries per step with the gate feedback")
    p.add_argument("--out", help="work dir (default examples/_out/auto/<topic>)")
    p.add_argument("--no-storyboard", action="store_true")
    p.add_argument("--no-render", action="store_true", help="stop after the storyboard gates")
    p.add_argument("--final", action="store_true", help="final quality render")
    p.add_argument("--no-factcheck", action="store_true", help="skip fetching the brief's sources (offline drafts)")
    p.add_argument("--source", action="append", help="extra web page to confirm facts against (repeatable); "
                                                     "use when the topic's Wikipedia references are books")
    add("brief-form", cmd_brief_form, "print the brief form a model fills in for `auto --brief`")
    p = add("qa", cmd_qa, "QA gates + pacing gate + contact sheet on a rendered MP4")
    p.add_argument("mp4")
    p.add_argument("--spec", help="the spec it was rendered from (format targets + narration-aware pacing)")
    p = add("package", cmd_package, "YouTube Shorts upload package: titles, description, tags, cover images")
    p.add_argument("spec")
    p.add_argument("out_dir", help="output dir for package.json + cover_1080x1920.png + thumb_1280x720.png")
    p.add_argument("--video", help="rendered MP4 to pick the cover frame from (text-only package without it)")
    p.add_argument("--style", choices=("story", "zack"), default="story", help="zack: one trailing emoji per title")
    p.add_argument("--font", help="caption font for the cover text (fredoka | nunito | lilita | luckiest)")
    p.add_argument("--cover-text", help="override the 1-4 word cover overlay")
    for name, what in (("poses", "pose names"), ("expressions", "face expressions"),
                       ("sets", "set item types and their fields"), ("sfx", "synthesized SFX names"),
                       ("moods", "music moods"), ("accessories", "cast look accessories")):
        add(name, cmd_vocab, f"list {what}")
    for name in DELEGATED:
        sub.add_parser(name, help=f"delegate to animator-ultimate.py {name} (same arguments)", add_help=False)
    return ap


def main(argv: Sequence[str] | None = None) -> int:
    args = list(sys.argv[1:] if argv is None else argv)
    if args and args[0] in DELEGATED:
        try:
            return delegate(args[0], args[1:])
        except CliError as exc:
            print(f"error: {exc}", file=sys.stderr)
            return 1
    a = build_parser().parse_args(args)
    try:
        return int(a.func(a))
    except CliError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
