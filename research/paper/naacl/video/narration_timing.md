| Start | Slide | Narration (also the on-screen caption) |
|---|---|---|
| 0:00.0 | 1 | Good morning everyone. I'm Harshul Jain, with Saurabh Yergattikar, Tanya Sah and Parv Khatri. |
| 0:06.6 | 1 | Jinx warns you when a new pull request repeats open work. |
| 0:10.7 | 2 | Coding agents now open hundreds of thousands of pull requests. Meet Bolt, Patch and Nova. |
| 0:17.4 | 3 | Bolt and Patch pick the same task. Neither checks what is already open, so both open nearly identical pull requests. |
| 0:24.8 | 3 | Nothing warns the maintainer, and they review the same change twice. |
| 0:29.3 | 4 | Existing tools help only in narrow cases. |
| 0:32.7 | 4 | Link rules need both pull requests to cite the same issue. |
| 0:36.5 | 4 | Text bots raise false alarms on look-alike agent boilerplate. |
| 0:40.5 | 4 | LLM bots send code to a paid API. Research detectors like INTRUDE are not packaged. |
| 0:47.2 | 5 | Jinx compares a new pull request with every open one. |
| 0:50.7 | 5 | It strips agent boilerplate, scores text, code, links and timing, and lists the reasons for each warning. |
| 0:57.6 | 6 | It works at two checkpoints. |
| 1:00.1 | 6 | Before: an agent runs precheck before coding, or before opening a pull request. |
| 1:05.4 | 6 | After: our GitHub Action comments on each new or updated pull request. |
| 1:10.6 | 7 | Setup: pip install rd0-jinx, |
| 1:14.1 | 7 | add one workflow file, with no API key, |
| 1:17.8 | 7 | and one line in AGENTS.md, asking agents to run precheck. |
| 1:22.5 | 8 | Here is real output on a training example. |
| 1:25.5 | 8 | Of nineteen open pull requests, Jinx flags the duplicate, and says why. |
| 1:30.7 | 9 | Now a branch redoes that change, with no issue or link, so a link rule stays silent. |
| 1:36.1 | 9 | precheck still flags it from the code, and exits with code one, so the agent can stop. |
| 1:41.8 | 10 | Before any code, precheck has only a title. Scores are low, so read it as a short list: the right pull request is first. |
| 1:50.3 | 11 | On GitHub, the Action posts one comment. |
| 1:53.6 | 11 | It never runs the pull request's code and never closes anything. The maintainer decides. |
| 1:59.9 | 12 | On 341 duplicates in eight large repositories, mostly human, Jinx ranks the right one first 72 percent of the time, seven points above a link rule. |
| 2:09.4 | 12 | On small agent queues, the link rule is slightly ahead. |
| 2:13.3 | 12 | Jinx is cautious: it warns on 3 in 10 duplicates and 1 in 200 other pull requests. No user study yet. |
| 2:21.4 | 13 | Jinx is free and open source. Stop reviewing the same change twice. Thank you. |
