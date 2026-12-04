"""Build the narrated NAACL demo video (jinx_demo_final.mp4).

Every terminal frame is the real output of rd0-jinx==0.1.3, captured when this script runs.
Each slide is narrated as one paragraph by a local TTS model (tts_kokoro.py, Kokoro-82M);
its word timestamps place the captions. Record a human voice-over over the same captions to replace it.

    python -m venv venv && venv/bin/pip install rd0-jinx==0.1.3 pillow
    python -m venv kvenv && kvenv/bin/pip install "kokoro>=0.9.4" soundfile
    venv/bin/python build_video.py --tts-python kvenv/bin/python
"""

import argparse
import hashlib
import json
import re
import subprocess
import tempfile
import textwrap
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

HERE = Path(__file__).resolve().parent
NAACL = HERE.parent
W, H = 1920, 1080
BG0, BG1, DOT = (11, 16, 35), (21, 26, 61), (42, 49, 104)
TITLE, TEAL, INDIGO, TXT, MUTED, RED = (
    (156, 196, 255),
    (45, 212, 191),
    (99, 102, 241),
    (226, 232, 240),
    (100, 116, 139),
    (248, 113, 113),
)
F = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"
FB = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
M = "/usr/share/fonts/truetype/jetbrains-mono/JetBrainsMono-Regular.ttf"
MB = "/usr/share/fonts/truetype/jetbrains-mono/JetBrainsMono-Bold.ttf"
font = ImageFont.truetype


def bg():
    im = Image.new("RGB", (W, H))
    d = ImageDraw.Draw(im)
    for y in range(H):
        t = y / H
        d.line([(0, y), (W, y)], fill=tuple(int(a + (b - a) * t) for a, b in zip(BG0, BG1)))
    for x in range(16, W, 40):
        for y in range(16, H, 40):
            d.ellipse([x - 1, y - 1, x + 1, y + 1], fill=DOT)
    return im


def frame(title=None, step=""):
    im = bg()
    d = ImageDraw.Draw(im)
    if title:
        f = font(FB, 62)
        d.text((90, 60), title, font=f, fill=TITLE)
        w = d.textlength(title, font=f)
        d.line([(90, 148), (90 + w, 148)], fill=INDIGO, width=4)
    d.text((90, H - 44), "rd0 — review debt, to zero", font=font(M, 22), fill=MUTED)
    if step:
        f = font(M, 22)
        d.text((W - 90 - d.textlength(step, font=f), H - 44), step, font=f, fill=MUTED)
    return im


def box(d, xy, fill=(24, 30, 72), outline=INDIGO, r=22, width=3):
    d.rounded_rectangle(xy, r, fill=fill, outline=outline, width=width)


def centered(d, cx, y, s, f, fill):
    d.text((cx - d.textlength(s, font=f) / 2, y), s, font=f, fill=fill)


def paste_fit(im, path, xy, maxw, maxh, border=True):
    p = Image.open(path).convert("RGB")
    k = min(maxw / p.width, maxh / p.height)
    p = p.resize((int(p.width * k), int(p.height * k)), Image.LANCZOS)
    x, y = xy[0] + (maxw - p.width) // 2, xy[1] + (maxh - p.height) // 2
    if border:
        ImageDraw.Draw(im).rounded_rectangle(
            [x - 6, y - 6, x + p.width + 6, y + p.height + 6], 14, outline=INDIGO, width=3
        )
    im.paste(p, (x, y))
    return x, y, p.width, p.height


# ---------- slides ----------
def s_title():
    im = frame()
    d = ImageDraw.Draw(im)
    centered(d, W / 2, 250, "Jinx", font(FB, 170), TITLE)
    centered(d, W / 2, 450, "Duplicate-PR warnings for pull requests from coding agents", font(F, 48), TXT)
    authors = "Harshul Jain · Saurabh Yergattikar · Tanya Sah · Parv Khatri"
    centered(d, W / 2, 530, authors, font(F, 36), MUTED)
    chips = ["GitHub Action", "CLI", "pip install rd0-jinx", "MIT, no API key"]
    f = font(M, 34)
    ws = [d.textlength(c, font=f) + 60 for c in chips]
    x = W / 2 - (sum(ws) + 30 * (len(ws) - 1)) / 2
    for c, w in zip(chips, ws):
        box(d, [x, 640, x + w, 710], fill=(16, 40, 56), outline=TEAL, r=34)
        d.text((x + 30, 652), c, font=f, fill=TEAL)
        x += w + 30
    return im


