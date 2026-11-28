# LaTeX on macOS Without Sudo — Lessons from a Live Build

Companion to `LATEX_GUIDELINE_MAC.md`, which assumes a working MacTeX
install (`pdflatex`/`xelatex`/`latexmk` already on PATH). This file
covers what to do when that assumption is **false** — the common case
when an agent (no interactive password prompt available) needs to
compile LaTeX on a fresh or partially-set-up Mac — plus a few
`docx`-conversion pitfalls discovered producing a real PDF+DOCX pair
from one `.tex` source.

---

## 1. "Installed" is not "on PATH" — verify before assuming

`brew list --cask` reporting `mactex` does **not** mean `pdflatex`
works. MacTeX's cask downloads a `.pkg` installer to the Homebrew
Caskroom but the actual install step (writing to `/Library/TeX`,
via `installer`) requires admin/password and Homebrew does not run it
silently. Symptom actually hit in this session:

```
$ brew list --cask | grep -i tex
mactex
$ ls /usr/local/Caskroom/mactex/2026.0324    # 6.9 GB sitting there
$ pdflatex --version
zsh: command not found: pdflatex
```

**Always verify the toolchain is actually callable before trusting the
guideline's "MacTeX is installed" assumption:**

```bash
which pdflatex xelatex latexmk bibtex tlmgr
```

If any of these are missing despite `brew list --cask` showing
`mactex`, the cask is downloaded but not installed, and finishing the
install needs the user's password (`sudo installer -pkg ... -target
/`) — that step cannot be done by an agent. Say so explicitly and ask
the user to run it, or fall back to §2.

## 2. No-sudo fallback: TinyTeX

TinyTeX installs a working TeX Live distribution entirely under
`$HOME`, no admin rights needed, and is a legitimate way for an agent
to unblock a build without waiting on the user:

```bash
curl -sL "https://yihui.org/tinytex/install-bin-unix.sh" | sh
export PATH="$HOME/Library/TinyTeX/bin/universal-darwin:$PATH"
which pdflatex latexmk tlmgr bibtex   # should now resolve
```

Takes ~1 minute (a ~64 MB base download), versus MacTeX's 6.9 GB. It
ships **minimal** by design — expect to install packages on first
compile (§3). This PATH export does not persist across shells; add it
to `~/.zshrc` if the user wants `latexmk` available in interactive
terminals afterward. Don't add it silently — mention it.

If both MacTeX (uninstalled cask) and TinyTeX end up present, prefer
whichever actually resolves via `which pdflatex`. Don't try to merge
them or fix the MacTeX cask install yourself — that's the sudo step
that belongs to the user.

## 3. Resolving missing packages with `tlmgr`

TinyTeX (and a minimal MacTeX) will fail on the first real compile
with `! LaTeX Error: File 'somepackage.sty' not found.` for anything
beyond the core. Two ways to resolve, in order of preference:

**Preferred — install a collection**, which pulls in the whole
dependency graph at once instead of chasing missing files one compile
at a time:

```bash
tlmgr install collection-latexrecommended
```

This one call resolved `mathtools`, `microtype`, `caption`,
`cleveref`, `babel-english`, and their transitive dependencies in this
session — packages that are common enough to need as a group, not
worth discovering individually.

**Reactive — install by exact missing filename** when a collection
doesn't cover it (this session's actual miss: `grfext.sty`, needed by
`epstopdf-base` which `microtype` pulls in, not covered by
`collection-latexrecommended`):

```bash
grep -oE "File \`[^']+\.sty' not found" main.log
tlmgr install grfext
```

**Do not** try to script an automatic "grep missing file → `tlmgr
search --file` → install → recompile" loop unattended. It looks
appealing but `tlmgr search --global --file` output includes banner
and repository-verification lines that are easy to mis-parse as
package names (this session actually did that, and burned a 10-minute
timeout trying to "install" the literal string
`tlmgr package repository https//tlnet.yihui.org`). Just read the log,
install the named package, recompile — 2-3 iterations by hand is
faster and safer than a fragile loop.

