| Start | Slide | Narration (also the on-screen caption) |
|---|---|---|
| 0:00.0 | 1 | Jinx warns you when a new pull request repeats work that is already open. |
| 0:04.7 | 2 | Coding agents now open pull requests on their own. |
| 0:08.2 | 2 | Bolt, Patch and Nova each pick a task from the same busy repository. |
| 0:13.5 | 3 | Bolt and Patch pick the same task, and open near-identical pull requests. |
| 0:18.2 | 3 | With eight thousand open pull requests, a maintainer reviews both before anyone notices. |
| 0:24.2 | 4 | Existing tools miss this. |
| 0:26.7 | 4 | Link rules need both pull requests to cite the same issue. |
| 0:30.7 | 4 | Text-similarity bots are fooled by agent boilerplate. |
| 0:34.4 | 4 | LLM reviewers need API keys, and research detectors are not installable. |
| 0:40.2 | 5 | Jinx asks one question: does this pull request duplicate one that is open right now? |
| 0:45.2 | 5 | It strips agent boilerplate, then compares text, changed files and lines, issue links, and timing. |
| 0:52.2 | 5 | A small model gives one score, and every warning says why. |
| 0:56.8 | 6 | It runs at two checkpoints. |
| 0:59.3 | 6 | Before: precheck, run by a developer or an agent before coding, or before opening the pull request. |
| 1:05.9 | 6 | After: the GitHub Action checks each new or updated pull request, and posts one comment. |
| 1:12.3 | 7 | Setup takes three steps. |
| 1:14.8 | 7 | One: pip install rd0-jinx. |
| 1:18.4 | 7 | Two: add this workflow file. No API keys needed. |
| 1:23.6 | 7 | Three: one line in AGENTS.md tells agents to run precheck. |
| 1:28.6 | 8 | jinx check compares a new pull request with nineteen open ones, in milliseconds. |
| 1:33.8 | 8 | The real duplicate scores one point zero: a link, the same file, overlapping lines, and similar text. |
| 1:41.2 | 9 | Now an agent codes the same change on a branch. |
| 1:44.7 | 9 | precheck flags the open duplicate and exits with code one, so the agent stops. |
| 1:50.1 | 10 | Before any code exists, precheck uses just the title and issue: a short list of pull requests to look at first. |
| 1:57.3 | 11 | On GitHub, the Action posts one comment like this. |
| 2:01.2 | 11 | It never runs the pull request's code, and never closes anything. A maintainer decides. |
| 2:07.9 | 12 | On 341 real duplicates in eight large repositories, Jinx ranks the right pull request first 72% of the time. |
| 2:15.7 | 12 | By default it is cautious: it comments on fewer duplicates, but rarely on anything else. |
| 2:21.7 | 13 | Jinx is free and open source. Stop reviewing the same change twice. |
