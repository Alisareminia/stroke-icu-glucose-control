#!/bin/bash
# Build the manuscript: figures (aggregate tables only), PDF (pdflatex + bibtex) and Word (pandoc, PNG figures).
set -euo pipefail
export PATH="$HOME/Library/TinyTeX/bin/universal-darwin:$PATH"
cd "$(dirname "$0")"
python3 make_paper_figures.py
stem=glucose_stroke_icu
latexmk -pdf -interaction=nonstopmode -halt-on-error "$stem.tex" > build.log 2>&1 || { tail -30 build.log; exit 1; }
if grep -qE "^!" "$stem.log" || grep -qi "undefined" "$stem.log"; then
  echo "LaTeX errors or undefined references:"; grep -nE "^!|[Uu]ndefined" "$stem.log"; exit 1
fi
# Word: Word cannot show embedded PDF figures, so the docx pass uses the PNG versions
sed 's/\.pdf}/.png}/' "$stem.tex" > ".${stem}_docx.tex"
pandoc ".${stem}_docx.tex" -o "$stem.docx" --bibliography=references.bib --citeproc --resource-path=.:figures
rm -f ".${stem}_docx.tex"
echo "built $stem.pdf and $stem.docx"
