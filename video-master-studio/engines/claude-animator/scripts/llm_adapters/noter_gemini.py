"""--llm-cmd adapter: prompt on stdin -> the Gemini web app through nOTERINO's noter2 driver -> answer on stdout.

    studio.py auto "TOPIC" --llm-cmd "python -X utf8 scripts/llm_adapters/noter_gemini.py"

Uses the owner's signed-in Gemini accounts via `noter2 actions run gemini_app.generate_text` (Playwright; the
noter2 fleet picks the account and enforces its usage ceiling). Temporary chats keep the Gemini history clean.
NOTER_HOME overrides the nOTERINO checkout; NOTER_CHANNEL the channel key the action is billed to (default main).
NOTER_GEMINI_MODE picks the model: hydrogen_4 (default: "Everyday help", the light model; the studio's prompts are
small single jobs, so it is enough and spends the least of the account's quota), neon_4 ("Deeper analysis"),
carbon_4 or auto. NOTER_GEMINI_THINKING = low | medium | high sets the thinking depth of a fixed model.
"""

from __future__ import annotations

import json
import os
import subprocess
import sys
import time
from pathlib import Path

DEFAULT_HOME = Path(r"C:/Users/jakub/Desktop/chackere/!_AI/nOTERINO")
TIMEOUT_S = 600.0
LEASE_TRIES = 40  # 30 min: other factory jobs hold the browser for whole renders
LEASE_WAIT_S = 45.0
MODES = ("hydrogen_4", "neon_4", "carbon_4", "auto")
THINKING = ("low", "medium", "high")
DEFAULT_MODE = "hydrogen_4"
CMD_LIMIT = 30000  # Windows CreateProcess caps a command line at 32,767 characters


def _last_json(text: str) -> dict[str, object]:
    """The pretty-printed result object noter2 prints after its one-line event log."""
    start = text.rfind("\n{\n")
    blob = text[start + 1:] if start != -1 else text[text.find("{"):]
    data = json.loads(blob)
    if not isinstance(data, dict):
        raise ValueError("noter2 result is not a JSON object")
    return data


def main() -> int:
    prompt = sys.stdin.read()
    if not prompt.strip():
        print("noter_gemini: empty prompt on stdin", file=sys.stderr)
        return 2
    home = Path(os.environ.get("NOTER_HOME", str(DEFAULT_HOME)))
    exe = home / ".venv" / "Scripts" / "noter2.exe"
    if not exe.is_file():
        print(f"noter_gemini: {exe} not found; set NOTER_HOME to the nOTERINO checkout", file=sys.stderr)
        return 2
    mode = os.environ.get("NOTER_GEMINI_MODE", DEFAULT_MODE)
    first, _, rest = prompt.partition("\n")
    if first.startswith("#mode:"):  # one prompt may ask for another model (the studio's web-search prompt)
        mode, prompt = first[len("#mode:"):].strip(), rest
    thinking = os.environ.get("NOTER_GEMINI_THINKING", "")
    if mode not in MODES or thinking not in ("", *THINKING):
        print(f"noter_gemini: NOTER_GEMINI_MODE is one of {', '.join(MODES)}; NOTER_GEMINI_THINKING one of "
              f"{', '.join(THINKING)}", file=sys.stderr)
        return 2
    request: dict[str, object] = {"channel_key": os.environ.get("NOTER_CHANNEL", "main"), "prompt": prompt,
                                  "model_mode": mode, "temporary_chat": True,
                                  "timeout_ms": int(TIMEOUT_S * 1000) - 30_000}
    if thinking and mode != "auto":
        request["thinking_level"] = thinking
    files = [f for f in os.environ.get("STICKSTUDIO_LLM_FILES", "").split(os.pathsep) if f]
    if files:  # pictures for the model to look at (the studio's storyboard critic)
        missing = [f for f in files if not Path(f).is_file()]
        if missing:
            print(f"noter_gemini: no such file: {missing[0]}", file=sys.stderr)
            return 2
        request["upload_files"] = files
    payload = json.dumps(request)
    if len(payload) > CMD_LIMIT:
        print(f"noter_gemini: prompt of {len(payload)} chars exceeds the {CMD_LIMIT}-char command line", file=sys.stderr)
        return 2
    last = "no attempt ran"
    for busy in range(BUSY_TRIES):  # a canned error or a timeout is the web app being busy: wait and ask again
        if busy:
            time.sleep(BUSY_WAIT_S * busy)
        code, last, text = _ask(exe, home, payload)
        if code == 0:
            sys.stdout.write(text)
            return 0
        if code == REFUSED:
            break
    print(f"noter_gemini: {last}", file=sys.stderr)
    return code


REFUSED = 3  # the factory's prompt policy rejected the request: asking again cannot help
BUSY_TRIES = 3
BUSY_WAIT_S = 45.0


def _ask(exe: Path, home: Path, payload: str) -> tuple[int, str, str]:
    """(exit code, error text, answer) of one generation; waits while another job holds the browser profile."""
    r: subprocess.CompletedProcess[str] | None = None
    for attempt in range(LEASE_TRIES):
        try:
            r = subprocess.run([str(exe), "actions", "run", "gemini_app.generate_text", "--payload", payload],
                               cwd=home, capture_output=True, text=True, encoding="utf-8", timeout=TIMEOUT_S,
                               check=False)
        except subprocess.TimeoutExpired:
            return 1, f"Gemini did not answer within {TIMEOUT_S:.0f} s", ""
        if r.returncode == 0 or "ProfileLeaseError" not in (r.stderr or "") + (r.stdout or ""):
            break
        if attempt + 1 < LEASE_TRIES:
            time.sleep(LEASE_WAIT_S)
    assert r is not None
    if r.returncode != 0:
        out = r.stderr or r.stdout
        return (REFUSED if "ConstraintError" in out else 1), f"noter2 exit {r.returncode}: {out[-800:]}", ""
    try:
        res = _last_json(r.stdout)
    except (ValueError, json.JSONDecodeError) as exc:
        return 1, f"unreadable noter2 output ({exc}): {r.stdout[-400:]}", ""
    text = res.get("text_output")
    if res.get("status") != "completed" or not isinstance(text, str) or not text.strip():
        return 1, f"generation {res.get('status')} on {res.get('account_alias')}: {res.get('notes')}", ""
    return 0, "", text


if __name__ == "__main__":
    sys.exit(main())
