"use client";

import { PRECHECK_OUTPUT, REPO, VIDEO } from "@/data/site";
import { ScanBar, useReplay } from "./motion/Replay";
import { Frame, Heading, Section } from "./ui";

/**
 * The live demo from the NAACL video, on ReviewDebtZero/rd0-jinx with rd0-jinx 0.1.3.
 * Issues #49 and #50 ask, in different words, for the same README Privacy section.
 * PR #51 fixes #49. A second agent working on #50 ran `jinx precheck`, which flagged #51;
 * PR #52 was then opened anyway, and the Jinx GitHub Action commented on it.
 */
const QUEUE = [
  { n: 48, title: "NAACL paper: larger-model result and two-checkpoint framing", link: null },
  { n: 51, title: "docs: add a Privacy section to the README", link: "fixes #49" },
];

export function Demo() {
  const { ref, stage, replay, canReplay } = useReplay();

  return (
    <Section id="demo" index="01" label="what it looks like">
      <Heading lead="One comment." accent="With its reasons attached." />
      <p className="mt-4 max-w-2xl text-[15px] leading-relaxed text-fg-dim">
        A real run on our own repository. Issues #49 and #50 ask, in different words, for the same
        README change. PR #51 already fixes #49. A second agent working on #50 runs{" "}
        <code className="font-mono text-fg">jinx precheck</code> before opening its PR: it finds #51
        and exits with code 1. When PR #52 is opened anyway, the Jinx GitHub Action comments on it.
        Jinx never closes, blocks or labels anything; a maintainer still decides.
      </p>

      <div ref={ref} className="mt-8 grid gap-5 lg:grid-cols-2">
        <Frame
          title="ReviewDebtZero/rd0-jinx · pull requests"
          right={
            <span className="flex shrink-0 items-center gap-2">
              <span className="text-accent">issues #49, #50</span>
              {canReplay && (
                <button
                  type="button"
                  onClick={replay}
                  title="Replay"
                  aria-label="Replay the demo"
                  className="shrink-0 border border-line px-1.5 leading-none text-fg-dim transition-colors hover:border-accent/50 hover:text-accent"
                >
                  ↻
                </button>
              )}
            </span>
          }
        >
          <ul className="divide-y divide-line">
            {QUEUE.map((p) => (
              <li key={p.n} className="flex items-baseline gap-3 px-3 py-2.5 font-mono text-[13px]">
                <span className="text-fg-faint">#{p.n}</span>
                <span className="min-w-0 flex-1 truncate text-fg-dim">{p.title}</span>
                {p.link && <span className="shrink-0 text-fg-faint">{p.link}</span>}
              </li>
            ))}

            {/* The PR that gets the warning. */}
            <li className="bg-panel-2 px-3 py-2.5">
              <div className="flex items-baseline gap-3 font-mono text-[13px]">
                <span className="text-accent">#52</span>
                <span className="min-w-0 flex-1 truncate text-fg">docs: add Privacy section to the README</span>
                <span className="shrink-0 text-accent">fixes #50</span>
              </div>

              {stage === "scanning" ? (
                <div className="mt-3 border border-line bg-panel">
                  <ScanBar label="jinx scanning 2 open PRs" />
                </div>
              ) : (
              <div className="animate-land glow-accent mt-3 border border-accent/30 bg-accent/[0.04]">
                <div className="flex items-center gap-2 border-b border-accent/20 px-3 py-1.5 font-mono text-[12.5px]">
                  <span className="text-accent">jinx</span>
                  <span className="border border-line px-1.5 text-fg-faint">bot</span>
                  <span className="ml-auto font-bold text-note">score 1.00</span>
                </div>
                <div className="px-3 py-2.5">
                  <p className="text-[13px] text-fg">
                    This PR may duplicate{" "}
                    <span className="font-mono text-accent">#51 docs: add a Privacy section to the README</span>
                  </p>
                  <ul className="mt-2 space-y-1 font-mono text-[12.5px] text-fg-dim">
                    <li>· shares 1 of 1 changed files (README.md)</li>
                    <li>· 100% of changed line ranges overlap</li>
                    <li>· similar title/description after removing agent template text (0.92)</li>
                    <li>· same author (possible re-opened or replacement PR)</li>
                  </ul>
                  <p className="mt-2.5 border-t border-accent/20 pt-2 text-[12.5px] italic text-fg-faint">
                    Automated hint, not a decision. A maintainer should confirm before closing anything.
                  </p>
                </div>
              </div>
              )}
            </li>
          </ul>
        </Frame>

        <Frame
          title="before opening the PR: jinx precheck"
          right={
            <a href={`${REPO}/blob/main/docs/USERS_GUIDE.md`} className="hover:text-accent">
              guide →
            </a>
          }
        >
          <pre tabIndex={0} role="region" aria-label="jinx precheck output" className="overflow-x-auto px-3 py-3 font-mono text-[12px] leading-relaxed text-fg-dim">
            {PRECHECK_OUTPUT}
          </pre>
        </Frame>
      </div>

      <p className="mt-4 font-mono text-[12.5px] text-fg-faint">
        Both demo PRs came from one account, so &ldquo;same author&rdquo; also fired. Precheck scores lower (0.88)
        than the Action (1.00) because it has only the commit subject and description, not the PR title.{" "}
        <a href={`${REPO}/pull/52`} className="text-fg-dim underline underline-offset-2 hover:text-accent">
          See the original comment on #52 →
        </a>{" "}
        <a href={VIDEO} className="text-fg-dim underline underline-offset-2 hover:text-accent">
          Watch the video →
        </a>
      </p>
    </Section>
  );
}
