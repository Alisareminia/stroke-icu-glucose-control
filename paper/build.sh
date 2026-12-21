#!/bin/bash
# Build the manuscript and supplement: figures (aggregate tables only), PDF (pdflatex + bibtex) and Word (tools/make_docx.py: pandoc plus a layout pass that copies the PDF).
set -euo pipefail
export PATH="$HOME/Library/TinyTeX/bin/universal-darwin:$PATH"
cd "$(dirname "$0")"
python3 make_paper_figures.py          # fails if any figure has overlapping text or text off the 180-mm canvas
python3 tools/make_supp_table_s3.py   # Supplementary Table S3 from the aggregate result files
for stem in glucose_stroke_icu glucose_stroke_icu_supplement; do
  latexmk -pdf -interaction=nonstopmode -halt-on-error "$stem.tex" > "build_$stem.log" 2>&1 || { tail -30 "build_$stem.log"; exit 1; }
  if grep -qE "^!" "$stem.log" || grep -qi "undefined" "$stem.log"; then
    echo "LaTeX errors or undefined references in $stem:"; grep -nE "^!|[Uu]ndefined" "$stem.log"; exit 1
  fi
  # Word version laid out like the PDF: same citation numbers and reference list (from .aux/.bbl), captions, tables,
  # page breaks and landscape pages; PNG figures because Word cannot show embedded PDF figures
  python3 tools/make_docx.py "$stem"
done
echo "built glucose_stroke_icu.pdf/.docx and glucose_stroke_icu_supplement.pdf/.docx"
