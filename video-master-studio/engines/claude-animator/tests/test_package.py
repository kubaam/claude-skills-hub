"""Shorts upload package: title rules, slots, description, frame scoring, cover images, CLI.

Run: python -X utf8 tests/test_package.py
"""

from __future__ import annotations

import json
import re
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

import numpy as np  # noqa: E402
from PIL import Image, ImageDraw  # noqa: E402

from stickstudio.captions import Caption, burn  # noqa: E402
from stickstudio.package import (COVER, THUMB, PackageError, _past, caption_flags, cover_text,  # noqa: E402
                                 description, find_heads, hashtags, make_package, sample_frames, slots,
                                 title_problems, titles)
from stickstudio.spec import load, read  # noqa: E402

OUT = Path(__file__).resolve().parent / "_out" / "package"
DEMO = ROOT / "examples" / "demo-short.json"
CLI = [sys.executable, "-X", "utf8", str(ROOT / "scripts" / "studio.py")]
W, H = 1080, 1920


def _demo() -> tuple[object, object]:
    film = load(DEMO)
    return film, slots(film, read(DEMO))


def test_past_tense() -> None:
    cases = {"sinks": "sank", "pumps": "pumped", "carries": "carried", "inflates": "inflated", "watches": "watched",
             "puts": "put", "bends": "bent", "paints": "painted"}
    for verb, past in cases.items():
        assert _past(verb) == past, (verb, _past(verb))


def test_title_problems_rules() -> None:
    hook = "An engineer sinks a whole airliner in a tank and pumps it 3,057 times."
    assert title_problems("Why Plane Windows Are Round", hook) == []
    assert title_problems("How Plane Windows Actually Work", hook)  # banned flop phrase
    assert title_problems("The Science Behind Plane Windows", hook)
    assert title_problems("Plane Windows Explained", hook)
    assert title_problems("Round Windows", hook)  # 2 words
    assert title_problems("Why Every Single Plane Window Today Is Round", hook)  # 8 words
    assert title_problems("Why Plane Windows Are Round \U0001F633", hook)  # emoji not asked for
    assert title_problems("Why Plane Windows Are Round \U0001F633", hook, emoji_ok=True) == []
    assert title_problems("Why Plane \U0001F633 Windows Are Round", hook, emoji_ok=True)  # only trailing
    assert title_problems("The Engineer Who Broke a Plane", hook)  # repeats the hook's role
    assert title_problems("The Airliner Nobody Noticed", hook, nouns={"airliner"}) == []  # the object noun may repeat
    assert title_problems("The Plane Window That Changed Every Single Airliner Ever", hook)  # > 7 words
    assert title_problems("A" * 30 + " Window " + "B" * 20, hook)  # > 50 chars


def test_slots_from_demo() -> None:
    _, s = _demo()
    assert s.hook.startswith("An engineer sinks")
    assert s.hook_objects == ("airliner", "tank", "balloon")  # "sinks" after the role is a verb, not a sink
    assert s.place == "tank" and s.every == "plane window" and s.small == "point"
    assert s.verb is None and s.number is None  # the hook family needs no number (numbers live in the ladder)
    assert s.role == "engineer" and s.mocked and s.reveal and s.reveal.startswith("You see, sharp")
    assert s.keywords == ("square", "round")
    assert cover_text(s) == "SQUARE VS ROUND"


def test_titles_obey_rules() -> None:
    film, s = _demo()
    ts = titles(film, s)
    assert len(ts) == 5 and len({t.lower() for t in ts}) == 5, ts
    assert ts[0] == "Why Plane Windows Are Round"  # the author's title leads when it passes
    nouns = set(s.objects) | {w for o in s.objects for w in o.split()}
    for t in ts:
        assert 3 <= len(t.split()) <= 7 and len(t) <= 50, t
        assert title_problems(t, s.hook, nouns) == [], (t, title_problems(t, s.hook, nouns))
        low = t.lower()
        assert "actually works" not in low and "science behind" not in low and "explained" not in low, t
        assert all(ord(ch) < 0x2100 for ch in t), t
        assert all(w[0].isupper() or w[0].isdigit() or (i and w in ("a", "an", "the", "of", "in", "to", "at"))
                   for i, w in enumerate(t.split())), t  # Title Case, small words lower inside
    zack = titles(film, s, "zack")
    assert [z.rsplit(" ", 1)[0] for z in zack] == ts
    assert all(title_problems(z, s.hook, nouns, emoji_ok=True) == [] for z in zack)
    try:
        titles(film, s, "clickbait")
        raise AssertionError("unknown style accepted")
    except PackageError:
        pass
    assert titles(film, s) == ts  # deterministic


