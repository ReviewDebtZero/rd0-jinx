| Start | Slide | Narration (also the on-screen caption) |
|---|---|---|
| 0:00.2 | 1 | Good morning, everyone. I am Harshul Jain, and together with Saurabh, Tanya and Parv, we would like to present Jinx, |
| 0:06.4 | 1 | a tool that warns you when a new pull request duplicates the one that is already open. |
| 0:11.6 | 2 | Coding agents open hundreds of thousands of pull requests, often doing the same work. |
| 0:16.0 | 2 | Let's follow three different agents: Bolt, Patch and Nova. |
| 0:19.7 | 3 | Bolt and Patch pick two differently worded issues that need the same change, |
| 0:24.1 | 3 | and the maintainer reviews the same change twice. |
| 0:27.1 | 4 | And this happens a lot. In our sample of 341 pull requests, half took more than a day to be flagged. |
| 0:33.8 | 5 | So why don't today's tools catch this? Link rules need both pull requests to cite the same issue. |
| 0:41.1 | 5 | Text bots trip on agent boilerplate, and LLM bots send your code to a paid API. |
| 0:48.9 | 6 | That's where Jinx comes in. It strips the agent boilerplate, |
| 0:52.7 | 6 | compares the text, code, links and timing with every open pull request, and explains each warning. |
| 0:59.5 | 7 | And it checks at two moments: an agent runs jinx precheck before it opens a pull request, |
| 1:05.5 | 7 | and the Jinx GitHub Action checks every pull request after it's opened or updated. |
| 1:10.0 | 8 | Setup takes three steps: pip install rd0-jinx, |
| 1:14.0 | 8 | one workflow file with no API key, |
| 1:16.6 | 8 | and one line in AGENTS.md. |
| 1:19.1 | 9 | Now let's see it live on our repository. These two real issues are worded differently, |
| 1:24.4 | 9 | but need the same README fix. Bolt has already opened a pull request for the first. |
| 1:30.6 | 10 | Patch takes the second issue. Its change cites a different issue, so a link rule stays silent. |
| 1:36.4 | 10 | But precheck flags Bolt's pull request at 0.88: same file, same lines, similar description. |
| 1:44.3 | 10 | It exits with code one, so the agent can stop. |
| 1:48.5 | 11 | If Patch opens the pull request anyway, the Jinx GitHub Action posts one comment pointing to Bolt's. |
| 1:55.5 | 11 | It never runs the code or closes anything; the maintainer decides. |
| 2:00.5 | 12 | On 341 duplicates from eight large repositories, mostly human-written, |
| 2:04.9 | 12 | Jinx ranks the right one first 72% of the time, seven points above the link rule. |
| 2:11.9 | 12 | On small agent queues, the link rule is slightly ahead. |
| 2:15.4 | 12 | By default, Jinx warns on 3 in 10 duplicates and 1 in 200 other pull requests. |
| 2:22.5 | 13 | Jinx is free and open source. Let's stop reviewing the same change twice. Thank you. |
