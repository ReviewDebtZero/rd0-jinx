#!/usr/bin/env bash
# Size up candidate repos for a per-repo duplicate-PR benchmark (GitHub search counts, PRs since 2026-04-01).
S=2026-04-01
q(){ gh api -X GET search/issues -f q="repo:$1 is:pr $2" --jq .total_count 2>/dev/null || echo err; sleep 2.3; }
echo -e "repo\topen\tprs_since\tclaude_code\tcodex_branch\tdup_of\tsuperseded"
for R in "$@"; do
  echo -e "$R\t$(q $R is:open)\t$(q $R "created:>=$S")\t$(q $R "created:>=$S \"Generated with Claude Code\" in:body")\t$(q $R "created:>=$S head:codex/")\t$(q $R "created:>=$S is:closed is:unmerged \"duplicate of\" in:comments")\t$(q $R "created:>=$S is:closed is:unmerged \"superseded by\" in:comments")"
done
