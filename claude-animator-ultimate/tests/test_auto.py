"""auto: one prompt -> proven facts -> brief -> gated spec, with a scripted fake model (run: python tests/test_auto.py).

The fake model answers badly first (a question hook, an invented quote) to prove the loop hands the exact gate
errors back and converges, the way a weak model would.
"""

from __future__ import annotations

import json
import os
import shutil
import sys
import tempfile
import urllib.parse
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

import studio
from stickstudio import auto, brief

auto.SENSE_RUNS = 0
# the scripted answers are built on the 35 s example brief: keep the word budget it was written for
auto.WORDS = {**auto.WORDS, "short": (75, 135)}
auto.LINE_COUNT = {**auto.LINE_COUNT, "short": (9, 11)}  # the scripted models hold no reader's verdict; test_looks covers the sense critic

TMP = Path(tempfile.mkdtemp(prefix="auto_"))
WIKI_TEXT = (
    "The de Havilland Comet was the first jet airliner. Two Comets broke up in mid-air over the Mediterranean in "
    "the first months of the year. The entire fuselage was tested in a dedicated water tank built at Farnborough. "
    "In water-tank testing, engineers subjected G-ALYU to repeated repressurisation, and after 3,057 flight cycles "
    "G-ALYU burst open. The crack started at the corner of a square window cut-out."
)
REF = "https://www.aircraftinvestigation.info/comet.html"
REF_TEXT = ("<p>G-ALYU was submerged in a special built water tank at Farnborough. After 3057 flight cycles the "
            "fuselage of G-ALYU burst open in the water tank.</p><p>The whole fuselage was tested in a water tank "
            "built at Farnborough for the purpose.</p><p>Two Comets broke apart in mid-air over the Mediterranean, "
            "within months.</p><p>" + "Background on the investigation and the aircraft type. " * 8 + "</p>")


def fake_raw(url: str) -> str:
    q = urllib.parse.parse_qs(urllib.parse.urlparse(url).query)
    if q.get("list") == ["search"]:
        return json.dumps({"query": {"search": [{"title": "De Havilland Comet"}]}})
    return json.dumps({"query": {"pages": {"1": {"title": "De Havilland Comet", "extract": WIKI_TEXT,
                                                  "extlinks": [{"*": REF}, {"*": "https://web.archive.org/x"}]}}}})


def fake_pages(url: str) -> str:
    if url == REF:
        return auto.facts.page_text(REF_TEXT)
    if "wikipedia.org" in url:
        return WIKI_TEXT
    raise OSError(f"404 {url}")


def scripted(answers: list[str]) -> auto.Llm:
    prompts: list[str] = []

    def ask(prompt: str) -> str:
        prompts.append(prompt)
        if "Which lines state something the facts do not support" in prompt and len(prompts) > len(answers):
            return '{"unsupported": []}'  # the fact critic, when a test scripts no answer for it
        return answers[len(prompts) - 1]

    ask.prompts = prompts  # type: ignore[attr-defined]
    return ask


def _good_brief() -> dict[str, object]:
    raw = json.loads((ROOT / "examples" / "briefs" / "comet.json").read_text("utf-8"))
    raw["facts"] = []
    return raw


def test_json_block_and_feedback() -> None:
    assert auto.json_block('<think>{"x": 1}</think> Sure!\n```json\n{"a": {"b": "}"}}\n```') == {"a": {"b": "}"}}
    # live runs: a quoted example object before the brief, and escaped quotes inside strings
    answer = 'Like {"kind": "farm"} here: {"beats": [{"text": "He says \\"hi\\" {x}"}], "cast": {}, "places": {}}'
    assert auto.json_block(answer, ("beats", "cast", "places"))["beats"][0]["text"] == 'He says "hi" {x}'  # type: ignore[index]
    assert auto.json_block('{"a": 1} {"a": 1, "b": [1, 2, 3]}') == {"a": 1, "b": [1, 2, 3]}  # else the largest
    fb = auto.gate_feedback(["  ERROR hook_question #0: hook is a question; make it a statement",
                             "HOOK   FAIL 10/100 (gate 70) length=15", "  1. Add the reveal: 'You see, ...'"])
    assert fb == ["beats[0].text: hook is a question; make it a statement (hook_question)",
                  "HOOK FAIL 10/100 (gate 70) length=15", "fix: Add the reveal: 'You see, ...'"], fb