After installing, re-run the full `pdflatex`/`latexmk` pass — a single
`tlmgr install` may pull in several `.sty` files that resolve more
than one missing-file error at once, so don't install one-by-one
against a stale log.

## 4. Building both PDF and DOCX from one `.tex` source

`pandoc main.tex -o main.docx --bibliography=references.bib --citeproc`
works, and is good enough for a demo/PoC: `equation`/`align`
environments convert to native, editable Word OMML (not screenshots),
`\citep`/`\citet` resolve against the `.bib` file, and `booktabs`
tables convert to real Word tables. Verify what actually landed,
don't just check the file exists:

```bash
python3 - <<'EOF'
import zipfile
z = zipfile.ZipFile("main.docx")
doc = z.read("word/document.xml").decode("utf8")
print("images:", [n for n in z.namelist() if n.startswith("word/media")])
print("OMML equations:", doc.count("<m:oMath"))
print("tables:", doc.count("<w:tbl>"))
EOF
```

**The one real gotcha: Word cannot render an embedded PDF image.**
`\includegraphics{chart.pdf}` compiles fine under `pdflatex` (vector,
correct, preferred for the PDF output) but pandoc embeds that same PDF
byte-for-byte into the `.docx`'s `word/media/`, and Word shows a blank
box or broken-image icon for it — this is silent at conversion time,
pandoc reports success either way. The fix is not "always use PNG" (that
degrades the PDF's figure quality) — generate **both** formats from the
figure script and swap the reference only for the docx pass:

```python
# in the figure-generation script
fig.savefig("figures/chart.pdf", bbox_inches="tight")   # for pdflatex
fig.savefig("figures/chart.png", dpi=300, bbox_inches="tight")  # for pandoc
```

```bash
# in the build script, docx step only
sed 's/chart\.pdf/chart.png/' main.tex > .main_docx.tex
pandoc .main_docx.tex -o main.docx --bibliography=references.bib --citeproc
rm -f .main_docx.tex
```

Confirm the fix worked by checking the media file extension inside the
zip (`word/media/rIdNN.png`, not `.pdf`), not just that an image entry
exists — a broken PDF embed still shows up in the `namelist()`.

## 5. A minimal build script pays for itself immediately

Once TinyTeX's PATH export, the figure-regeneration step, and the
docx PDF→PNG swap are all needed on every build, wire them into one
script rather than repeating the sequence by hand:

```bash
#!/bin/bash
set -euo pipefail
export PATH="$HOME/Library/TinyTeX/bin/universal-darwin:$PATH"
cd "$(dirname "$0")"

source ~/venvs/paper-writing/bin/activate
python3 scripts/make_chart.py
deactivate

latexmk -pdf -interaction=nonstopmode -halt-on-error main.tex

sed 's/chart\.pdf/chart.png/' main.tex > .main_docx.tex
pandoc .main_docx.tex -o main.docx --bibliography=references.bib --citeproc --resource-path=.:figures
rm -f .main_docx.tex
```

`set -euo pipefail` matters here specifically because `tlmgr`/`latexmk`
failures otherwise print scary-looking warnings but still exit 0 in
some code paths — don't rely on "no fatal-looking text scrolled by",
check the actual exit code and grep the log (`grep -c "^!" main.log`,
`grep -i undefined main.log`) as the pass/fail signal, same as
`LATEX_GUIDELINE_MAC.md` §2.4 already recommends.

## 6. Quick reference for this path

```bash
# one-time setup, no sudo
curl -sL "https://yihui.org/tinytex/install-bin-unix.sh" | sh
export PATH="$HOME/Library/TinyTeX/bin/universal-darwin:$PATH"
tlmgr install collection-latexrecommended

# per missing package discovered during a real compile
grep -oE "File \`[^']+\.sty' not found" main.log
tlmgr install <name-from-log>

# verify toolchain before trusting any "MacTeX is installed" assumption
which pdflatex xelatex latexmk bibtex tlmgr

# verify docx images actually converted (not silently broken)
python3 -c "import zipfile; print(zipfile.ZipFile('main.docx').namelist())"
```