def collision_art(path):
    """The cartoon's counter reads 8,241; the paper's largest queue is vLLM's 8,286, so say 8,000+."""
    im = Image.open(path).convert("RGB")
    d = ImageDraw.Draw(im)
    d.rectangle([505, 775, 1040, 860], fill=(13, 19, 46))
    d.text((520, 782), "8,000+ open PRs", font=font(M, 62), fill=(226, 232, 240))
    out = Path(tempfile.gettempdir()) / "jinx_collision_8000.png"
    im.save(out)
    return out


def s_image(title, path, step):
    im = frame(title, step)
    paste_fit(im, path, (90, 180), W - 180, 650)
    return im


def s_existing():
    im = frame("Why existing tools miss it", "the gap")
    d = ImageDraw.Draw(im)
    rows = [
        ("Link rules", "work only when both PRs cite the same issue", "~"),
        ("Text-similarity bots", "more false alarms: agent boilerplate looks alike", "✗"),
        ("LLM bots", "send PR content to a paid API", "✗"),
        ("Research detectors", "INTRUDE, DupHunter: papers, not packaged tools", "✗"),
    ]
    y = 200
    for a, b, mark in rows:
        box(d, [90, y, W - 90, y + 135])
        d.text((130, y + 40), a, font=font(FB, 44), fill=TITLE)
        d.text((720, y + 44), b, font=font(F, 40), fill=TXT)
        d.text((W - 160, y + 30), mark, font=font(FB, 60), fill=(252, 211, 77) if mark == "~" else RED)
        y += 160
    return im


def s_how():
    im = frame("How Jinx works", "the idea")
    d = ImageDraw.Draw(im)
    box(d, [90, 300, 400, 620])
    centered(d, 245, 360, "New PR", font(FB, 42), TITLE)
    centered(d, 245, 430, "+", font(FB, 42), TXT)
    centered(d, 245, 500, "every open PR", font(F, 34), TXT)
    box(d, [460, 380, 720, 540], outline=TEAL)
    centered(d, 590, 410, "strip agent", font(F, 32), TEAL)
    centered(d, 590, 455, "boilerplate", font(F, 32), TEAL)
    sig = [
        ("Text", "title + description"),
        ("Code", "same files and lines"),
        ("Links", "same issue, #mentions"),
        ("Context", "author, timing"),
    ]
    for i, (a, b) in enumerate(sig):
        y = 200 + i * 160
        box(d, [790, y, 1240, y + 135])
        d.text((820, y + 18), a, font=font(FB, 40), fill=TITLE)
        d.text((820, y + 78), b, font=font(F, 30), fill=TXT)
    box(d, [1310, 330, 1530, 590], outline=TEAL)
    centered(d, 1420, 380, "score", font(FB, 40), TEAL)
    centered(d, 1420, 450, "0 – 1", font(M, 44), TXT)
    centered(d, 1420, 520, "logistic", font(F, 28), MUTED)
    box(d, [1590, 330, 1830, 590])
    centered(d, 1710, 380, "comment", font(FB, 38), TITLE)
    centered(d, 1710, 450, "with the", font(F, 30), TXT)
    centered(d, 1710, 495, "reasons", font(F, 30), TXT)
    for x0, x1, y in [(400, 460, 460), (720, 790, 460), (1240, 1310, 460), (1530, 1590, 460)]:
        d.line([(x0 + 4, y), (x1 - 8, y)], fill=TEAL, width=5)
        d.polygon([(x1 - 4, y), (x1 - 18, y - 10), (x1 - 18, y + 10)], fill=TEAL)
    return im