def test_research_proves_facts_with_a_second_site() -> None:
    bad = {"facts": [{"claim": "The fuselage burst after 9,999 cycles", "quote": "it exploded after many cycles"}]}
    good = {"facts": [
        {"claim": "After 3,057 flight cycles G-ALYU burst open", "quote": "after 3,057 flight cycles G-ALYU burst open"},
        {"claim": "The entire fuselage was tested in a water tank built at Farnborough",
         "quote": "The entire fuselage was tested in a dedicated water tank built at Farnborough"},
        {"claim": "Two Comets broke up in mid-air over the Mediterranean",
         "quote": "Two Comets broke up in mid-air over the Mediterranean"}]}
    llm = scripted([json.dumps(bad), "```json\n" + json.dumps(good) + "\n```"])
    log: list[str] = []
    proven = auto.research("comet airliner", llm, "short", log, 2, fake_raw, fake_pages)
    assert len(proven) == 3, log
    assert all(len({auto.facts.domain(s.url) for s in f.sources}) == 2 for f in proven)
    assert "not an exact fragment of the SOURCE TEXT" in llm.prompts[1]  # type: ignore[attr-defined]
    assert "3057" in auto.facts.norm(proven[0].sources[1].quote)


def test_write_loop_feeds_gate_errors_back() -> None:
    proven = [brief.Fact("After 3,057 flight cycles G-ALYU burst open",
                         (brief.Source("https://en.wikipedia.org/wiki/X", "after 3,057 flight cycles"),
                          brief.Source(REF, "After 3057 flight cycles the fuselage")))]
    weak = _good_brief()
    weak["beats"][0]["text"] = "How does an engineer test a plane?"  # type: ignore[index]
    weak["beats"][1]["do"] = "dance"  # type: ignore[index]
    llm = scripted(["not json at all", json.dumps(weak), json.dumps(_good_brief())])
    log: list[str] = []
    (TMP / "w").mkdir(parents=True, exist_ok=True)
    path = auto.write_brief("comet", proven, llm, "short", "story", TMP / "w", studio._validate_gate, log, 4)
    assert path.name == "brief_r2.json", log  # a non-JSON answer is retried inside its step, not a lost round
    p = llm.prompts  # type: ignore[attr-defined]
    assert "Write the narration" in p[1]  # the unusable hook answer costs nothing: the chain goes on
    assert any("repaired 1 choice(s): beats[1].do: 'dance' -> 'celebrate'" in ln for ln in log), log  # no retry spent
    assert "beats[0].text: hook is a question" in p[2], p[2][-900:]
    assert "Rewrite ONLY line(s) 0" in p[2] and '"do"' not in p[2]  # a wording fix sees only the sentences
    assert json.loads(path.read_text("utf-8"))["facts"][0]["claim"].startswith("After 3,057")  # facts injected


def test_writer_chain_three_small_prompts() -> None:
    # user rule 2026-11-26: split the work into small prompts so a weak model gets every part right
    proven = [brief.Fact("After 3,057 flight cycles G-ALYU burst open",
                         (brief.Source("https://en.wikipedia.org/wiki/X", "after 3,057 flight cycles"),
                          brief.Source(REF, "After 3057 flight cycles the fuselage")))]
    good = _good_brief()
    beats = good["beats"]
    assert isinstance(beats, list)
    lines = {"title": good["title"], "lines": [{"beat": b["beat"], "text": b["text"]} for b in beats]}
    stage = {"cast": good["cast"], "places": good["places"],
             "beats": [{"place": b["place"], "who": b["who"]} for b in beats]}
    short = {**stage, "beats": stage["beats"][:-1]}
    act = {"beats": [{k: v for k, v in b.items() if k not in ("beat", "text", "place", "who")} for b in beats]}
    hooks = {"hooks": ["How do planes break?", "A pilot counts 9,999 rivets, but one is loose.", beats[0]["text"]]}
    llm = scripted([json.dumps(hooks), json.dumps(lines), json.dumps(short), json.dumps(stage), json.dumps(act)])
    log: list[str] = []
    (TMP / "chainw").mkdir(parents=True, exist_ok=True)
    path = auto.write_brief("comet", proven, llm, "short", "story", TMP / "chainw", studio._validate_gate, log, 2)
    p = llm.prompts  # type: ignore[attr-defined]
    assert path.name == "brief_r1.json" and len(p) == 6 and "Proven facts:" in p[5], log
    assert "different first sentences" in p[0] and "roles:" not in p[0]
    # code picked the best-scoring hook (not the question, not the one with an unproven number) and fixed line 0
    assert "Write the narration" in p[1] and f"keep it word for word: {beats[0]['text']}" in p[1]
    assert "1,000 -> 2,000 -> 3,057" in p[1] and "roles:" not in p[1] and "do / other_do" not in p[1]
    assert "Choose its cast" in p[2] and "do / other_do" not in p[2]
    assert f"the script has {len(beats)} lines" in p[3]  # the wrong row count comes back as the exact problem
    assert "For every line choose the acting" in p[4] and "place kinds" not in p[4]
    assert max(len(x) for x in p) < 5200, [len(x) for x in p]  # every prompt stays small
    assert json.loads(path.read_text("utf-8"))["beats"] == beats