def test_titles_for_every_example() -> None:
    for spec in sorted((ROOT / "examples").glob("*.json")):
        film = load(spec)
        s = slots(film, read(spec))
        ts = titles(film, s)
        assert len(ts) == 5, (spec.name, ts)


def test_description_and_hashtags() -> None:
    _, s = _demo()
    tags = hashtags(s)
    assert len(tags) == 3 and tags[0] == "#shorts" and all(t.startswith("#") and " " not in t for t in tags), tags
    text = description(s, tags, "Comet 1 inquiry, 1954")
    body, source, tag_line = text.split("\n\n")
    sentences = [x for x in body.replace("?", ".").replace("!", ".").split(". ") if x.strip()]
    assert 2 <= len(sentences) <= 3, sentences
    assert "3,057" in body and "You see" not in body and body.startswith("An engineer")
    assert "Sharp corners pile all the stress" in body  # the true mechanism, stated plainly
    assert source == "Source: Comet 1 inquiry, 1954" and tag_line == " ".join(tags)
    assert not re.search(r"\d:\d\d", text)  # chapter-free: no 0:00 timestamps


# ---------------------------------------------------------------- synthetic video
def _background() -> Image.Image:
    yy = np.linspace(0, 1, H)[:, None, None]
    sky = (np.array([62, 127, 210]) * (1 - yy) + np.array([184, 208, 236]) * yy)
    img = np.broadcast_to(sky, (H, W, 3)).astype(np.uint8).copy()
    img[int(0.62 * H):] = (196, 178, 150)  # ground
    out = Image.fromarray(img, "RGB")
    d = ImageDraw.Draw(out)
    d.rectangle((640, 520, 1000, 1180), fill=(232, 214, 180), outline=(11, 10, 12), width=4)  # a building
    for y in range(560, 1150, 90):
        for x in range(670, 980, 80):
            d.rectangle((x, y, x + 40, y + 50), fill=(98, 126, 160))
    d.ellipse((80, 260, 420, 420), fill=(250, 250, 248))  # a cloud: white and round but no eyes
    return out