def s_moments():
    im = frame("Two checkpoints: before and after the PR", "where it runs")
    d = ImageDraw.Draw(im)
    steps = ["Pick a task", "Write code", "Open PR", "Review"]
    xs = [300, 760, 1240, 1640]
    d.line([(160, 330), (1790, 330)], fill=INDIGO, width=6)
    for x, st in zip(xs, steps):
        d.ellipse([x - 22, 308, x + 22, 352], fill=TITLE)
        centered(d, x, 220, st, font(FB, 38), TXT)
    d.line([(110, 385), (1000, 385)], fill=TEAL, width=6)
    d.line([(1060, 385), (1810, 385)], fill=TITLE, width=6)
    box(d, [110, 420, 1000, 800], outline=TEAL)
    d.text((150, 445), "BEFORE: jinx precheck", font=font(FB, 44), fill=TEAL)
    d.text((150, 535), '--no-diff --title "..." --issue N', font=font(M, 32), fill=TXT)
    d.text((150, 582), "before coding: open PRs to look at first", font=font(F, 30), fill=MUTED)
    d.text((150, 665), "--exit-code", font=font(M, 32), fill=TXT)
    d.text((150, 712), "after coding: exit 1 = likely duplicate, stop", font=font(F, 30), fill=MUTED)
    box(d, [1060, 420, 1810, 800])
    d.text((1100, 445), "AFTER: GitHub Action", font=font(FB, 44), fill=TITLE)
    d.text((1100, 535), "runs when a PR is opened or updated", font=font(F, 32), fill=TXT)
    d.text((1100, 595), "posts one comment naming likely", font=font(F, 32), fill=TXT)
    d.text((1100, 645), "duplicates, with the reasons", font=font(F, 32), fill=TXT)
    d.text((1100, 712), "jinx check does the same locally", font=font(F, 30), fill=MUTED)
    return im


WORKFLOW = """name: jinx
on:
  pull_request:
    types: [opened, reopened, synchronize]
permissions:
  contents: read
  pull-requests: write
  issues: write
jobs:
  check:
    runs-on: ubuntu-latest
    steps:
      - uses: ReviewDebtZero/rd0-jinx@v0.1.3"""


def s_setup(hi):
    im = frame("Set it up in three steps", "how to apply it")
    d = ImageDraw.Draw(im)
    items = [
        ("1", "Install the CLI", "pip install rd0-jinx"),
        ("2", "Add the workflow", ".github/workflows/jinx.yml"),
        ("3", "Tell agents in AGENTS.md", "run `jinx precheck --exit-code`"),
    ]
    for i, (n, a, b) in enumerate(items):
        y = 200 + i * 220
        on = i + 1 == hi or hi == 0
        box(d, [90, y, 860, y + 190], outline=TEAL if on else (55, 60, 110))
        d.ellipse([120, y + 50, 200, y + 130], fill=TEAL if on else MUTED)
        centered(d, 160, y + 62, n, font(FB, 46), BG0)
        d.text((230, y + 40), a, font=font(FB, 40), fill=TITLE if on else MUTED)
        d.text((230, y + 110), b, font=font(M, 30), fill=TXT if on else MUTED)
    box(d, [920, 200, W - 90, 860], fill=(13, 17, 30), outline=(55, 60, 110))
    if hi == 3:
        d.text((960, 230), "AGENTS.md", font=font(MB, 30), fill=MUTED)
        t = (
            "Before opening a PR, run\n`jinx precheck --exit-code`.\nIf it reports a likely duplicate,\n"
            "stop and comment on that PR\ninstead of opening a new one."
        )
        d.multiline_text((960, 300), t, font=font(M, 36), fill=TXT, spacing=18)
    elif hi == 1:
        d.text((960, 230), "terminal", font=font(MB, 30), fill=MUTED)
        d.text((960, 300), "$ pip install rd0-jinx", font=font(M, 38), fill=TEAL)
        d.text((960, 370), "$ jinx --help", font=font(M, 38), fill=TEAL)
        d.multiline_text(
            (960, 440),
            "  check            rank open PRs vs a new PR\n  precheck         before opening a PR\n  learn-templates  learn agent boilerplate",
            font=font(M, 30),
            fill=TXT,
            spacing=14,
        )
    else:
        d.text((960, 225), ".github/workflows/jinx.yml", font=font(MB, 30), fill=MUTED)
        d.multiline_text((960, 278), WORKFLOW, font=font(M, 29), fill=TXT, spacing=8)
        d.text((960, 812), "no API keys · never runs the PR's code", font=font(F, 28), fill=TEAL)
    return im