def test_copied_example_phrase_and_fact_critic() -> None:
    # live run 2026-11-26 (free fast model): every gate passed, yet the molasses script said the tank "kept
    # breaking in the sky" (the Comet example) and that a worker "rides it like a surfer" (invented)
    proven = [brief.Fact("A wave of molasses 25 feet high killed 21 people",
                         (brief.Source("https://a.org/x", "a wave 25 feet high killed 21 people"),
                          brief.Source("https://b.org/y", "a wave 25 feet high killed 21 people")))]
    raw = _good_brief()
    assert auto.example_leaks(raw, proven) and "copied from the example" in auto.example_leaks(raw, proven)[0]
    comet = [brief.Fact("After 3,057 flight cycles G-ALYU burst open", proven[0].sources)]
    assert auto.example_leaks(raw, comet) == []  # the example's own topic may use its wording
    llm = scripted(['{"unsupported": [{"line": 1, "why": "nobody surfed"}, {"line": 99, "why": "x"}, "junk"]}'])
    got = auto.critic(raw, proven, llm)
    assert len(got) == 1 and got[0].startswith("beats[1].text: states something no proven fact supports (nobody")
    assert auto.TEXT_PROBLEM.match(got[0])  # so the fix goes through the sentences-only revision
    assert auto.critic(raw, proven, scripted(["no json"])) == []


def test_tidy_and_single_line_rewrite() -> None:
    # live runs 2026-11-26: cast id "1" and a gauge of 25 each cost Gemini and the free model whole rounds
    raw = _good_brief()
    cast = raw["cast"]
    beats = raw["beats"]
    assert isinstance(cast, dict) and isinstance(beats, list)
    first = next(iter(cast))
    raw["cast"] = {("1" if k == first else k): v for k, v in cast.items()}
    for b in beats:
        b["who"] = ["1" if w == first else w for w in b["who"]]
    beats[2]["prop"] = {"id": "Wave Height", "kind": "gauge", "label": "FEET", "value": 25, "on_word": "25"}
    notes = auto.tidy(raw)
    assert "'1' -> 'c1'" in notes[0] and "gauge 25 -> counter" in notes[1], notes
    assert beats[2]["prop"]["id"] == "wave_height" and all("1" not in b["who"] for b in beats)
    got = auto.merge_rewrites(raw, [{"line": 1, "text": " New line. "}, {"line": 99, "text": "x"}])
    assert got["beats"][1]["text"] == "New line." and got["beats"][0] == beats[0]  # type: ignore[index]
    prompt = auto.rewrite_prompt(raw, [], ["beats[1].text: too long", "beats[4].text: a question"])
    assert "Rewrite ONLY line(s) 1, 4" in prompt and '"do"' not in prompt


