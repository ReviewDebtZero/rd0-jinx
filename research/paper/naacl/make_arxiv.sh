#!/usr/bin/env bash
# Builds arxiv.tar.gz: a flat source bundle that arXiv compiles with pdflatex (no BibTeX run needed).
set -euo pipefail
cd "$(dirname "$0")"
latexmk -pdf -interaction=nonstopmode main.tex >/dev/null 2>&1
out=arxiv_src; rm -rf "$out"; mkdir "$out"
cp acl.sty acl_natbib.bst main.bbl fig_action_comment.png ../figures/arch.tex \
   ../generated/{numbers,numbers_extra,tab_tool,tab_hotrepos}.tex ../generated/fig_tool_threshold.pdf "$out"/
{ echo '\pdfoutput=1'; sed -e 's#\.\./generated/##g; s#\.\./figures/##g; s#\\bibliography{\.\./refs,naacl}#\\bibliography{main}#' main.tex; } > "$out/main.tex"
(cd "$out" && pdflatex -interaction=nonstopmode main.tex >/dev/null && pdflatex -interaction=nonstopmode main.tex >/dev/null \
  && ! grep -qi "undefined" main.log && rm -f main.aux main.log main.out main.pdf)
tar -czf arxiv.tar.gz -C "$out" .
rm -rf "$out"
echo "wrote $(pwd)/arxiv.tar.gz"
