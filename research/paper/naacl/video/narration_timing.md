| Start | Slide | Narration (also the on-screen caption) |
|---|---|---|
| 0:00.2 | 1 | Good morning, everyone. I am Harshul Jain, and together with Saurabh, Tanya and Parv, we would like to present Jinx, |
| 0:06.3 | 1 | a tool that warns you when a new pull request duplicates the one that is already open. |
| 0:11.5 | 2 | Coding agents open hundreds of thousands of pull requests, often doing the same work. |
| 0:15.8 | 2 | Let's follow three different agents: Bolt, Patch and Nova. |
| 0:19.5 | 3 | Bolt and Patch pick two differently worded issues that need the same change, |
| 0:23.9 | 3 | and the maintainer reviews the same change twice. |
| 0:26.8 | 4 | And this happens a lot. In our sample of 341 pull requests, half took more than a day to be flagged. |
| 0:33.5 | 5 | So why don't today's tools catch this? Link rules need both pull requests to cite the same issue. |
| 0:40.6 | 5 | Text bots trip on agent boilerplate, and LLM bots send your code to a paid API. |
| 0:48.4 | 6 | That's where Jinx comes in. It strips the agent boilerplate, |
| 0:52.1 | 6 | compares the text, code, links and timing with every open pull request, and explains each warning. |
| 0:58.9 | 7 | And it checks at two moments: an agent runs jinx precheck before it opens a pull request, |
| 1:04.8 | 7 | and the Jinx GitHub Action checks every pull request after it's opened or updated. |
| 1:09.2 | 8 | Setup takes three steps: pip install rd0-jinx, |
| 1:13.2 | 8 | one workflow file with no API key, |
| 1:15.8 | 8 | and one line in AGENTS.md. |
| 1:18.3 | 9 | Now let's see it live on our repository. These two real issues are worded differently, |
| 1:23.5 | 9 | but need the same README fix. Bolt has already opened a pull request for the first. |
| 1:29.7 | 10 | Patch takes the second issue. Its change cites a different issue, so a link rule stays silent. |
| 1:35.3 | 10 | But precheck flags Bolt's pull request at 0.88: same file, same lines, similar description. |
| 1:43.2 | 10 | It exits with code one, so the agent can stop. |
| 1:47.4 | 11 | If Patch opens the pull request anyway, the Jinx GitHub Action posts one comment pointing to Bolt's. |
| 1:54.3 | 11 | It never runs the code or closes anything; the maintainer decides. |
| 1:59.2 | 12 | On 341 duplicates from eight large repositories, mostly human-written, |
| 2:03.6 | 12 | Jinx ranks the right one first 72% of the time, seven points above the link rule. |
| 2:10.5 | 12 | On small agent queues, the link rule is slightly ahead. |
| 2:13.9 | 12 | By default, Jinx warns on 3 in 10 duplicates and 1 in 200 other pull requests. No user study yet. |
| 2:22.6 | 13 | Jinx is free and open source. Let's stop reviewing the same change twice. Thank you. |