def s_terminal(title, step, blocks, note=None):
    """blocks: list of (command, output_text); note: tag shown at the terminal's top right."""
    im = frame(title, step)
    d = ImageDraw.Draw(im)
    box(d, [90, 180, W - 90, 850], fill=(12, 14, 24), outline=(55, 60, 110), r=18)
    if note:
        f = font(FB, 28)
        x1 = W - 120
        x0 = x1 - d.textlength(note, font=f) - 40
        box(d, [x0, 196, x1, 240], fill=(60, 48, 12), outline=(252, 211, 77), r=20, width=2)
        d.text((x0 + 20, 201), note, font=f, fill=(252, 211, 77))
    for i, c in enumerate([(255, 95, 87), (254, 188, 46), (40, 200, 64)]):
        d.ellipse([120 + i * 34, 202, 142 + i * 34, 224], fill=c)
    y, f = 250, font(M, 28)
    for cmd, out in blocks:
        for j, ln in enumerate(cmd.splitlines()):
            d.text((130, y), ("$ " if j == 0 else "  ") + ln, font=font(MB, 27), fill=TEAL)
            y += 38
        for ln in out.splitlines():
            col = TXT
            if "DUPLICATE?" in ln:
                col = (252, 211, 77)
            elif ln.strip().startswith("- "):
                col = (170, 180, 200)
            elif ln.startswith("exit code"):
                col = RED if ln.strip().endswith("1") else TEAL
            d.text((130, y), ln[:100], font=f, fill=col)
            y += 36
        y += 18
    return im


def s_stats():
    im = frame("How often does this happen?", "8 large open-source repos")
    d = ImageDraw.Draw(im)
    cards = [
        ("1,862", "PRs closed as duplicate", "or superseded", "Apr\u2013Nov 2026"),
        ("49%", "flagged more than", "a day later", "(341-pair sample)"),
        ("1 in 5", "flagged more than", "a week later", "(341-pair sample)"),
    ]
    for i, (big, a, b, c) in enumerate(cards):
        x = 90 + i * 590
        box(d, [x, 200, x + 550, 640])
        centered(d, x + 275, 235, big, font(FB, 110), TEAL)
        for k, s in enumerate([a, b, c]):
            centered(d, x + 275, 420 + k * 56, s, font(F if k < 2 else F, 36), TXT if k < 2 else MUTED)
    note = (
        "vLLM, SGLang, PyTorch, Next.js, VS Code, Home Assistant, Codex, n8n \u00b7 mostly human-written PRs"
    )
    centered(d, W / 2, 700, note, font(F, 32), MUTED)
    return im


def s_issues(L):
    im = frame("Live demo: two issues, one fix", "ReviewDebtZero/rd0-jinx")
    d = ImageDraw.Draw(im)
    for i, (who, key) in enumerate([("Bolt picks", "issue49"), ("Patch picks", "issue50")]):
        x = 90 + i * 885
        box(d, [x, 190, x + 855, 520])
        d.text((x + 40, 215), who, font=font(FB, 34), fill=MUTED)
        d.text((x + 40, 270), f"#{L[key]['number']}", font=font(FB, 60), fill=TEAL)
        for k, ln in enumerate(textwrap.wrap(L[key]["title"], 34)):
            d.text((x + 40, 360 + k * 56), ln, font=font(F, 42), fill=TITLE)
    box(d, [90, 560, W - 90, 840], outline=(55, 60, 110))
    centered(d, W / 2, 590, "Same fix: a Privacy section in README.md", font(FB, 44), TITLE)
    pr = L["pr51"]
    centered(d, W / 2, 680, f"Bolt has opened PR #{pr['number']}: {pr['title']}", font(F, 38), TXT)
    centered(d, W / 2, 750, "it says \u201cFixes #49\u201d; Patch's change will cite #50", font(F, 36), MUTED)
    return im


