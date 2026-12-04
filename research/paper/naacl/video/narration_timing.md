| Start | Slide | Narration (also the on-screen caption) |
|---|---|---|
| 0:00.0 | 1 | Good morning everyone. I'm Harshul Jain, and with Saurabh Yergattikar, Tanya Sah and Parv Khatri, I'll show you Jinx: |
| 0:08.0 | 1 | a tool that warns you when a new pull request duplicates one that's already open. |
| 0:12.7 | 2 | Coding agents now open hundreds of thousands of pull requests. Meet Bolt, Patch and Nova. |
| 0:19.2 | 3 | Bolt and Patch pick two differently worded issues that need the same change. |
| 0:23.1 | 3 | Neither checks what's open, so both open near-identical pull requests. |
| 0:27.5 | 3 | Nothing warns the maintainer, who reviews the same change twice. |
| 0:32.0 | 4 | Why don't today's tools catch this? |
| 0:34.0 | 4 | Link rules need both pull requests to cite the same issue. |
| 0:37.5 | 4 | Text bots raise false alarms on agent boilerplate. |
| 0:41.0 | 4 | LLM bots send pull requests to a paid API, and research detectors like INTRUDE aren't packaged. |
| 0:48.0 | 5 | That's where Jinx comes in. |
| 0:49.7 | 5 | It strips agent boilerplate, compares text, code, links and timing with every open pull request, and explains each warning. |
| 0:57.4 | 5 | Even LLM judges didn't significantly beat it. |
| 1:01.5 | 6 | It runs at two checkpoints. Before: an agent runs precheck before coding or opening its pull request. |
| 1:07.7 | 6 | After: our GitHub Action comments on every new or updated pull request. |
| 1:13.1 | 7 | Setup takes three steps: pip install rd0-jinx, |
| 1:16.7 | 7 | add one workflow file, with no API key, |
| 1:19.3 | 7 | and one line in AGENTS.md. |
| 1:22.0 | 8 | Here's real output, on a training example. |
| 1:24.5 | 8 | Among nineteen open pull requests, Jinx flags the duplicate and says why. |
| 1:29.9 | 9 | Back to our story: a branch with the same change, but no shared issue or link, so a link rule stays silent. |
| 1:36.0 | 9 | precheck still flags it from the code, and exits with code one, so the agent can stop. |
| 1:42.1 | 10 | Before any code, precheck has just a title. |
| 1:44.7 | 10 | Scores are low, so treat it as a reading list, with the right pull request on top. |
| 1:50.2 | 11 | On GitHub, the Action posts one comment. |
| 1:52.7 | 11 | It never runs the code or closes anything. The maintainer decides. |
| 1:58.2 | 12 | On 341 duplicates from eight large repositories, mostly human-written, |
| 2:03.1 | 12 | Jinx ranks the right one first 72 percent of the time, seven points above a link rule. |
| 2:08.3 | 12 | From the branch alone, precheck gets it first two times in three. |
| 2:12.2 | 12 | On small agent queues, the link rule is slightly ahead, with fewer false alarms. |
| 2:17.2 | 12 | By default, Jinx warns on 3 in 10 duplicates, and 1 in 200 other pull requests. No user study yet. |
| 2:25.6 | 13 | Stop reviewing the same change twice. Thank you. |
