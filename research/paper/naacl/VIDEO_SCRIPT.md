# NAACL 2027 demo video — detailed script (≤ 2:30)

Format: story-driven slides (`jinx_demo.pptx`, 8 slides, cartoon illustrations in
`assets/`) + terminal demo, narrated by the first author. Record at 1920×1080,
terminal font ≥ 20 pt. ACL 2025 demo chairs criticised silent and text-to-speech
videos — narrate in your own voice. Upload unlisted to YouTube; put the URL in the
OpenReview form and the repo README.

Story arc: three cartoon agents — Bolt, Patch and Nova — pick tasks from the same
repo. Bolt and Patch unknowingly take the same issue and open duplicate PRs.
Jinx catches the collision before the maintainer wastes review time.

Commands used in the demo (all real, v0.1.3):

```
pip install rd0-jinx
jinx check new_pr.json --open-queue open_prs.jsonl      # in packages/rd0-jinx/examples
jinx precheck --exit-code                               # on a branch, after coding
jinx precheck --no-diff --title "..." --issue 11        # before coding
jinx learn-templates --repos vllm-project/vllm sgl-project/sglang
```

| Time | Slide / screen | Narration |
|---|---|---|
| 0:00–0:15 | S1 title (agents at the issue board) | "Meet Bolt, Patch and Nova — coding agents about to pick their next task. This is the story of how a duplicate pull request almost cost a maintainer an afternoon, and the tool that caught it. It's called Jinx." |
| 0:15–0:35 | S2 three agents, one repo | "Each agent picks an issue card from a busy repository and starts coding. In a repo like vLLM, with over eight thousand open PRs, nobody is watching for overlap." |
| 0:35–0:55 | S3 the collision | "Bolt and Patch unknowingly take the same task. Two nearly identical PRs land in the queue — and the maintainer reviews both before noticing. Wasted time, and a confused merge order." |
| 0:55–1:10 | S4 why existing tools miss it | "Existing tools can't help: link rules only fire when two PRs share an issue link, and these were opened separately. LLM reviewers summarize code but aren't built to spot duplicates." |
| 1:10–1:25 | S5 Jinx to the rescue | "Jinx scores every open PR against the new one in a small logistic model — shared links and files, line-range overlap, similar text after stripping each agent's learned boilerplate. It lists only the reasons that raised the score." |
| 1:25–1:45 | S6 the catch, live (real comment) | "The GitHub Action is one workflow file; it never runs the PR's code. Here is the real comment it posted on a duplicate: score 1.00, naming the open PR, with its reasons. It never closes or blocks anything." |
| 1:45–2:10 | S7 commands + terminal | "And it can stop the duplicate before it's even written: `precheck` compares a task title and issue against the open queue before coding, and the branch diff after. It exits 1 on a likely duplicate, 2 on errors — so an error never looks like a hit. `check` ranks the queue; `learn-templates` learns boilerplate." |
| 2:10–2:30 | S8 results + try it | "On 341 real duplicates in eight large repos, the right PR ranks first 72% of the time — seven points above a link rule. Jinx is on PyPI and GitHub, MIT-licensed. No user study yet — try it and tell us what it misses." |
