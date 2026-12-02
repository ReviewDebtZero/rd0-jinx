# NAACL 2027 demo video — final cut

**Final video:** `jinx_demo_final.mp4` (2:28, 1920×1080, narrated, captions burned in). Built by
`video/build_video.py`; every terminal frame is the real output of `rd0-jinx==0.1.3`
(`video/terminal_output.json`). The `precheck --exit-code` demo runs on a local branch that redoes
huggingface/transformers#44110 (`video/pr44110.diff`) against the example open-PR queue.

The narration is a synthetic voice (edge-tts, en-US-ChristopherNeural). To use your own voice, read
`video/narration_timing.md` — each line is shown as the on-screen caption at the listed time — and
replace the audio track.

Order: problem (story) → why existing tools miss it → how Jinx works → two checkpoints
(before: `precheck`; after: GitHub Action / `check`) → setup in three steps → live demo of
`check`, `precheck --exit-code`, `precheck --no-diff` → the real Action comment → results → try it.

---

# Earlier silent cut (superseded)

# NAACL 2027 demo video — detailed script (2:23, under the 2:30 cap)

Format: story-driven slides (`jinx_demo.pptx`, 8 slides, dark-indigo rd0 theme,
cartoon illustrations in `assets/`) + terminal demo, narrated by the first author.
The silent cut is `jinx_demo_v013_silent.mp4` — its timing below matches the frames
exactly, so narrate over it in your own voice (ACL 2025 chairs criticised silent
and TTS videos). Upload unlisted to YouTube; put the URL in OpenReview + README.

Structure the video follows: story → what exists today → where Jinx fits →
the command set + Action → live demo of commands → results.

Commands shown (all real, v0.1.3):

```
pip install rd0-jinx
jinx check new_pr.json --open-queue open_prs.jsonl      # in packages/rd0-jinx/examples
jinx precheck --exit-code                               # on a branch, after coding
jinx precheck --no-diff --title "..." --issue 11        # before coding
jinx learn-templates corpus.jsonl -o templates.json
```

| Time | Frame / slide | Narration |
|---|---|---|
| 0:00–0:12 | s1 title | "Meet Bolt, Patch and Nova — coding agents about to pick their next task. This is how a duplicate pull request almost cost a maintainer an afternoon, and the tool that caught it. It's called Jinx." |
| 0:12–0:27 | s2 three agents, one repo | "Each agent picks an issue card from a busy repository and starts coding. In a repo like vLLM, with over eight thousand open PRs, nobody is watching for overlap." |
| 0:27–0:42 | s3 the collision | "Bolt and Patch unknowingly take the same task. Two nearly identical PRs land in the queue — and the maintainer reviews both before noticing. Wasted time, and a confused merge order." |
| 0:42–0:59 | s4 what exists today | "What exists today: link rules, which only fire when two PRs share an issue link; research detectors like DupHunter, which aren't installable or aimed at agent PRs; LLM reviewers that summarize a diff but never rank the queue; and maintainer memory — which is how it actually gets caught today." |
| 0:59–1:14 | s5 where Jinx fits | "Jinx fills that gap with one goal: is this PR a duplicate of an open one? A small logistic model over shared links, files, line overlap and text — after stripping each agent's learned boilerplate — and it lists only the reasons that raised the score." |
| 1:14–1:28 | s6 the command set | "It's one pip install. `check` ranks the open queue. `precheck` runs the same check before a PR exists. `learn-templates` learns agent boilerplate. And the GitHub Action comments on opened, reopened and synchronize — one workflow file, no keys." |
| 1:28–1:43 | s7 the catch, live | "Here is the real comment it posted on a duplicate: score 1.00, naming the open PR, with its reasons. It reads metadata and diffs through the API, never runs the PR's code, and never closes or blocks anything." |
| 1:43–1:56 | t1 install + check | "Install, then `jinx check` ranks the queue: the true open PR scores 1.00 — shared link, same file, every changed line overlapping, similar description." |
| 1:56–2:08 | t2 precheck + learn-templates | "`precheck` stops the duplicate earlier: on a branch after coding, or with just the task title and issue before it. Exit code 1 means likely duplicate, 2 means error — so an error never looks like a hit. `learn-templates` learns each agent's boilerplate." |
| 2:08–2:23 | s9 results + try it | "On 341 real duplicates in eight large repos, the right PR ranks first 72% of the time — seven points above a link rule. Jinx is on PyPI and GitHub, MIT-licensed. No user study yet — try it and tell us what it misses." |
