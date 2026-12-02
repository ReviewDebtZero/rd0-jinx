"""Build the narrated NAACL demo video (jinx_demo_final.mp4).

Every terminal frame is the real output of rd0-jinx==0.1.3, captured when this script runs.
Narration is synthesised per sentence (edge-tts) so captions match the audio exactly;
replace the audio with a human voice-over by recording over the same captions.

    python -m venv venv && venv/bin/pip install rd0-jinx==0.1.3 edge-tts pillow
    venv/bin/python build_video.py --jinx venv/bin/jinx
"""

import argparse
import asyncio
import json
import os
import re
import shutil
import subprocess
import sys
import textwrap
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

HERE = Path(__file__).resolve().parent
NAACL = HERE.parent
EXAMPLES = NAACL.parents[2] / "packages/rd0-jinx/examples"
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
VOICE, RATE = "en-US-ChristopherNeural", "+16%"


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
    centered(d, W / 2, 470, "Duplicate-PR warnings for pull requests from coding agents", font(F, 48), TXT)
    chips = ["GitHub Action", "CLI", "pip install rd0-jinx", "MIT, no API key"]
    f = font(M, 34)
    ws = [d.textlength(c, font=f) + 60 for c in chips]
    x = W / 2 - (sum(ws) + 30 * (len(ws) - 1)) / 2
    for c, w in zip(chips, ws):
        box(d, [x, 600, x + w, 670], fill=(16, 40, 56), outline=TEAL, r=34)
        d.text((x + 30, 612), c, font=f, fill=TEAL)
        x += w + 30
    return im


def s_image(title, path, step):
    im = frame(title, step)
    paste_fit(im, path, (90, 180), W - 180, 650)
    return im


def s_existing():
    im = frame("Why existing tools miss it", "the gap")
    d = ImageDraw.Draw(im)
    rows = [
        ("Link rules", "fire only when both PRs cite the same issue"),
        ("Text-similarity bots", "fooled by boilerplate agents paste into every PR"),
        ("LLM reviewers", "need an API key; read one PR, not the whole queue"),
        ("Research detectors", "published in papers, not installable tools"),
    ]
    y = 200
    for a, b in rows:
        box(d, [90, y, W - 90, y + 135])
        d.text((130, y + 40), a, font=font(FB, 44), fill=TITLE)
        d.text((720, y + 44), b, font=font(F, 40), fill=TXT)
        d.text((W - 160, y + 30), "✗", font=font(FB, 60), fill=RED)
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
  pull_request_target:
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


def s_terminal(title, step, blocks):
    """blocks: list of (command, output_text)."""
    im = frame(title, step)
    d = ImageDraw.Draw(im)
    box(d, [90, 180, W - 90, 850], fill=(12, 14, 24), outline=(55, 60, 110), r=18)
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


def s_comment():
    im = frame("After: the comment on GitHub", "GitHub Action")
    paste_fit(im, NAACL / "fig_action_comment.png", (90, 230), W - 180, 520)
    return im


def s_results():
    im = frame("Does it work?", "results (paper, §5)")
    d = ImageDraw.Draw(im)
    cards = [
        ("72%", "right PR ranked first", "341 real duplicates,", "8 large repositories"),
        ("+7.3", "points over a", "shared-issue/link rule", ""),
        ("122 s", "for vLLM's 8,286", "open PRs", "(104 API calls)"),
    ]
    for i, (big, a, b, c) in enumerate(cards):
        x = 90 + i * 590
        box(d, [x, 200, x + 550, 640])
        centered(d, x + 275, 240, big, font(FB, 110), TEAL)
        for k, s in enumerate([a, b, c]):
            centered(d, x + 275, 420 + k * 55, s, font(F, 36), TXT)
    box(d, [90, 680, W - 90, 850], outline=(55, 60, 110))
    d.text((130, 705), "Cautious by default", font=font(FB, 40), fill=TITLE)
    d.text(
        (130, 770),
        "comments on 30% of duplicates and 1 of 200 non-duplicates · no user study yet",
        font=font(F, 34),
        fill=TXT,
    )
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
def sh(cmd, cwd):
    p = subprocess.run(cmd, check=False, cwd=cwd, shell=True, capture_output=True, text=True)
    return p.stdout + p.stderr, p.returncode