def test_long_chain_writes_one_chapter_per_prompt() -> None:
    # user rule 2026-11-26: long videos too, split into small prompts so every part comes out right
    good = _good_brief()
    proven = [brief.Fact("After 3,057 flight cycles G-ALYU burst open",
                         (brief.Source("https://en.wikipedia.org/wiki/X", "after 3,057 flight cycles"),
                          brief.Source(REF, "After 3057 flight cycles the fuselage")))]
    hook = good["beats"][0]["text"]  # type: ignore[index]
    cast = {"eng": "engineer", "boss": "boss", "pilot": "pilot"}
    places = {p: {"kind": k, "objects": [o]} for p, k, o in (
        ("lab", "test_facility", "airliner"), ("field", "airfield", "hangar"), ("office", "office", "tv"),
        ("town", "town", "car"))}
    seen: list[str] = []
    bad_once = {"done": False}

    def chapter_lines(last: bool) -> list[str]:
        body = ["A tired engineer walks around the giant silver airliner in the cold hangar.",
                'His boss laughs, "That shiny plane will never break, so stop wasting my water!"',
                "Then the engineer fills the huge steel tank with water around the whole plane."]
        body += [f"So the pumps push the cabin walls out and in for test day number {w}." for w in
                 ("one", "two", "three", "four", "five", "six", "seven")]
        end = ["You see, the square window corners gathered all the force in one small spot.",
               "The cracked plane sits in the drained tank while the boss stares at the hole."] if last else \
              ["Now the gauge needle shakes, and the engineer leans closer to the cold metal.",
               "The boss walks away, but a thin line creeps across the metal skin."]
        return ["The whole hangar goes quiet while the pumps start their slow heavy beat.", *body, *end]

    def llm(prompt: str) -> str:
        seen.append(prompt)
        if "different first sentences" in prompt:
            return json.dumps({"hooks": [hook]})
        if "Plan a 9-chapter" in prompt:
            return json.dumps({"title": "Why A Jet Was Sunk In A Tank",
                               "chapters": [{"title": f"Part {i + 1}", "about": "the test goes on", "facts": [0]}
                                            for i in range(9)]})
        if "Choose its cast" in prompt:
            return json.dumps({"cast": cast, "places": places})
        if "Which lines state something" in prompt:
            return '{"unsupported": []}'
        if "Write the narration of chapter" in prompt:
            last = "chapter 9 only" in prompt
            lines = chapter_lines(last)
            if "chapter 2 only" in prompt and not bad_once["done"]:
                bad_once["done"] = True
                lines[3] = "Is the plane safe?"
            return json.dumps({"lines": lines})
        if "One chapter of a cartoon video" in prompt:
            n = int(prompt.split("with exactly ")[1].split(" ")[0])
            return json.dumps({"beats": [{"place": "lab", "who": ["eng", "boss"] if i % 2 else ["eng"],
                                          "do": ("work", "point", "think")[i % 3], "feel": "determined"}
                                         for i in range(n)]})
        raise AssertionError(prompt[:200])

    log: list[str] = []
    raw = auto.chain_long("comet", proven, llm, "story", [], log)
    beats = raw["beats"]
    assert isinstance(beats, list) and len(beats) == 9 * 13, len(beats)
    assert [b["chapter"] for b in beats if "chapter" in b] == [f"Part {i + 1}" for i in range(9)]
    assert beats[0]["text"] == hook and beats[0]["beat"] == "hook" and beats[13]["beat"] == "rehook"
    assert beats[-1]["beat"] == "payoff" and beats[-2]["beat"] == "reveal" and beats[2]["beat"] == "doubt"
    retry = [p for p in seen if "chapter 2 only" in p]
    assert len(retry) == 2 and "line 4 asks a question" in retry[1]  # only the bad chapter was written again
    assert max(len(p) for p in seen) < 4500, max(len(p) for p in seen)  # every prompt stays small
    assert len(log) == 9 and "13 lines" in log[0], log
    raw.update(facts=auto._facts_json(proven), format="long", style="story")
    b = brief.parse(raw, repair=True)
    assert len(b.beats) == 117
    # a long script shows the rewrite prompt only the neighbourhood of the line to fix
    rp = auto.rewrite_prompt(raw, proven, ["beats[50].text: too vague"])
    assert "\n47. [" in rp and "\n53. [" in rp and "\n46. [" not in rp and "\n54. [" not in rp


