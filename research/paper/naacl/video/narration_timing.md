| Start | Slide | Narration (also the on-screen caption) |
|---|---|---|
| 0:00.0 | 1 | Good morning everyone. I'm Harshul Jain, and together with Saurabh Yergattikar, Tanya Sah and Parv Khatri, we would like to present Jinx, |
| 0:07.5 | 1 | a tool that warns you when a new pull request duplicates one that's already open. |
| 0:11.6 | 2 | Why does this matter now? Coding agents open hundreds of thousands of pull requests, often doing the same work. |
| 0:17.3 | 2 | Let's follow three: Bolt, Patch and Nova. |
| 0:20.4 | 3 | Bolt and Patch pick two differently worded issues that need the same change. |
| 0:23.8 | 3 | Neither checks what's already open, so both open nearly identical pull requests, and the maintainer reviews the same change twice. |
| 0:31.1 | 4 | And this happens a lot. In eight large open-source projects, like vLLM and PyTorch, maintainers closed over 1,800 pull requests as duplicates or superseded in eight months. |
| 0:41.0 | 4 | In our sample of 341, half took more than a day to be flagged. |
| 0:45.8 | 5 | So why don't today's tools catch this? Link rules need both pull requests to cite the same issue, |
| 0:50.6 | 5 | text bots trip on agent boilerplate, and LLM bots send your code to a paid API. |
| 0:55.7 | 6 | That's where Jinx comes in. |
| 0:56.9 | 6 | It strips agent boilerplate, compares text, code, links and timing with every open pull request, and explains each warning. |
| 1:04.0 | 7 | And it checks at two moments: an agent runs jinx precheck before it opens a pull request, |
| 1:08.3 | 7 | and the Jinx GitHub Action checks every pull request after it's opened or updated. |
| 1:12.6 | 8 | Setup takes three steps: pip install rd0-jinx, |
| 1:15.6 | 8 | one workflow file with no API key, |
| 1:17.7 | 8 | and one line in AGENTS.md. |
| 1:20.0 | 9 | Now let's see it live on our repository. These two real issues are worded differently, but need the same README fix. |
| 1:26.4 | 9 | Bolt has already opened a pull request for the first. |
| 1:29.7 | 10 | Patch takes the second issue. Its change cites a different issue, so a link rule stays silent. |
| 1:34.5 | 10 | But precheck flags Bolt's pull request at 0.88: same file, same lines, similar description. It exits with code one, so the agent can stop. |
| 1:43.6 | 11 | If Patch opens the pull request anyway, the Jinx GitHub Action posts one comment pointing to Bolt's. |
| 1:48.4 | 11 | It never runs the code or closes anything; the maintainer decides. |
| 1:52.6 | 12 | So, does it work? On 341 duplicates from eight large repositories, mostly human-written, |
| 1:58.4 | 12 | Jinx ranks the right one first 72 percent of the time, seven points above a link rule. |
| 2:02.8 | 12 | On small agent queues, the link rule is slightly ahead. |
| 2:06.0 | 12 | By default, Jinx warns on 3 in 10 duplicates and 1 in 200 other pull requests. No user study yet. |
| 2:13.1 | 13 | Jinx is free and open source. Let's stop reviewing the same change twice. Thank you. |