def make_demo_repo(work: Path) -> Path:
    """A branch that redoes huggingface/transformers#44110 (an open PR in the example queue)."""
    diff = (HERE / "pr44110.diff").read_text().splitlines()
    pre, ln = {}, None
    for l in diff:
        m = re.match(r"@@ -(\d+)", l)
        if m:
            ln = int(m.group(1))
            continue
        if ln is None or l.startswith(("diff ", "index ", "--- ", "+++ ", "+", "\\")):
            continue
        pre[ln] = l[1:]
        ln += 1
    repo, marker = work / "demo-repo", work / "demo-repo.generated"
    if repo.exists():
        if not marker.exists():
            sys.exit(f"{repo} exists and was not made by this script; remove it or pick another --work")
        shutil.rmtree(repo)
    marker.touch()
    f = repo / "src/transformers/models/tvp/modeling_tvp.py"
    f.parent.mkdir(parents=True)
    f.write_text("\n".join(pre.get(i, f"# line {i}") for i in range(1, max(pre) + 1)) + "\n")
    g = "git -c user.name=demo -c user.email=demo@example.com"
    for c in [
        "git init -q -b main",
        "git add -A",
        f"{g} commit -qm base",
        "git checkout -qb tvp-output-tracing",
        f"git apply {HERE / 'pr44110.diff'}",
        "git add -A",
        f"{g} commit -qm 'refactor(tvp): use capture_outputs for output tracing'",
    ]:
        subprocess.run(c, cwd=repo, shell=True, check=True)
    shutil.copy(EXAMPLES / "open_prs.jsonl", repo.parent / "open_prs.jsonl")
    return repo


def terminal_runs(jinx: str, work: Path):
    ex = str(EXAMPLES)
    out_check, _ = sh(f"{jinx} check new_pr.json --open-queue open_prs.jsonl --top 3", ex)
    repo = make_demo_repo(work)
    out_pre, rc = sh(f"{jinx} precheck --base main --open-queue ../open_prs.jsonl --exit-code --top 2", repo)
    out_task, rc2 = sh(
        f"{jinx} precheck --no-diff --title 'Refactor tvp to use capture_outputs' "
        f"--issue 43979 --open-queue ../open_prs.jsonl --top 3",
        repo,
    )
    log = {"check": out_check, "precheck": out_pre, "precheck_rc": rc, "task": out_task, "task_rc": rc2}
    (HERE / "terminal_output.json").write_text(json.dumps(log, indent=1))
    return log


# ---------- narration ----------
def segments(t):
    img = NAACL / "assets"
    pip = ("One: pip install rd0-jinx.", "One: pip install R D zero jinx.")
    agents = (
        "Three: one line in AGENTS.md tells agents to run precheck.",
        "Three: one line in agents dot M D tells agents to run pre-check.",
    )
    return [
        (s_title(), ["Jinx warns you when a new pull request repeats work that is already open."]),
        (
            s_image("The problem", img / "agents_pick_dark.png", "the story"),
            [
                "Coding agents now open pull requests on their own.",
                "Bolt, Patch and Nova each pick a task from the same busy repository.",
            ],
        ),
        (
            s_image("The collision", img / "duplicate_collision_dark.png", "the story"),
            [
                "Bolt and Patch pick the same task, and open near-identical pull requests.",
                "With eight thousand open pull requests, a maintainer reviews both before anyone notices.",
            ],
        ),
        (
            s_existing(),
            [
                "Existing tools miss this.",
                "Link rules need both pull requests to cite the same issue.",
                "Text-similarity bots are fooled by agent boilerplate.",
                "LLM reviewers need API keys, and research detectors are not installable.",
            ],
        ),
        (
            s_how(),
            [
                "Jinx asks one question: does this pull request duplicate one that is open right now?",
                "It strips agent boilerplate, then compares text, changed files and lines, issue links, and timing.",
                "A small model gives one score, and every warning says why.",
            ],
        ),
        (
            s_moments(),
            [
                "It runs at two checkpoints.",
                (
                    "Before: precheck, run by a developer or an agent before coding, or before opening the pull request.",
                    "Before: pre-check, run by a developer or an agent before coding, or before opening the pull request.",
                ),
                "After: the GitHub Action checks each new or updated pull request, and posts one comment.",
            ],
        ),
        (
            [s_setup(0), s_setup(1), s_setup(2), s_setup(3)],
            ["Setup takes three steps.", pip, "Two: add this workflow file. No API keys needed.", agents],
        ),
        (
            s_terminal(
                "Demo: jinx check",
                "after: a new PR",
                [("jinx check new_pr.json --open-queue open_prs.jsonl --top 3", t["check"])],
            ),
            [
                "jinx check compares a new pull request with nineteen open ones, in milliseconds.",
                "The real duplicate scores one point zero: a link, the same file, overlapping lines, and similar text.",
            ],
        ),
        (
            s_terminal(
                "Demo: jinx precheck --exit-code",
                "before: on a branch",
                [
                    ("git log --oneline -1\n# refactor(tvp): use capture_outputs for output tracing", ""),
                    ("jinx precheck --exit-code --top 2", t["precheck"] + f"exit code: {t['precheck_rc']}"),
                ],
            ),
            [
                "Now an agent codes the same change on a branch.",
                (
                    "precheck flags the open duplicate and exits with code one, so the agent stops.",
                    "Pre-check flags the open duplicate and exits with code one, so the agent stops.",
                ),
            ],
        ),
        (
            s_terminal(
                "Demo: precheck before coding",
                "before: just the task",
                [
                    (
                        "jinx precheck --no-diff --title 'Refactor tvp to use capture_outputs' --issue 43979 --top 3",
                        t["task"],
                    )
                ],
            ),
            [
                (
                    "Before any code exists, precheck uses just the title and issue: a short list of pull requests to look at first.",
                    "Before any code exists, pre-check uses just the title and issue: a short list of pull requests to look at first.",
                )
            ],
        ),
        (
            s_comment(),
            [
                "On GitHub, the Action posts one comment like this.",
                "It never runs the pull request's code, and never closes anything. A maintainer decides.",
            ],
        ),
        (
            s_results(),
            [
                "On 341 real duplicates in eight large repositories, Jinx ranks the right pull request first 72% of the time.",
                "By default it is cautious: it comments on fewer duplicates, but rarely on anything else.",
            ],
        ),
        (s_end(), ["Jinx is free and open source. Stop reviewing the same change twice."]),
    ]


