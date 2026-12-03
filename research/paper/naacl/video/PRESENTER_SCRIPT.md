# Jinx demo video: presenter script

Read at a relaxed pace (about 150 words a minute). Pause briefly at each **[slide]** cue.
That is about 2:15, under the 2:30 limit. Say `rd0-jinx` as "R-D-zero jinx" and `AGENTS.md` as "agents dot M-D".

**[Slide 1: Title]**
Good morning everyone. I'm Harshul Jain, and with Saurabh Yergattikar, Tanya Sah and Parv Khatri,
I'm presenting Jinx: a tool that warns you when a new pull request repeats work that is already open.

**[Slide 2: Three agents]**
Coding agents now open pull requests on their own. Meet Bolt, Patch and Nova, picking tasks from
the same busy repository.

**[Slide 3: Collision]**
Bolt and Patch pick the same task. Neither one checks what's already open, so both open nearly
identical pull requests. Nothing warns the maintainer. They review the same change twice.

**[Slide 4: Existing tools]**
Today's tools miss this. Link rules need both pull requests to cite the same issue. Text bots are
fooled by agent boilerplate. LLM reviewers need API keys, and research detectors can't be installed.

**[Slide 5: How Jinx works]**
Jinx strips the agent boilerplate, then compares text, changed files and lines, issue links, and
timing. A small model gives one score, and every warning says why.

**[Slide 6: Two checkpoints]**
It works at two points. Before: an agent or developer runs jinx precheck before coding or before
opening a pull request. After: our GitHub Action checks every new or updated pull request and posts
one comment.

**[Slide 7: Setup]**
Setup is three steps: pip install rd0-jinx, add this workflow file with no API keys, and add one
line to AGENTS.md so agents run precheck.

**[Slide 8: jinx check demo]**
Here's a real example. jinx check compares a new pull request with nineteen open ones in
milliseconds. The true duplicate scores one point zero, with its reasons listed: a link, the same
file, and overlapping lines.

**[Slide 9: precheck on a branch]**
Now an agent writes the same change. Precheck flags the duplicate and exits with code one, so the
agent stops.

**[Slide 10: precheck before code]**
Even before any code exists, precheck uses just the title and issue number to give
a short list of pull requests to look at first.

**[Slide 11: GitHub comment]**
On GitHub, the Action posts one comment like this. It never runs the code or closes anything; the
maintainer decides.

**[Slide 12: Results]**
On 341 real duplicates from eight large repositories, Jinx ranks the right pull request first
72 percent of the time. By default it is cautious: it comments on fewer duplicates, but rarely on
anything else.

**[Slide 13: Try it]**
Jinx is free and open source. Stop reviewing the same change twice. Thank you.