def s_comment():
    im = frame("After: the Jinx GitHub Action comments", "PR #52, opened by Patch")
    paste_fit(im, HERE / "live_demo/comment_pr52.png", (90, 220), W - 180, 540)
    d = ImageDraw.Draw(im)
    note = "Both demo PRs come from one account, so Jinx also notes \u201csame author\u201d"
    centered(d, W / 2, 790, note, font(F, 34), MUTED)
    return im


def s_results():
    im = frame("Does it work?", "results (paper, §5)")
    d = ImageDraw.Draw(im)
    cards = [
        ("72%", "right PR ranked first", "341 real duplicates,", "8 large repositories"),
        ("+7.3", "points over a", "shared-issue/link rule", "(mostly human PRs)"),
        ("122 s", "for vLLM's 8,286", "open PRs", "(104 API calls)"),
    ]
    for i, (big, a, b, c) in enumerate(cards):
        x = 90 + i * 590
        box(d, [x, 175, x + 550, 545])
        centered(d, x + 275, 200, big, font(FB, 100), TEAL)
        for k, s in enumerate([a, b, c]):
            centered(d, x + 275, 370 + k * 52, s, font(F, 34), TXT)
    box(d, [90, 565, W - 90, 845], outline=(55, 60, 110))
    lines = [
        ("Precheck, branch only", "right PR first 66% (link rule 48%)"),
        ("Cautious by default", "warns on 30% of duplicates, 1 of 200 others (skip-same-author on)"),
        ("Small agent queues", "AIDev: link rule 0.936 vs Jinx 0.917, fewer false alarms (1.2% vs 1.9%)"),
        ("Not yet done", "a user study"),
    ]
    for k, (a, b) in enumerate(lines):
        y = 585 + k * 62
        d.text((130, y), a, font=font(FB, 32), fill=TITLE)
        d.text((560, y), b, font=font(F, 32), fill=TXT)
    return im


def s_end():
    im = frame()
    d = ImageDraw.Draw(im)
    centered(d, W / 2, 200, "Try Jinx", font(FB, 110), TITLE)
    lines = [
        "$ pip install rd0-jinx",
        "uses: ReviewDebtZero/rd0-jinx@v0.1.3",
        "github.com/ReviewDebtZero/rd0-jinx",
    ]
    for i, s in enumerate(lines):
        centered(d, W / 2, 400 + i * 90, s, font(M, 50), TEAL if i < 2 else TXT)
    centered(d, W / 2, 700, "MIT license  ·  DOI 10.5281/zenodo.24715749", font(F, 38), MUTED)
    return im


def caption(im, text):
    im = im.copy()
    ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(ov)
    f = font(F, 38)
    lines = textwrap.wrap(text, 78)
    h = 30 + 52 * len(lines)
    y0 = H - 70 - h
    d.rounded_rectangle([140, y0, W - 140, y0 + h], 18, fill=(0, 0, 0, 200))
    for i, ln in enumerate(lines):
        d.text(
            (W / 2 - d.textlength(ln, font=f) / 2, y0 + 15 + 52 * i), ln, font=f, fill=(255, 255, 255, 255)
        )
    return Image.alpha_composite(im.convert("RGBA"), ov).convert("RGB")


# ---------- real terminal output ----------
def live_demo():
    """Output recorded live on ReviewDebtZero/rd0-jinx; see live_demo/capture_live.sh."""
    d = json.loads((HERE / "live_demo/live_demo.json").read_text())
    d["precheck"] = (HERE / "live_demo/precheck.txt").read_text()
    return d


