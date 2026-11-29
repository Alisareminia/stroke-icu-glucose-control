#!/bin/bash
# Build the manuscript and supplement: figures (aggregate tables only), PDF (pdflatex + bibtex) and Word (pandoc, PNG figures).
set -euo pipefail
export PATH="$HOME/Library/TinyTeX/bin/universal-darwin:$PATH"
cd "$(dirname "$0")"
python3 make_paper_figures.py
for stem in glucose_stroke_icu glucose_stroke_icu_supplement; do
  latexmk -pdf -interaction=nonstopmode -halt-on-error "$stem.tex" > "build_$stem.log" 2>&1 || { tail -30 "build_$stem.log"; exit 1; }
  if grep -qE "^!" "$stem.log" || grep -qi "undefined" "$stem.log"; then
    echo "LaTeX errors or undefined references in $stem:"; grep -nE "^!|[Uu]ndefined" "$stem.log"; exit 1
  fi
  # Word cannot show embedded PDF figures, so the docx pass uses the PNG versions
  sed 's/\.pdf}/.png}/' "$stem.tex" > ".${stem}_docx.tex"
  pandoc ".${stem}_docx.tex" -o "$stem.docx" --bibliography=references.bib --citeproc --resource-path=.:figures
  rm -f ".${stem}_docx.tex"
done
echo "built glucose_stroke_icu.pdf/.docx and glucose_stroke_icu_supplement.pdf/.docx"
