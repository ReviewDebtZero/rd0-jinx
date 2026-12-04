# Jinx demo video: script (TTS voice-over and human presenter)

The final video uses Harshul's own recording (2:28; see `human/` and `narration_timing.md` for the cut and its timings). The table is the reading script; starts are from the earlier synthetic cut.
Spoken forms: `rd0-jinx` = "R D zero jinx", `AGENTS.md` = "agents dot M-D", `precheck` = "pre-check".
The narration and captions come from `segments()` in `build_video.py`. The demo is one live run on this repository; `live_demo/` holds what it produced and `live_demo/capture_live.sh` shows how.

| Slide | Start | On screen | Say |
|---|---|---|---|
| 1 | 0:00.0 | Title card: Jinx, the four authors, chips (GitHub Action, CLI, pip install rd0-jinx, MIT, no API key) | Good morning everyone. I'm Harshul Jain, and together with Saurabh Yergattikar, Tanya Sah and Parv Khatri, we would like to present Jinx, a tool that warns you when a new pull request duplicates one that's already open. |
| 2 | 0:11.6 | Cartoon: Bolt, Patch and Nova pick tasks from one busy repository | Why does this matter now? Coding agents open hundreds of thousands of pull requests, often doing the same work. Let's follow three: Bolt, Patch and Nova. |
| 3 | 0:20.4 | Cartoon: two near-identical open PRs, a puzzled maintainer, 8,000+ open PRs | Bolt and Patch pick two differently worded issues that need the same change. Neither checks what's already open, so both open nearly identical pull requests, and the maintainer reviews the same change twice. |
| 4 | 0:31.1 | Three numbers from 8 large open-source repos: 1,862 duplicate/superseded PRs; 49% flagged after a day; 1 in 5 after a week | And this happens a lot. In eight large open-source projects, like vLLM and PyTorch, maintainers closed over 1,800 pull requests as duplicates or superseded in eight months. In our sample of 341, half took more than a day to be flagged. |
| 5 | 0:45.8 | Why existing tools miss it: link rules, text bots, LLM bots, research detectors | So why don't today's tools catch this? Link rules need both pull requests to cite the same issue, text bots trip on agent boilerplate, and LLM bots send your code to a paid API. |
| 6 | 0:55.7 | Pipeline: strip boilerplate, then text, code, links and context signals, a 0-1 score, a comment with reasons | That's where Jinx comes in. It strips agent boilerplate, compares text, code, links and timing with every open pull request, and explains each warning. |
| 7 | 1:04.0 | Two checkpoints: `jinx precheck` before the PR is opened, the Jinx GitHub Action after | And it checks at two moments: an agent runs jinx precheck before it opens a pull request, and the Jinx GitHub Action checks every pull request after it's opened or updated. |
| 8 | 1:12.6 | Three setup steps, one at a time: pip install, workflow file, AGENTS.md line | Setup takes three steps: pip install rd0-jinx, one workflow file with no API key, and one line in AGENTS.md. |
| 9 | 1:20.0 | Live demo: issues [#49](https://github.com/ReviewDebtZero/rd0-jinx/issues/49) and [#50](https://github.com/ReviewDebtZero/rd0-jinx/issues/50) side by side; Bolt's PR [#51](https://github.com/ReviewDebtZero/rd0-jinx/pull/51) | Now let's see it live on our repository. These two real issues are worded differently, but need the same README fix. Bolt has already opened a pull request for the first. |
| 10 | 1:29.7 | Terminal on Patch's branch: real `jinx precheck` output (below), exit code 1 | Patch takes the second issue. Its change cites a different issue, so a link rule stays silent. But precheck flags Bolt's pull request at 0.88: same file, same lines, similar description. It exits with code one, so the agent can stop. |
| 11 | 1:43.6 | The real Jinx GitHub Action comment on Patch's PR [#52](https://github.com/ReviewDebtZero/rd0-jinx/pull/52) | If Patch opens the pull request anyway, the Jinx GitHub Action posts one comment pointing to Bolt's. It never runs the code or closes anything; the maintainer decides. |
| 12 | 1:52.6 | Results: 72% Recall@1, +7.3 over the link rule, 122 s on vLLM; precheck, default warning rates, AIDev, no user study | So, does it work? On 341 duplicates from eight large repositories, mostly human-written, Jinx ranks the right one first 72 percent of the time, seven points above a link rule. On small agent queues, the link rule is slightly ahead. By default, Jinx warns on 3 in 10 duplicates and 1 in 200 other pull requests. No user study yet. |
| 13 | 2:13.1 | Try Jinx: pip install, Action ref, repo link, MIT, Zenodo DOI | Jinx is free and open source. Let's stop reviewing the same change twice. Thank you. |

## The live demo

Issue [#49](https://github.com/ReviewDebtZero/rd0-jinx/issues/49) asks whether the Action uploads PR text or code; issue [#50](https://github.com/ReviewDebtZero/rd0-jinx/issues/50) asks which data leaves the GitHub runner. Both are fixed by the same Privacy section in `README.md`.
Bolt opened [#51](https://github.com/ReviewDebtZero/rd0-jinx/pull/51) ("Fixes #49"). Patch made the same change for #50 and, before opening a PR, ran:

```
$ jinx precheck --base origin/main --issue 50 --body "$DESC" --exit-code --top 2
Your change: checked 2 open PRs in 1096 ms. 1 likely duplicate(s) (score >= 0.50).
  DUPLICATE? #51  score 0.88  docs: add a Privacy section to the README
               - shares 1 of 1 changed files (README.md)
               - 100% of changed line ranges overlap
               - similar title/description after removing agent template text (0.48)
             #48  score 0.00  NAACL paper: larger-model result and two-checkpoint framing; presenter
               - weak match
exit code: 1
```

The slide shows the output up to the duplicate. Patch then opened [#52](https://github.com/ReviewDebtZero/rd0-jinx/pull/52) ("Fixes #50"), and the Jinx GitHub Action (`.github/workflows/jinx.yml`, `pull_request` trigger) posted
[this comment](https://github.com/ReviewDebtZero/rd0-jinx/pull/52#issuecomment-7408283478), scoring #51 at 1.00. The Action scores the opened PR, whose final description and author also match #51, so its score is higher than precheck's.