# ---------- narration ----------
def segments(t):
    img = NAACL / "assets"
    pre = t["pr52"]

    def say(x):
        return (
            x,
            x.replace("precheck", "pre-check")
            .replace("rd0-jinx", "R D zero jinx")
            .replace("AGENTS.md", "agents dot M-D")
            .replace("1,800", "eighteen hundred")
            .replace("0.88", "zero point eight eight")
            .replace("Yergattikar", "Yer-gut-ee-kar")
            .replace("Khatri", "Khut-ree"),
        )

    return [
        (
            s_title(),
            [
                say(
                    "Good morning everyone. I'm Harshul Jain, and with Saurabh Yergattikar, Tanya Sah and Parv Khatri, we would like to present Jinx,"
                ),
                "a tool that warns you when a new pull request duplicates an open one.",
            ],
        ),
        (
            s_image("The problem", img / "agents_pick_dark.png", "the story"),
            [
                "Coding agents now open hundreds of thousands of pull requests, often doing the same work.",
                "Take Bolt, Patch and Nova.",
            ],
        ),
        (
            s_image("The collision", collision_art(img / "duplicate_collision_dark.png"), "the story"),
            [
                "Bolt and Patch pick differently worded issues that need the same change.",
                "Neither checks what's open, so the maintainer reviews the same change twice.",
            ],
        ),
        (
            s_stats(),
            [
                say(
                    "And this happens a lot. In eight large projects like vLLM and PyTorch, over 1,800 pull requests were closed as duplicates in eight months,"
                ),
                "and half took over a day to be flagged.",
            ],
        ),
        (
            s_existing(),
            [
                "So why don't today's tools catch this? Link rules need a shared issue,",
                "text bots trip on agent boilerplate, and LLM bots send your code to a paid API.",
            ],
        ),
        (
            s_how(),
            [
                "That's where Jinx comes in.",
                "It strips agent boilerplate, compares text, code and links with every open pull request, and explains each warning.",
            ],
        ),
        (
            s_moments(),
            [
                say("It checks twice: jinx precheck runs before an agent opens a pull request,"),
                "and the Jinx GitHub Action runs once it's opened or updated.",
            ],
        ),
        (
            [s_setup(1), s_setup(2), s_setup(3)],
            [
                say("Setup takes three steps: pip install rd0-jinx,"),
                "add one workflow file,",
                say("and one line in AGENTS.md."),
            ],
        ),
        (
            s_issues(t),
            [
                "Let's see it live: two issues, worded differently, needing the same fix,",
                "and Bolt has already opened a pull request for the first.",
            ],
        ),
        (
            s_terminal(
                "Live demo: jinx precheck on Patch's branch",
                "before: no PR yet",
                [
                    ("git log --oneline -1", f"{pre['sha']} {pre['title']}"),
                    (
                        'jinx precheck --base origin/main --issue 50 --body "$DESC"\n  --exit-code --top 2',
                        re.split(r"\n\s+#\d+\s+score", t["precheck"])[0].rstrip()
                        + f"\nexit code: {t['precheck_rc']}",
                    ),
                ],
                note="cites #50, not #49",
            ),
            [
                "Patch takes the second, so a link rule stays silent.",
                say(
                    "But precheck flags Bolt's pull request at 0.88, same file, same lines, similar description, and exits with code one."
                ),
            ],
        ),
        (
            s_comment(),
            [
                "If Patch opens it anyway, the Jinx GitHub Action comments, pointing to Bolt's.",
                "It never runs code or closes anything; the maintainer decides.",
            ],
        ),
        (
            s_results(),
            [
                "Does it work? On 341 mostly human-written duplicates from eight large repositories,",
                "Jinx ranks the right one first 72 percent of the time, ahead of a link rule.",
                "On small agent queues, the link rule is slightly ahead.",
                "By default, Jinx warns on 3 in 10 duplicates and 1 in 200 other pull requests. No user study yet.",
            ],
        ),
        (
            s_end(),
            ["Jinx is free and open source. Let's stop reviewing the same change twice. Thank you."],
        ),
    ]


def alnum(x):
    return len(re.sub(r"[^0-9A-Za-z]", "", x))