def _with_head(img: Image.Image, cx: int, cy: int, r: int) -> Image.Image:
    out = img.copy()
    d = ImageDraw.Draw(out)
    d.line((cx, cy + r, cx, cy + 3 * r), fill=(32, 22, 40), width=14)  # stick body
    d.ellipse((cx - r, cy - int(r * 1.05), cx + r, cy + int(r * 1.05)), fill=(240, 240, 238), outline=(32, 22, 40),
              width=10)
    for ex in (cx - r // 3, cx + r // 3):
        d.ellipse((ex - r // 9, cy - r // 6, ex + r // 9, cy + r // 6), fill=(20, 16, 24))
    d.arc((cx - r // 3, cy + r // 4, cx + r // 3, cy + r // 2), 0, 180, fill=(20, 16, 24), width=8)
    return out


def _synthetic_video() -> Path:
    """3 segments of 1.5 s: flat lavfi colour, a captioned frame, then a clean frame with a big cartoon head."""
    OUT.mkdir(parents=True, exist_ok=True)
    bg = _background()
    captioned = burn(_with_head(bg, 300, 1300, 120), [Caption("airliner", 0, 1)], 0.5)
    head = _with_head(bg, 360, 640, 170)  # near the upper-left thirds point
    captioned.save(OUT / "seg_caption.png")
    head.save(OUT / "seg_head.png")
    mp4 = OUT / "synthetic.mp4"
    cmd = ["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", f"color=c=0x808890:s={W}x{H}:r=30:d=1.5",
           "-loop", "1", "-framerate", "30", "-t", "1.5", "-i", str(OUT / "seg_caption.png"),
           "-loop", "1", "-framerate", "30", "-t", "1.5", "-i", str(OUT / "seg_head.png"),
           "-filter_complex", ("[0:v]format=yuv420p,setsar=1[a];[1:v]format=yuv420p,setsar=1[b];"
                               "[2:v]format=yuv420p,setsar=1[c];[a][b][c]concat=n=3:v=1:a=0[v]"),
           "-map", "[v]", "-c:v", "libx264", "-crf", "16", "-pix_fmt", "yuv420p", str(mp4)]
    r = subprocess.run(cmd, capture_output=True, text=True, timeout=180, check=False)
    assert r.returncode == 0, r.stderr[-600:]
    return mp4


def test_find_heads_rejects_clouds_and_signs() -> None:
    bg = _background()
    small = lambda im: np.asarray(im.resize((216, 384), Image.Resampling.BOX))  # noqa: E731
    assert find_heads(small(bg)) == []  # cloud (no eyes) and window grid (rectangular, many holes)
    heads = find_heads(small(_with_head(bg, 360, 640, 170)))
    assert len(heads) == 1, heads
    assert abs(heads[0].cx - 360 / W) < 0.04 and abs(heads[0].cy - 640 / H) < 0.04, heads


def test_package_with_synthetic_video() -> None:
    mp4 = _synthetic_video()
    times, frames = sample_frames(mp4)
    flags = caption_flags(mp4)
    assert len(flags) == len(times) == frames.shape[0] and frames.shape[1:] == (384, 216, 3)
    seg = [int(t // 1.5) for t in times]
    assert not any(f for f, s in zip(flags, seg) if s != 1), "caption seen outside the captioned segment"
    assert sum(f for f, s in zip(flags, seg) if s == 1) >= 0.8 * seg.count(1), "burned caption not detected"

    out = OUT / "pkg"
    path = make_package(DEMO, out, video=mp4)
    pkg = json.loads(path.read_text("utf-8"))
    for key in ("titles", "title", "description", "hashtags", "tags", "cover", "font", "video"):
        assert key in pkg, key
    assert pkg["chapters"] is None and len(pkg["titles"]) == 5 and pkg["title"] == pkg["titles"][0]
    assert pkg["font"] == {"name": "fredoka", "file": "Fredoka-Bold.ttf"}
    cover = pkg["cover"]
    assert 3.0 <= cover["time_s"] <= 4.5, cover  # the clean frame with the big head wins
    assert cover["parts"]["head"] > 0.5 and cover["parts"]["caption"] is False, cover
    assert 1 <= len(cover["overlay"].split()) <= 4
    sizes = {"cover_1080x1920": COVER, "thumb_1280x720": THUMB}
    for name, file in cover["files"].items():
        img = Image.open(out / file)
        assert img.size == sizes[name] and img.mode == "RGB", (name, img.size)
        a = np.asarray(img).astype(int)
        assert (np.abs(a - [0xFF, 0xD4, 0x3B]).max(axis=2) < 16).sum() > 2000, name  # highlighted overlay word
        assert ((a.min(axis=2) > 245).sum() > 2000), name  # white overlay word
    # deterministic: same inputs -> same bytes
    first = {f: (out / f).read_bytes() for f in ("package.json", *cover["files"].values())}
    make_package(DEMO, out, video=mp4)
    assert all((out / f).read_bytes() == b for f, b in first.items())


def test_package_text_only_and_overrides() -> None:
    out = OUT / "text_only"
    pkg = json.loads(make_package(DEMO, out, style="zack", overlay="Round wins").read_text("utf-8"))
    assert pkg["cover"]["files"] is None and pkg["cover"]["overlay"] == "Round wins"
    assert not (out / "cover_1080x1920.png").exists()  # no video, no images
    assert all(t[-1] in "\U0001F633\U0001F92F\U0001F631" for t in pkg["titles"])  # zack: one trailing emoji
    for bad in ({"overlay": "one two three four five"}, {"video": OUT / "missing.mp4"}, {"font": "comic"}):
        try:
            make_package(DEMO, out, **bad)  # type: ignore[arg-type]
            raise AssertionError(f"accepted {bad}")
        except (PackageError, ValueError):
            pass


def test_cli_package() -> None:
    r = subprocess.run([*CLI, "package", str(DEMO), str(OUT / "cli")], capture_output=True, text=True,
                       encoding="utf-8", timeout=300, check=False)
    assert r.returncode == 0, r.stderr
    assert "Why Plane Windows Are Round" in r.stdout and "package:" in r.stdout and "skipped" in r.stdout
    json.loads((OUT / "cli" / "package.json").read_text("utf-8"))
    r = subprocess.run([*CLI, "package", str(DEMO), str(OUT / "cli"), "--font", "comic"], capture_output=True,
                       text=True, encoding="utf-8", timeout=300, check=False)
    assert r.returncode == 1 and "unknown caption font" in r.stderr, r.stderr


if __name__ == "__main__":
    n = 0
    for k, fn in list(globals().items()):
        if k.startswith("test_") and callable(fn):
            fn()
            n += 1
            print("ok", k)
    print(f"{n} tests passed")