async def tts(text, path):
    import edge_tts

    for _ in range(4):
        try:
            await edge_tts.Communicate(text, VOICE, rate=RATE).save(str(path))
            return
        except Exception:
            await asyncio.sleep(3)
    raise RuntimeError(f"TTS failed: {text}")


def dur(p):
    return float(
        subprocess.check_output(
            ["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(p)]
        )
    )


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--jinx", default="jinx")
    ap.add_argument("--work", default=str(Path.home() / "video_build/work"))
    ap.add_argument("--out", default=str(NAACL / "jinx_demo_final.mp4"))
    a = ap.parse_args()
    work = Path(a.work).expanduser().resolve()
    work.mkdir(parents=True, exist_ok=True)
    jinx = os.path.expanduser(a.jinx)
    jinx = str(Path(jinx).resolve()) if os.sep in jinx else jinx
    segs = segments(terminal_runs(jinx, work))
    clips, script, t = [], [], 0.0
    k = 0
    for si, (ims, sents) in enumerate(segs):
        ims = ims if isinstance(ims, list) else [ims] * len(sents)
        for im, s in zip(ims, sents):
            s, spoken = s if isinstance(s, tuple) else (s, s)
            mp3 = work / f"n{k:02d}.mp3"
            key = work / f"n{k:02d}.txt"
            if not (mp3.exists() and key.exists() and key.read_text() == VOICE + RATE + spoken):
                asyncio.run(tts(spoken, mp3))
                key.write_text(VOICE + RATE + spoken)
            d = dur(mp3) + (0.5 if s in (sents[-1], sents[-1][0]) else 0.2)
            png = work / f"f{k:02d}.png"
            caption(im, s).save(png)
            if k == 0:
                im.save(work / "thumb.png")
            clip = work / f"c{k:02d}.mp4"
            subprocess.run(
                [
                    "ffmpeg",
                    "-y",
                    "-v",
                    "error",
                    "-loop",
                    "1",
                    "-framerate",
                    "30",
                    "-i",
                    str(png),
                    "-i",
                    str(mp3),
                    "-af",
                    f"apad=whole_dur={d:.3f}",
                    "-t",
                    f"{d:.3f}",
                    "-c:v",
                    "libx264",
                    "-pix_fmt",
                    "yuv420p",
                    "-tune",
                    "stillimage",
                    "-c:a",
                    "aac",
                    "-ar",
                    "48000",
                    "-ac",
                    "2",
                    str(clip),
                ],
                check=True,
            )
            clips.append(clip)
            script.append(f"| {int(t // 60)}:{t % 60:04.1f} | {si + 1} | {s} |")
            t += d
            k += 1
    (work / "list.txt").write_text("".join(f"file '{c}'\n" for c in clips))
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
            str(work / "list.txt"),
            "-c",
            "copy",
            "-movflags",
            "+faststart",
            a.out,
        ],
        check=True,
    )
    (HERE / "narration_timing.md").write_text(
        "| Start | Slide | Narration (also the on-screen caption) |\n|---|---|---|\n"
        + "\n".join(script)
        + "\n"
    )
    print(f"{a.out}: {dur(a.out):.1f} s, {k} sentences")


if __name__ == "__main__":
    main()