def piece_starts(pieces, words):
    """Caption k starts at the first spoken word after the letters of captions 0..k-1."""
    starts, acc, wi, tgt = [0.0], 0, 0, 0
    for p in pieces[:-1]:
        tgt += alnum(p)
        while wi < len(words) and acc < tgt:
            acc += alnum(words[wi][1])
            wi += 1
        starts.append(max(starts[-1], words[wi][0] - 0.05) if wi < len(words) else starts[-1])
    return starts


def dur(p):
    return float(
        subprocess.check_output(
            ["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(p)]
        )
    )


def build_with_voice(segs, vdir, work, out):
    v = json.loads((vdir / "voice_timing.json").read_text())
    assert len(v["slides"]) == len(segs), "voice_edit.json needs one entry per slide"
    starts = [p["start"] for pieces in v["slides"] for p in pieces] + [v["total"]]
    frames, script, k = [], [], 0
    for si, ((ims, _), pieces) in enumerate(zip(segs, v["slides"])):
        ims = ims if isinstance(ims, list) else [ims]
        for j, p in enumerate(pieces):
            png = work / f"v{k:02d}.png"
            caption(ims[min(j, len(ims) - 1)], p["text"]).save(png)
            d = starts[k + 1] - (0 if k == 0 else p["start"])
            frames.append((png, d))
            st = p["start"]
            script.append(f"| {int(st // 60)}:{st % 60:04.1f} | {si + 1} | {p['text']} |")
            k += 1
    (work / "vframes.txt").write_text(
        "ffconcat version 1.0\n"
        + "".join(f"file '{p}'\nduration {d:.3f}\n" for p, d in frames)
        + f"file '{frames[-1][0]}'\n"
    )
    cmd = ["ffmpeg", "-y", "-v", "error", "-f", "concat", "-safe", "0", "-i", str(work / "vframes.txt")]
    cmd += [
        "-i",
        str(next(f for f in (vdir / "voice.wav", vdir / "voice.m4a") if f.exists())),
        "-r",
        "30",
        "-c:v",
        "libx264",
        "-pix_fmt",
        "yuv420p",
        "-tune",
        "stillimage",
    ]
    cmd += [
        "-c:a",
        "aac",
        "-b:a",
        "192k",
        "-ar",
        "48000",
        "-ac",
        "2",
        "-t",
        f"{v['total']:.3f}",
        "-movflags",
        "+faststart",
        out,
    ]
    subprocess.run(cmd, check=True)
    (HERE / "narration_timing.md").write_text(
        "| Start | Slide | Narration (also the on-screen caption) |\n|---|---|---|\n"
        + "\n".join(script)
        + "\n"
    )
    print(f"{out}: {dur(out):.1f} s, {k} captions (presenter voice, tempo {v['tempo']:.3f})")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--tts-python", default=str(Path.home() / "video_build/kvenv/bin/python"))
    ap.add_argument("--work", default=str(Path.home() / "video_build/work"))
    ap.add_argument("--out", help="default: jinx_demo_final.mp4 (--voice), _muted (--pace-wpm), _tts (TTS)")
    ap.add_argument("--voice", help="dir with voice.wav + voice_timing.json from human/human_voice.py")
    ap.add_argument("--pace-wpm", type=float, help="silent read-along cut at this speaking rate, no TTS")
    a = ap.parse_args()
    suffix = "" if a.voice else "_muted" if a.pace_wpm else "_tts"
    a.out = a.out or str(NAACL / f"jinx_demo_final{suffix}.mp4")
    work = Path(a.work).expanduser().resolve()
    work.mkdir(parents=True, exist_ok=True)
    segs = segments(live_demo())
    if a.voice:
        return build_with_voice(segs, Path(a.voice).expanduser(), work, a.out)
    slides = []
    for si, (ims, sents) in enumerate(segs):
        ims = ims if isinstance(ims, list) else [ims] * len(sents)
        pairs = [s if isinstance(s, tuple) else (s, s) for s in sents]
        slides.append((ims, pairs, {"id": f"s{si:02d}", "text": " ".join(sp for _, sp in pairs)}))
    req = json.dumps([x[2] for x in slides], indent=1)
    tts = HERE / "tts_kokoro.py"
    key = hashlib.sha256((req + tts.read_text() + a.tts_python).encode()).hexdigest()
    stamp = work / "tts.done"
    if not a.pace_wpm and (not stamp.exists() or stamp.read_text() != key):
        stamp.unlink(missing_ok=True)
        (work / "slides.json").write_text(req)
        subprocess.run([a.tts_python, str(tts), str(work / "slides.json"), str(work)], check=True)
        stamp.write_text(key)
    frames, script, wavs, t, k = [], [], [], 0.0, 0
    for si, (ims, pairs, meta) in enumerate(slides):
        if a.pace_wpm:
            n = [len(c.split()) * 60 / a.pace_wpm for c, _ in pairs]
            total = sum(n) + 0.8
            starts = [sum(n[:j]) for j in range(len(n))] + [total]
            wav = work / f"{meta['id']}_silent.wav"
            subprocess.run(
                [
                    "ffmpeg",
                    "-y",
                    "-v",
                    "error",
                    "-f",
                    "lavfi",
                    "-i",
                    "anullsrc=r=24000:cl=mono",
                    "-t",
                    f"{total:.3f}",
                    str(wav),
                ],
                check=True,
            )
        else:
            wav = work / f"{meta['id']}.wav"
            total = dur(wav) + (0.6 if si == len(slides) - 1 else 0.15)
            words = json.loads((work / f"{meta['id']}.json").read_text())
            starts = piece_starts([sp for _, sp in pairs], words) + [total]
        for j, (im, (cap, _)) in enumerate(zip(ims, pairs)):
            png = work / f"f{k:02d}.png"
            caption(im, cap).save(png)
            if k == 0:
                im.save(work / "thumb.png")
            frames.append((png, starts[j + 1] - starts[j]))
            st = t + starts[j]
            script.append(f"| {int(st // 60)}:{st % 60:04.1f} | {si + 1} | {cap} |")
            k += 1
        wavs.append((wav, total))
        t += total
    (work / "frames.txt").write_text(
        "ffconcat version 1.0\n"
        + "".join(f"file '{p}'\nduration {d:.3f}\n" for p, d in frames)
        + f"file '{frames[-1][0]}'\n"
    )
    ins = sum([["-i", str(w)] for w, _ in wavs], [])
    pads = "".join(f"[{i}]apad=whole_dur={d:.3f}[a{i}];" for i, (_, d) in enumerate(wavs))
    cat = (
        "".join(f"[a{i}]" for i in range(len(wavs)))
        + f"concat=n={len(wavs)}:v=0:a=1,loudnorm=I=-16:TP=-1.5[a]"
    )
    subprocess.run(
        [
            "ffmpeg",
            "-y",
            "-v",
            "error",
            *ins,
            "-filter_complex",
            pads + cat,
            "-map",
            "[a]",
            "-ar",
            "48000",
            str(work / "voice.wav"),
        ],
        check=True,
    )
    subprocess.run(
        [
            "ffmpeg",
            "-y",
            "-v",
            "error",
            "-f",
            "concat",
            "-safe",
            "0",
            "-i",
            str(work / "frames.txt"),
            "-i",
            str(work / "voice.wav"),
            "-r",
            "30",
            "-c:v",
            "libx264",
            "-pix_fmt",
            "yuv420p",
            "-tune",
            "stillimage",
            "-c:a",
            "aac",
            "-b:a",
            "192k",
            "-ar",
            "48000",
            "-ac",
            "2",
            "-t",
            f"{t:.3f}",
            "-movflags",
            "+faststart",
            a.out,
        ],
        check=True,
    )
    if a.pace_wpm:
        print(f"{a.out}: {dur(a.out):.1f} s, {k} captions (silent, {a.pace_wpm:g} wpm)")
        return
    (HERE / "narration_timing.md").write_text(
        "| Start | Slide | Narration (also the on-screen caption) |\n|---|---|---|\n"
        + "\n".join(script)
        + "\n"
    )
    print(f"{a.out}: {dur(a.out):.1f} s, {k} captions")


if __name__ == "__main__":
    main()