def test_paragraph_answers_become_one_sentence_per_line() -> None:
    # live long run 2026-11-26 (free model): chapters came back as one 140-word line and sank the whole brief
    para = ("The tank groaned all night while the manager slept in his warm office. Then a rivet shot out like a"
            " bullet. \"It is only settling,\" he told the frightened workers. The wave rose higher.")
    got = auto.one_sentence_lines([para, "A short line stays."])
    assert got[0].startswith("The tank groaned") and got[1] == "Then a rivet shot out like a bullet."
    assert got[2].startswith('"It is only settling,"') and got[-1] == "A short line stays." and len(got) == 5
    long = ("The brown wave rolled down the narrow street faster than a running horse, and it lifted the wooden"
            " firehouse off its stone base")
    a, b = auto.one_sentence_lines([long])
    assert a.endswith(".") and b[0].isupper() and max(len(a.split()), len(b.split())) <= 17


def test_slow_line_is_split_by_code() -> None:
    # live Trieste run 2026-11-26: six rounds were lost to "shot lasts 7.8 s; max 6 s" on 17-word lines
    raw = {"beats": [
        {"beat": "hook", "text": "A pilot seals himself inside a steel ball, but the window cracks at 9,000 metres.",
         "place": "sea", "who": ["p"], "do": "work", "feel": "scared",
         "prop": {"id": "depth", "kind": "counter", "label": "M", "value": 9000, "on_word": "9,000"}},
        {"beat": "setup", "text": "The crew waits above.", "place": "sea", "who": ["p"], "do": "stand", "feel": "sad"}]}
    assert auto.split_slow_beats(raw, ["beats[1].text: names nothing visible"]) is None
    got = auto.split_slow_beats(raw, ["beats[0].text: shot lasts 7.76667 s; max 6 s (shot_duration)"])
    assert got is not None
    a, b, c = got["beats"]  # type: ignore[misc]
    assert a["text"] == "A pilot seals himself inside a steel ball." and a["beat"] == "hook" and "prop" not in a
    assert b["text"] == "The window cracks at 9,000 metres." and b["beat"] == "bridge" and b["prop"]["value"] == 9000
    assert c["text"] == "The crew waits above." and "14 words" in auto.lines_prompt("x", [], "short", "story", [])


def test_localize_translates_in_small_checked_prompts() -> None:
    # user rule 2026-11-26: Czech channels publish in Czech; the film is written and gated in English first
    spec = {"title": "Why A Ship Dove Seven Miles", "voice": {"enabled": True, "voice": "en-US-GuyNeural"},
            "shots": [
                {"text": "A pilot seals a steel ball and sinks 10,916 meters.", "beat": "hook", "set": "sea",
                 "changes": [{"id": "depth", "at": "word:10,916", "dur": 1.2, "to": {"value": 10916}}]},
                {"text": 'A skeptic scoffs, "That tank will crush like a tin can!"', "beat": "doubt", "set": "dock",
                 "sfx": [{"name": "laugh", "at": "word:scoffs"}]},
                {"text": "You see, gasoline is lighter than water.", "beat": "reveal", "set": "sea"}]}
    path = TMP / "loc.json"
    path.write_text(json.dumps(spec), "utf-8")
    bad = {"title": "Proč loď klesla jedenáct kilometrů",
           "lines": ["Pilot se zavře do ocelové koule a klesne hluboko.",  # the number is gone
                     "Skeptik se směje: „Ta nádrž praskne jako plechovka!“", "Víte, benzín je lehčí než voda."]}
    good = {**bad, "lines": ["Pilot se zavře do ocelové koule a klesne 10 916 metrů.", *bad["lines"][1:]]}
    edited = {"lines": [good["lines"][0], good["lines"][1], "Víte, benzín je lehčí než voda."]}
    llm = scripted([json.dumps(bad, ensure_ascii=False), json.dumps(good, ensure_ascii=False),
                    json.dumps(edited, ensure_ascii=False)])
    log: list[str] = []
    out = auto.localize(path, "cs", llm, log)
    p = llm.prompts  # type: ignore[attr-defined]
    assert len(p) == 3 and "natural spoken Czech" in p[0] and "line 1 lost the number 10916" in p[1]
    assert "native Czech editor" in p[2] and "EN: A pilot seals" in p[2]  # the editor pass sees both languages
    assert auto.translation_problems(["Then Trieste lands in Challenger Deep."], ["Pak Tiřeste dosedne v Challenger Deep."])
    got = json.loads(out.read_text("utf-8"))
    assert out.name == "loc.cs.json" and got["language"] == "cs" and got["voice"]["voice"] == "cs-CZ-AntoninNeural"
    assert got["title"].startswith("Proč") and got["shots"][0]["changes"][0]["at"] == "word:916"
    assert got["shots"][1]["text"].count('"') == 2 and got["shots"][1]["sfx"][0]["at"].startswith("word:")
    assert got["shots"][2]["text"].startswith("Víte,") and got["shots"][0]["set"] == "sea"
    # a translated line the voice reads too slowly is cut in two shots
    long = dict(got)
    long["shots"] = [{"text": "Pilot se zavře do ocelové koule, a pak pomalu klesá do černé hlubiny oceánu.",
                      "beat": "hook", "set": "sea", "chapter": {"title": "X"}}]
    out.write_text(json.dumps(long, ensure_ascii=False), "utf-8")
    assert not auto.split_slow_shots(out, ["  WARN  shot_duration #0: shot lasts 5.5 s; aim for 3-5 s"])
    assert auto.split_slow_shots(out, ["  ERROR shot_duration #0: shot lasts 7.1 s; max 6 s"])
    two = json.loads(out.read_text("utf-8"))["shots"]
    assert len(two) == 2 and two[0]["text"].endswith("koule.") and "chapter" not in two[1] and two[1]["beat"] == "setup"


