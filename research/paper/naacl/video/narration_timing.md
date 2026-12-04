| Start | Slide | Narration (also the on-screen caption) |
|---|---|---|
| 0:00.0 | 1 | Good morning everyone. I'm Harshul Jain, with Saurabh Yergattikar, Tanya Sah and Parv Khatri. |
| 0:06.2 | 1 | Jinx warns you when a new pull request repeats open work. |
| 0:10.7 | 2 | Coding agents now open hundreds of thousands of pull requests. Meet Bolt, Patch and Nova. |
| 0:17.3 | 3 | Bolt and Patch pick two differently worded issues that need the same change. |
| 0:21.2 | 3 | Neither checks what's open, so both open near-identical pull requests. |
| 0:25.6 | 3 | Nothing warns the maintainer, who reviews the same change twice. |
| 0:30.2 | 4 | Why don't today's tools catch this? |
| 0:32.2 | 4 | Link rules need both pull requests to cite the same issue. |
| 0:35.7 | 4 | Text bots raise false alarms on agent boilerplate. |
| 0:39.2 | 4 | LLM bots send your pull requests to a paid API, and research detectors like INTRUDE aren't packaged. |
| 0:46.2 | 5 | That's where Jinx comes in. |
| 0:47.9 | 5 | It strips agent boilerplate, compares text, code, links and timing with every open pull request, and explains each warning. |
| 0:55.5 | 5 | Even LLM judges didn't significantly beat it. |
| 0:59.7 | 6 | It runs at two checkpoints. Before: an agent runs precheck before coding or opening its pull request. |
| 1:05.9 | 6 | After: our GitHub Action comments on every new or updated pull request. |
| 1:11.4 | 7 | Setup takes three steps: pip install rd0-jinx, |
| 1:15.0 | 7 | add one workflow file, with no API key, |
| 1:17.6 | 7 | and one line in AGENTS.md. |
| 1:20.3 | 8 | Here's real output, on a training example. |
| 1:22.9 | 8 | Out of nineteen open pull requests, Jinx flags the duplicate, and says why. |
| 1:28.4 | 9 | Now back to our story: a branch with the same change, but no shared issue or link, so a link rule stays silent. |
| 1:34.6 | 9 | precheck still flags it, mostly from the code, and exits with code one, so the agent can stop. |
| 1:41.1 | 10 | Before any code, precheck has just a title. |
| 1:43.7 | 10 | Scores are low, so treat it as a reading list, with the right pull request on top. |
| 1:49.3 | 11 | On GitHub, the Action posts one comment. |
| 1:51.8 | 11 | It never runs the code or closes anything. The maintainer decides. |
| 1:57.3 | 12 | On 341 duplicates from eight large repositories, mostly human-written, |
| 2:02.2 | 12 | Jinx ranks the right one first 72 percent of the time, seven points above a link rule. |
| 2:07.4 | 12 | From the branch alone, precheck gets it first two times in three. |
| 2:11.3 | 12 | On small agent queues, the link rule is slightly ahead, with fewer false alarms. |
| 2:16.3 | 12 | By default, Jinx warns on 3 in 10 duplicates, and 1 in 200 other pull requests. No user study yet. |
| 2:24.7 | 13 | Stop reviewing the same change twice. Thank you. |