def test_picture_follows_the_words() -> None:
    # owner 2026-11-26 on the first Gemini film: "why is the submarine not under water? and there is a crane",
    # and the counter read 10,916 METERS while the voice said 35,814 feet. General rules, for every topic.
    raw: dict[str, object] = {
        "cast": {"pilot": "pilot"},
        "places": {"harbor": {"kind": "beach", "objects": ["boat", "tower_crane", "pipes"]},
                   "deep": {"kind": "trench", "objects": ["trieste"]}},
        "custom": {"trieste": {"parts": []}},
        "beats": [
            {"beat": "hook", "text": "A pilot fills a boat with gasoline and dives 10,916 meters.", "place": "harbor",
             "who": ["pilot"], "prop": {"id": "depth", "kind": "counter", "label": "DEPTH", "value": 5, "on_word": "dives"}},
            {"beat": "escalate", "text": "Then it drops past 20,000 feet.", "place": "deep", "who": ["pilot"],
             "other_do": "stand", "prop": {"id": "depth", "kind": "counter", "label": "METERS", "value": 10916,
                                            "on_word": "thousand"}}]}
    notes = auto.tidy(raw)
    assert raw["places"]["harbor"]["objects"] == ["boat"] and raw["places"]["deep"]["objects"] == ["trieste"], notes  # type: ignore[index]
    b0, b1 = raw["beats"]  # type: ignore[misc]
    assert b0["prop"] == {"id": "depth", "kind": "counter", "label": "METERS", "value": 10916, "on_word": "10,916"}
    assert "prop" not in b1  # one counter counts in one unit; the line in feet shows no counter
    raw["custom"]["deep_seabed"] = {"parts": []}  # type: ignore[index]
    raw["places"]["deep"]["objects"] = ["deep_seabed", "trieste"]  # type: ignore[index]
    auto.tidy(raw)  # terrain is the place, never an object
    assert raw["places"]["deep"]["objects"] == ["trieste"] and "deep_seabed" not in raw["custom"]  # type: ignore[index]
    assert b1["who"] == [] and "other_do" not in b1 and b0["who"] == ["pilot"]
    assert any("never names them" in n for n in notes) and any("nobody stands under water" in n for n in notes)
    assert brief.nearest("trench", brief.PLACES) == "underwater" or "trench" in brief.SYNONYMS


def test_real_voice_read_feeds_back() -> None:
    # live Emu War run: the estimate passed, the real TTS read 107 words in 42.4 s and make refused to render
    proven = [brief.Fact("After 3,057 flight cycles G-ALYU burst open",
                         (brief.Source("https://en.wikipedia.org/wiki/X", "after 3,057 flight cycles"),
                          brief.Source(REF, "After 3057 flight cycles the fuselage")))]
    calls: list[Path] = []

    def voice(p: Path) -> tuple[bool, list[str]]:
        calls.append(p)
        if len(calls) == 1:
            return False, ["  ERROR word_count: 107 words for 42.4 s; need 110-165 (2.6-3.9 words/s for a real voice read)"]
        return True, ["=> PASS"]

    llm = scripted([json.dumps(_good_brief()), json.dumps(_good_brief())])
    log: list[str] = []
    (TMP / "v").mkdir(parents=True, exist_ok=True)
    path = auto.write_brief("comet", proven, llm, "short", "story", TMP / "v", studio._validate_gate, log, 3, voice)
    assert path.name == "brief_r2.json" and len(calls) == 2, log
    assert "script: 107 words for 42.4 s; need 110-165" in llm.prompts[1], llm.prompts[1][-600:]  # type: ignore[attr-defined]


def test_model_timeout_and_partial_revision_do_not_kill_the_run() -> None:
    # live nOTERINO run: one Gemini timeout aborted the film, and revisions came back without title/cast/places
    proven = [brief.Fact("After 3,057 flight cycles G-ALYU burst open",
                         (brief.Source("https://en.wikipedia.org/wiki/X", "after 3,057 flight cycles"),
                          brief.Source(REF, "After 3057 flight cycles the fuselage")))]
    weak = _good_brief()
    weak["beats"][0]["text"] = "How does an engineer test a plane?"  # type: ignore[index]
    answers = [json.dumps(weak), None, json.dumps({"beats": _good_brief()["beats"]})]
    calls = {"n": 0}

    def llm(prompt: str) -> str:
        if "Which lines state something" in prompt:
            return '{"unsupported": []}'
        a = answers[calls["n"]]
        calls["n"] += 1
        if a is None:
            raise auto.AutoError("LLM command failed (exit 1)\nnoter_gemini: generation timed_out on acct2")
        return a

    log: list[str] = []
    (TMP / "t").mkdir(parents=True, exist_ok=True)
    path = auto.write_brief("comet", proven, llm, "short", "story", TMP / "t", studio._validate_gate, log, 4)
    got = json.loads(path.read_text("utf-8"))
    assert path.name == "brief_r3.json" and got["title"] == weak["title"] and got["cast"] == weak["cast"], log
    assert any("model call failed" in ln and "timed_out" in ln for ln in log), log


def _parts(n: int, z0: float = 0.0) -> list[dict[str, object]]:
    return [{"shape": "cylinder" if i % 2 else "box", "size": [1 + i * 0.1, 1, 1], "at": [0, -1, z0 + i * 0.5],
             "color": f"#{(i * 40) % 256:02x}5a3c"} for i in range(n)]


def test_object_chain_plan_structure_detail_library() -> None:
    # user rule 2026-11-26: one small prompt per job (plan -> structure -> detail), every object as detailed as
    # possible, and a finished design is never generated twice
    old = auto.OBJECT_LIBRARY
    auto.OBJECT_LIBRARY = TMP / "objects"
    try:
        raw = _good_brief()
        raw["facts"] = [{"claim": "c", "sources": [{"url": "https://a.org/x", "quote": "one two three four"},
                                                    {"url": "https://b.org/y", "quote": "one two three four"}]}]
        path = TMP / "chain.json"
        path.write_text(json.dumps(raw), "utf-8")
        plan = {"objects": [{"place": "gate", "name": "molasses_tank", "height_m": 15,
                             "describe": "A riveted brown steel storage tank 15 m tall."},
                            {"place": "office", "use": "tv"}, {"place": "nowhere", "name": "Bad Name"}]}
        llm = scripted([json.dumps(plan), json.dumps({"parts": _parts(3)}), json.dumps({"parts": _parts(12)}),
                        json.dumps({"parts": _parts(2, 7)}), json.dumps({"parts": _parts(15, 7)})])
        log: list[str] = []
        auto.design_objects(path, llm, log)
        got = json.loads(path.read_text("utf-8"))
        parts = got["custom"]["molasses_tank"]["parts"]
        assert len(parts) == 27, log
        assert got["places"]["gate"]["objects"][0] == "molasses_tank" and "tv" in got["places"]["office"]["objects"]
        p = llm.prompts  # type: ignore[attr-defined]
        assert len(p) == 5 and "MUST see" in p[0] and "Step 1 of 2" in p[1] and "riveted brown steel" in p[1]
        assert "only 3 parts; the structure needs 10-18" in p[2]
        assert "Step 2 of 2" in p[3] and "Return ONLY the new parts" in p[3] and "only 2 new parts" in p[4]
        assert log[0] == "object plan: 1 to design (molasses_tank)", log
        assert "12 structure + 15 detail parts" in log[1], log
        brief.parse(got)  # the updated brief is valid
        # second film with the same object: the library answers, the model is only asked for the plan
        path.write_text(json.dumps(raw), "utf-8")
        llm2 = scripted([json.dumps(plan)])
        log2: list[str] = []
        auto.design_objects(path, llm2, log2)
        assert len(llm2.prompts) == 1 and "from the library (no model call)" in log2[1], log2  # type: ignore[attr-defined]
        assert len(json.loads(path.read_text("utf-8"))["custom"]["molasses_tank"]["parts"]) == 27
    finally:
        auto.OBJECT_LIBRARY = old


def test_hidden_detail_parts_are_found() -> None:
    # live run 2026-11-26: Gemini put 22 "foam" parts inside the wave's body; the frame showed a plain brown disc
    base = [{"shape": "box", "size": [4, 4, 4], "at": [0, 0, 0], "color": "#000000"},
            {"shape": "cylinder", "size": [2, 2, 6], "at": [5, 0, 1], "rot": [90, 0, 0], "color": "#000000"}]
    extra = [{"shape": "sphere", "size": [1, 1, 1], "at": [0, 0, 1], "color": "#ffffff"},      # inside the box
             {"shape": "box", "size": [1, 0.4, 1], "at": [0, -2.1, 1], "color": "#ffffff"},    # sticks out the front
             {"shape": "box", "size": [0.4, 0.4, 0.4], "at": [5, -3, 0.9], "color": "#ffffff"},  # inside the laid pipe
             {"shape": "box", "size": [0.4, 0.4, 0.4], "at": [5, 3, 0.9], "color": "#ffffff"}]   # behind its far end
    assert auto.hidden_parts(base, extra) == [0, 2]


def test_run_from_a_brief_without_a_model() -> None:
    res = auto.run(TMP / "r", brief_path=ROOT / "examples" / "briefs" / "comet.json", validate=studio._validate_gate,
                   page_fetch=lambda u: auto.facts.page_text(
                       "the entire fuselage was tested in a dedicated water tank. submerged in a special built water"
                       " tank. after 3,057 flight cycles. after 3057 flight cycles G-ALYU burst open. broke up in"
                       " mid-air while operating BOAC Flight 781. two of them broke apart in mid-air over the"
                       " Mediterranean"))
    assert res.ok and res.spec_path is not None and res.spec_path.is_file(), "\n".join(res.log)
    assert any(ln.startswith("FACT   PASS") for ln in res.log)
    bad = TMP / "bad.json"
    raw = _good_brief()
    raw["beats"][2]["text"] = " ".join(["word"] * 20)  # type: ignore[index]
    bad.write_text(json.dumps(raw), "utf-8")
    res = auto.run(TMP / "b", brief_path=bad, validate=studio._validate_gate, factcheck=False)
    assert not res.ok and any("20 words; one sentence of at most 17" in ln for ln in res.log), res.log


def test_llm_backends() -> None:
    for k in ("STICKSTUDIO_LLM_CMD", "STICKSTUDIO_LLM_URL"):
        os.environ.pop(k, None)
    try:
        auto.llm_from_env(None)
        raise AssertionError("expected AutoError")
    except auto.AutoError as exc:
        assert "--llm-cmd" in str(exc) and "STICKSTUDIO_LLM_URL" in str(exc)
    echo = auto.cmd_llm(f'"{sys.executable}" -c "import sys; print(sys.stdin.read().upper())"')
    assert echo("hello").strip() == "HELLO"
    fail = auto.cmd_llm(f'"{sys.executable}" -c "import sys; sys.exit(3)"')
    try:
        fail("x")
        raise AssertionError("expected AutoError")
    except auto.AutoError as exc:
        assert "exit 3" in str(exc)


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
