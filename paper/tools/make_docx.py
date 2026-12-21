#!/usr/bin/env python3
"""Build the Word version of a manuscript so that it matches the PDF built from the same .tex file.

Run from paper/ after latexmk (it reads <stem>.aux and <stem>.bbl):  python3 tools/make_docx.py <stem>

What it copies from the PDF
- Page: US Letter, 1-inch margins, page number centred in the footer; Arial at the size of the PDF's scaled Helvetica
  (10 pt), double spacing (22.7 pt, as setspace's \\doublespacing), 1.5-em paragraph indent, none after headings or
  \\noindent, ragged right, numbered sections.
- Citations and cross-references: the exact numbers LaTeX assigned (from the .aux), compressed as natbib does
  ([1, 2], [2-4]) and linked to the reference list, which is the BibTeX output (.bbl) itself, so every entry and its
  number are identical.
- Floats: "Figure N."/"Table N." captions in bold, figures at the PDF size on their own page, tables with booktabs
  rules, the PDF's column layout and font size, table notes in the PDF's smaller type, landscape pages, \\clearpage.
No number in the text is typed by hand here: everything comes from the .tex, .aux and .bbl files."""
import json, os, re, subprocess, sys, tempfile, zipfile
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
PAPER = os.path.dirname(HERE)
TEXTWIDTH_IN, TEXTHEIGHT_IN, LANDSCAPE_WIDTH_IN = 6.5, 9.0, 9.0
BODY_PT = 10            # \usepackage[scaled=0.92]{helvet} at 11 pt -> 10.1 pt glyphs
LINE_TW = 439           # 21.95 pt: the baseline-to-baseline distance measured in the PDF (\doublespacing at 11 pt)


# ----------------------------------------------------------------------------------------------- LaTeX pre-pass
def read(p):
    with open(p, encoding="utf-8") as f:
        return f.read()


def strip_comments(s):
    return "\n".join(re.sub(r"(?<!\\)%.*$", "", ln) for ln in s.split("\n"))


def find_brace(s, i):
    """s[i] == '{'; return index just past the matching '}'."""
    depth = 0
    for j in range(i, len(s)):
        if s[j] == "{" and s[j - 1] != "\\":
            depth += 1
        elif s[j] == "}" and s[j - 1] != "\\":
            depth -= 1
            if depth == 0:
                return j + 1
    raise ValueError("unbalanced braces")


def compress(nums):
    """natbib sort&compress: runs of three or more become a range."""
    nums = sorted(set(nums))
    out, i = [], 0
    while i < len(nums):
        j = i
        while j + 1 < len(nums) and nums[j + 1] == nums[j] + 1:
            j += 1
        if j - i >= 2:
            out.append((nums[i], nums[j]))
        else:
            out.extend((n, None) for n in nums[i:j + 1])
        i = j + 1
    return out


FONT = "/System/Library/Fonts/Supplemental/Arial.ttf"
_font = None


def cell_text(cell):
    t = re.sub(r"\\multicolumn\{\d+\}\{[^}]*\}", "", cell)
    for a, b in [("$\\geq$", "\u2265"), ("$<$", "<"), ("$>$", ">"), ("$\\times$", "\u00d7"), ("$^{a}$", "a")]:
        t = t.replace(a, b)
    t = re.sub(r"\\(textit|textbf|emph|textsuperscript)", "", t)
    t = re.sub(r"\\[a-zA-Z]+\*?", "", t)
    t = t.replace("--", "\u2013").replace("{", "").replace("}", "").replace("\\%", "%").replace("~", " ").replace("$", "")
    return t.strip()


def text_pt(text, size_pt):
    """Width of a string in Arial, in points."""
    global _font
    from PIL import ImageFont
    if _font is None:
        _font = ImageFont.truetype(FONT, 1000)
    return _font.getlength(text) * size_pt / 1000


def table_layout(spec, body, total_in, size_pt):
    """Column widths (inches) as tabularx makes them: p{} columns keep their width, l/r/c columns get their natural
    width (widest cell plus 6 pt padding each side, none at the outer edges, as @{} does), the X column takes the rest."""
    spec = re.sub(r"@\{\}", "", spec)
    spec = re.sub(r">\{[^}]*\}", "", spec)
    cols = re.findall(r"p\{[^}]*\}|[XlrcX]", spec)
    rows = [r for r in re.split(r"\\\\", body) if r.strip()]
    ncol = len(cols)
    natural = [0.0] * ncol
    for r in rows:
        cells = r.split("&")
        if any("multicolumn" in c for c in cells):
            continue
        for k, c in enumerate(cells[:ncol]):
            natural[k] = max(natural[k], text_pt(cell_text(c), size_pt))
    widths = [None] * ncol
    for k, c in enumerate(cols):
        pad = (0 if k == 0 else 6) + (0 if k == ncol - 1 else 6)
        if c.startswith("p{"):
            m = re.match(r"p\{([\d.]+)(cm|in|mm)\}", c)
            v = float(m.group(1)); v = v / 2.54 if m.group(2) == "cm" else (v / 25.4 if m.group(2) == "mm" else v)
            widths[k] = v + pad / 72
        elif c != "X":
            widths[k] = (natural[k] + pad + 1) / 72
    fixed = sum(w for w in widths if w is not None)
    nx = sum(1 for c in cols if c == "X")
    if nx:
        widths = [max(total_in - fixed, 1.0) / nx if w is None else w for w in widths]
    elif fixed < total_in:
        pass  # tabular without X keeps its natural width
    align = ["left" if (c == "X" or c.startswith("p") or c == "l") else ("right" if c == "r" else "center") for c in cols]
    return widths, align


def prepass(stem, is_supp):
    tex = strip_comments(read(os.path.join(PAPER, stem + ".tex")))
    tex = re.sub(r"\\input\{([^}]+)\}", lambda m: strip_comments(read(os.path.join(PAPER, m.group(1) + ".tex"))), tex)
    aux = read(os.path.join(PAPER, stem + ".aux"))
    labels = {m.group(1): m.group(2) for m in re.finditer(r"\\newlabel\{([^}]+)\}\{\{([^}]*)\}", aux)}
    bibnum = {m.group(1): int(m.group(2)) for m in re.finditer(r"\\bibcite\{([^}]+)\}\{\{(\d+)\}", aux)}

    pre, body = tex.split("\\begin{document}", 1)
    pre = pre.replace("\\nolinkurl{#1}", "#1")   # \urlstyle{same}: DOIs in the text font, not monospace
    body = body.split("\\end{document}", 1)[0]

    # cross-references and citations, with the numbers LaTeX gave them
    body = body.replace("\\figref{", "Figure~\\ref{").replace("\\tabref{", "Table~\\ref{")
    body = re.sub(r"\\ref\{([^}]+)\}", lambda m: "\\hyperref[%s]{%s}" % (m.group(1), labels[m.group(1)]), body)

    def cite(m):
        keys = [k.strip() for k in m.group(1).split(",")]
        num2key = {bibnum[k]: k for k in keys}
        parts = []
        for a, b in compress(num2key):
            lk = lambda n: "\\hyperref[ref%d]{%d}" % (n, n)
            parts.append(lk(a) if b is None else lk(a) + "--" + lk(b))
        return "[" + ", ".join(parts) + "]"
    body = re.sub(r"\\citep\{([^}]+)\}", cite, body)

    # simple math in the text font, as it looks in the PDF
    for a, b in [("$<$", "<"), ("$>$", ">"), ("$\\geq$", "\u2265"), ("$\\leq$", "\u2264"), ("$\\times$", "\u00d7"),
                 ("$-$", "\u2212"), ("$^{a}$", "\\textsuperscript{a}")]:
        body = body.replace(a, b)

    # floats
    tables = []
    counters = {"figure": 0, "table": 0}
    name = {"figure": "Supplementary Figure S" if is_supp else "Figure ", "table": "Supplementary Table S" if is_supp else "Table "}
    in_landscape_spans = [(m.start(), m.end()) for m in re.finditer(r"\\begin\{landscape\}.*?\\end\{landscape\}", body, re.S)]

    def float_env(m):
        kind, inner = m.group(1), m.group(2)
        counters[kind] += 1
        n = counters[kind]
        lab = re.search(r"\\label\{([^}]+)\}", inner)
        num = labels[lab.group(1)] if lab else str(n)
        expected = name[kind] + str(n)
        if lab and (("S" + str(n)) if is_supp else str(n)) != num:
            sys.exit(f"{stem}: {kind} {n} has number {num} in the .aux; rebuild the PDF first")
        label_txt = expected + "."
        ci = inner.index("\\caption{")
        inner = inner[:ci] + "\\caption{\\textbf{" + label_txt + "} " + inner[ci + 9:]
        landscape = any(a <= m.start() < b for a, b in in_landscape_spans)
        if kind == "figure":
            def graphic(g):
                opts, path = g.group(1) or "", g.group(2)
                png = os.path.join(PAPER, re.sub(r"\.pdf$", ".png", path))
                w, h = Image.open(png).size
                hm = re.search(r"height=([\d.]+)\\textheight", opts)
                maxh = (float(hm.group(1)) if hm else 1.0) * TEXTHEIGHT_IN
                win = min(TEXTWIDTH_IN, maxh * w / h)
                return "\\includegraphics[width=%.3fin]{%s}" % (win, re.sub(r"\.pdf$", ".png", path))
            inner = re.sub(r"\\includegraphics(?:\[([^]]*)\])?\{([^}]+)\}", graphic, inner)
            return "\\begin{figure}" + inner + "\\end{figure}"
        # table: layout, rules and notes
        tm = re.search(r"\\begin\{tabularx\}\{[^}]*\}\{(.*?)\}\n(.*?)\\end\{tabularx\}", inner, re.S)
        spec, tb = tm.group(1), tm.group(2)
        size = "footnotesize" if re.search(r"\\footnotesize\s*\\singlespacing", inner) else "small"
        head_part = tb.split("\\midrule", 1)[0]
        head_rows = len([r for r in re.split(r"\\\\", head_part.replace("\\toprule", "")) if r.strip() and not r.strip().startswith("\\cmidrule")])
        cm = [(int(a), int(b)) for a, b in re.findall(r"\\cmidrule(?:\([^)]*\))?\{(\d+)-(\d+)\}", head_part)]
        clean = re.sub(r"\\cmidrule(?:\([^)]*\))?\{[^}]*\}", "", tb)
        clean = re.sub(r"\\(toprule|bottomrule)", "", clean)
        mids = clean.count("\\midrule")
        body_rows = [r for r in re.split(r"\\\\", clean) if r.strip()]
        # \midrule after the header is the header rule; any later \midrule is a rule above that row
        rule_above, idx = [], 0
        for r in body_rows:
            if "\\midrule" in r and idx > head_rows - 1:
                rule_above.append(idx)
            idx += 1
        clean = clean.replace("\\midrule", "")
        clean = re.sub(r"\\multicolumn\{(\d+)\}\{@\{\}([lrc])\}", r"\\multicolumn{\1}{\2}", clean)
        clean = re.sub(r"\n\s*\n", "\n", clean).strip("\n") + "\n"
        total = LANDSCAPE_WIDTH_IN if landscape else TEXTWIDTH_IN
        widths, align = table_layout(spec, clean, total, 8.5 if size == "footnotesize" else 9)
        tables.append({"head_rows": head_rows, "cmidrules": cm, "rule_above": [i for i in rule_above if i >= head_rows],
                       "size": size, "widths_in": widths, "landscape": landscape, "align": align})
        newtab = "\\begin{tabular}{" + "".join({"left": "l", "right": "r", "center": "c"}[a] for a in align) + "}\n" + clean + "\\end{tabular}"
        inner = inner[:tm.start()] + newtab + inner[tm.end():]
        # the note after the table, in the PDF's smaller type
        inner = re.sub(r"\\end\{tabular\}\s*(?:\\medskip\s*)?\\footnotesize\s*(.*?)\s*$",
                       lambda q: "\\end{tabular}\n\\begin{tablenote}\n" + q.group(1).strip() + "\n\\end{tablenote}\n", inner, flags=re.S)
        inner = re.sub(r"\\(small|footnotesize)\\singlespacing|\\(small|footnotesize)\s*\\singlespacing|\\setlength\{\\tabcolsep\}\{[^}]*\}", "", inner)
        return "\\begin{table}" + inner + "\\end{table}"
    body = re.sub(r"\\begin\{(figure|table)\}(?:\[[^]]*\])?(.*?)\\end\{\1\}", float_env, body, flags=re.S)

    # layout commands
    body = body.replace("\\clearpage", "\n\\begin{pgbrk}\\end{pgbrk}\n")
    body = re.sub(r"^\s*\\medskip\s*$", "\\\\begin{medskip}\\\\end{medskip}", body, flags=re.M)
    body = re.sub(r"\\(FloatBarrier|singlespacing|doublespacing|centering)\b", "", body)
    body = body.replace("\\noindent", "NOINDENTMARK ")

    # reference list = the BibTeX output itself
    bbl = read(os.path.join(PAPER, stem + ".bbl")) if bibnum else ""
    if "\\bibliography{" in body:
        items = re.split(r"\\bibitem(?:\[[^\]]*\]|\[[^\]]*\][^{]*)?\{([^}]+)\}", bbl.split("\\end{thebibliography}")[0])
        refs = ["\\section*{References}"]
        for key, text in zip(items[1::2], items[2::2]):
            n = bibnum[key]
            t = re.sub(r"\\newblock\s*", " ", text)
            t = re.sub(r"\\penalty0\s*", "", t).replace("\\natexlab", "")   # TeX eats the space after \\penalty0: "322(4):326"
            t = re.sub(r"\s+", " ", t).strip()
            refs.append("\\begin{bibentry}\nREFIDref%d [%d] %s\n\\end{bibentry}" % (n, n, t))
        body = re.sub(r"\\bibliographystyle\{[^}]*\}\s*\\bibliography\{[^}]*\}", lambda m: "\n\n".join(refs), body)
    return pre + "\\begin{document}" + body + "\\end{document}\n", tables


# ----------------------------------------------------------------------------------------------- reference.docx
W = 'xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main"'


def rpr(size_pt=None, bold=False, italic=False, color=None):
    s = '<w:rPr><w:rFonts w:ascii="Arial" w:hAnsi="Arial" w:eastAsia="Arial" w:cs="Arial"/>'
    if bold: s += "<w:b/><w:bCs/>"
    if italic: s += "<w:i/><w:iCs/>"
    else: s += '<w:i w:val="0"/><w:iCs w:val="0"/>'
    if color: s += f'<w:color w:val="{color}"/>'
    if size_pt: s += f'<w:sz w:val="{int(round(size_pt * 2))}"/><w:szCs w:val="{int(round(size_pt * 2))}"/>'
    return s + "</w:rPr>"


BUILTIN = {"Normal", "BodyText", "Heading1", "Heading2", "Heading3", "Caption", "Footer"}


def para_style(sid, name, ppr, rp, based="Normal", nxt=None, qf=True):
    kind = ' w:default="1"' if sid == "Normal" else ("" if sid in BUILTIN else ' w:customStyle="1"')
    return (f'<w:style w:type="paragraph"{kind} w:styleId="{sid}"><w:name w:val="{name}"/>'
            + (f'<w:basedOn w:val="{based}"/>' if based else "") + (f'<w:next w:val="{nxt}"/>' if nxt else "")
            + ("<w:qFormat/>" if qf else "") + f"<w:pPr>{ppr}</w:pPr>{rp}</w:style>")


SINGLE = '<w:spacing w:before="0" w:after="0" w:line="272" w:lineRule="atLeast"/>'   # \\singlespacing at 11 pt: 13.6 pt
DOUBLE = f'<w:spacing w:before="0" w:after="0" w:line="{LINE_TW}" w:lineRule="atLeast"/>'
STYLES = [
    ("Normal", "Normal", DOUBLE + '<w:ind w:left="0" w:firstLine="0"/><w:jc w:val="left"/>', rpr(BODY_PT), None),
    ("BodyText", "Body Text", DOUBLE + '<w:ind w:firstLine="300"/>', rpr(BODY_PT), "Normal"),
    ("FirstParagraph", "First Paragraph", DOUBLE + '<w:ind w:firstLine="0"/>', rpr(BODY_PT), "BodyText"),
    ("Compact", "Compact", SINGLE + '<w:ind w:firstLine="0"/>', rpr(BODY_PT), "BodyText"),
    ("Heading1", "heading 1", '<w:keepNext/><w:keepLines/><w:spacing w:before="200" w:after="40" w:line="%d" w:lineRule="atLeast"/><w:ind w:firstLine="0"/><w:outlineLvl w:val="0"/>' % LINE_TW, rpr(11, bold=True, color="000000"), "Normal"),
    ("Heading2", "heading 2", '<w:keepNext/><w:keepLines/><w:spacing w:before="120" w:after="0" w:line="%d" w:lineRule="atLeast"/><w:ind w:firstLine="0"/><w:outlineLvl w:val="1"/>' % LINE_TW, rpr(BODY_PT, bold=True, color="000000"), "Normal"),
    ("Heading3", "heading 3", '<w:keepNext/><w:keepLines/><w:spacing w:before="120" w:after="0"/><w:outlineLvl w:val="2"/>', rpr(BODY_PT, bold=True, color="000000"), "Normal"),
    ("TitleLine", "Title Line", DOUBLE + '<w:jc w:val="center"/><w:ind w:firstLine="0"/>', rpr(11, bold=True), "Normal"),
    ("Centered", "Centered", DOUBLE + '<w:jc w:val="center"/><w:ind w:firstLine="0"/>', rpr(BODY_PT), "Normal"),
    ("CaptionedFigure", "Captioned Figure", '<w:keepNext/><w:pageBreakBefore/><w:spacing w:before="0" w:after="200" w:line="240" w:lineRule="auto"/><w:jc w:val="center"/><w:ind w:firstLine="0"/>', rpr(BODY_PT), "Normal"),
    ("Figure", "Figure", '<w:keepNext/><w:spacing w:before="0" w:after="200" w:line="240" w:lineRule="auto"/><w:jc w:val="center"/>', rpr(BODY_PT), "Normal"),
    ("Caption", "caption", '<w:spacing w:before="0" w:after="120" w:line="272" w:lineRule="atLeast"/><w:jc w:val="left"/><w:ind w:firstLine="0"/>', rpr(BODY_PT), "Normal"),
    ("ImageCaption", "Image Caption", '<w:spacing w:before="0" w:after="0" w:line="272" w:lineRule="atLeast"/><w:jc w:val="left"/><w:ind w:firstLine="0"/>', rpr(BODY_PT), "Caption"),
    ("TableCaption", "Table Caption", '<w:keepNext/><w:spacing w:before="240" w:after="300" w:line="272" w:lineRule="atLeast"/><w:jc w:val="left"/><w:ind w:firstLine="0"/>', rpr(BODY_PT), "Caption"),
    ("TableNote", "Table Note", '<w:spacing w:before="120" w:after="240" w:line="220" w:lineRule="atLeast"/><w:ind w:firstLine="0"/>', rpr(8.5), "Normal"),
    ("TableTextSmall", "Table Text Small", '<w:spacing w:before="0" w:after="0" w:line="240" w:lineRule="atLeast"/><w:ind w:firstLine="0"/>', rpr(9), "Normal"),
    ("TableTextFootnote", "Table Text Footnote", '<w:spacing w:before="0" w:after="0" w:line="220" w:lineRule="atLeast"/><w:ind w:firstLine="0"/>', rpr(8.5), "Normal"),
    ("Bibliography", "Bibliography", '<w:spacing w:before="0" w:after="180" w:line="272" w:lineRule="atLeast"/><w:tabs><w:tab w:val="left" w:pos="480"/></w:tabs><w:ind w:left="480" w:hanging="480" w:firstLine="0"/>', rpr(BODY_PT), "Normal"),
    ("Footer", "footer", '<w:tabs><w:tab w:val="center" w:pos="4680"/></w:tabs><w:spacing w:before="0" w:after="0" w:line="240" w:lineRule="auto"/><w:jc w:val="center"/>', rpr(BODY_PT), "Normal"),
]
CHAR_STYLES = ('<w:style w:type="character" w:styleId="Hyperlink"><w:name w:val="Hyperlink"/>'
               '<w:rPr><w:color w:val="0000FF"/><w:u w:val="none"/></w:rPr></w:style>')
TABLE_STYLE = ('<w:style w:type="table" w:default="1" w:styleId="Table"><w:name w:val="Table"/><w:tblPr>'
               '<w:tblInd w:w="0" w:type="dxa"/><w:tblBorders><w:top w:val="single" w:sz="8" w:space="0" w:color="000000"/>'
               '<w:bottom w:val="single" w:sz="8" w:space="0" w:color="000000"/></w:tblBorders>'
               '<w:tblCellMar><w:top w:w="0" w:type="dxa"/><w:left w:w="120" w:type="dxa"/><w:bottom w:w="0" w:type="dxa"/>'
               '<w:right w:w="120" w:type="dxa"/></w:tblCellMar></w:tblPr></w:style>')
FOOTER = ('<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n<w:ftr ' + W + '><w:p><w:pPr><w:pStyle w:val="Footer"/></w:pPr>'
          '<w:r><w:fldChar w:fldCharType="begin"/></w:r><w:r><w:instrText xml:space="preserve"> PAGE </w:instrText></w:r>'
          '<w:r><w:fldChar w:fldCharType="separate"/></w:r><w:r><w:t>1</w:t></w:r><w:r><w:fldChar w:fldCharType="end"/></w:r></w:p></w:ftr>')
SECT_PORTRAIT = ('<w:pgSz w:w="12240" w:h="15840"/><w:pgMar w:top="1440" w:right="1440" w:bottom="1440" w:left="1440" '
                 'w:header="720" w:footer="720" w:gutter="0"/>')
SECT_LANDSCAPE = ('<w:pgSz w:w="15840" w:h="12240" w:orient="landscape"/><w:pgMar w:top="1440" w:right="1440" w:bottom="1440" '
                  'w:left="1440" w:header="720" w:footer="720" w:gutter="0"/>')


def make_reference(path):
    with open(path + ".orig", "wb") as f:
        subprocess.run(["pandoc", "-o", path + ".orig", "--print-default-data-file", "reference.docx"], stdout=f, check=True)
    zin = zipfile.ZipFile(path + ".orig")
    zout = zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED)
    for item in zin.infolist():
        data = zin.read(item.filename).decode("utf-8") if item.filename.endswith((".xml", ".rels")) else zin.read(item.filename)
        if item.filename == "word/styles.xml":
            data = re.sub(r"<w:docDefaults>.*?</w:docDefaults>",
                          "<w:docDefaults><w:rPrDefault>" + rpr(BODY_PT) + "</w:rPrDefault><w:pPrDefault><w:pPr>" + DOUBLE
                          + "</w:pPr></w:pPrDefault></w:docDefaults>", data, flags=re.S)
            ids = [s[0] for s in STYLES] + ["Hyperlink", "Table"]
            for sid in ids:
                data = re.sub(r'<w:style [^>]*w:styleId="%s"[^>]*>.*?</w:style>' % sid, "", data, flags=re.S)
            new = "".join(para_style(sid, nm, ppr, rp, based=b) for sid, nm, ppr, rp, b in STYLES) + CHAR_STYLES + TABLE_STYLE
            data = data.replace("</w:styles>", new + "</w:styles>")
        elif item.filename == "word/settings.xml":
            data = re.sub(r"<w:autoHyphenation[^>]*/>", "", data)
            data = re.sub(r"(<w:defaultTabStop [^>]*/>)", r'\1<w:autoHyphenation/><w:consecutiveHyphenLimit w:val="2"/><w:hyphenationZone w:val="200"/><w:doNotHyphenateCaps/>', data, count=1)
        elif item.filename == "word/document.xml":
            data = re.sub(r"<w:sectPr\b.*?</w:sectPr>", '<w:sectPr><w:footerReference w:type="default" r:id="rIdFooter1"/>'
                          + SECT_PORTRAIT + "</w:sectPr>", data, flags=re.S)
            if "xmlns:r=" not in data:
                data = data.replace("<w:document ", '<w:document xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships" ', 1)
        elif item.filename == "word/_rels/document.xml.rels":
            data = data.replace("</Relationships>", '<Relationship Id="rIdFooter1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/footer" Target="footer1.xml"/></Relationships>')
        elif item.filename == "[Content_Types].xml":
            data = data.replace("</Types>", '<Override PartName="/word/footer1.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.footer+xml"/></Types>')
        zout.writestr(item, data)
    zout.writestr("word/footer1.xml", FOOTER)
    zout.close()
    os.remove(path + ".orig")


# ----------------------------------------------------------------------------------------------- post-pass
def tw(inches):
    return int(round(inches * 1440))


def border(side, sz):
    return f'<w:{side} w:val="single" w:sz="{sz}" w:space="0" w:color="000000"/>'


def fix_table(xml, spec):
    """Apply widths, booktabs rules, header rows, font size and keep-together to one <w:tbl> element."""
    widths = [tw(w) for w in spec["widths_in"]]
    total = sum(widths)
    xml = re.sub(r"<w:tblLayout [^>]*/>", "", xml)
    xml = re.sub(r"<w:tblW [^>]*/>", f'<w:tblW w:w="{total}" w:type="dxa"/><w:tblLayout w:type="fixed"/>', xml, count=1)
    if "<w:tblGrid" not in xml:
        xml = xml.replace("</w:tblPr>", "</w:tblPr><w:tblGrid></w:tblGrid>", 1)
    xml = xml.replace("<w:tblGrid/>", "<w:tblGrid></w:tblGrid>")
    xml = re.sub(r"<w:tblStyle [^>]*/>", '<w:tblStyle w:val="Table"/>', xml, count=1)
    xml = re.sub(r"<w:tblGrid>.*?</w:tblGrid>", "<w:tblGrid>" + "".join(f'<w:gridCol w:w="{w}"/>' for w in widths) + "</w:tblGrid>", xml, count=1, flags=re.S)
    style = "TableTextFootnote" if spec["size"] == "footnotesize" else "TableTextSmall"
    rows = re.findall(r"<w:tr>.*?</w:tr>|<w:tr .*?</w:tr>", xml, flags=re.S)
    cm_cols = set()
    for a, b in spec["cmidrules"]:
        cm_cols.add((a - 1, b - 1))
    new_rows = []
    for ri, row in enumerate(rows):
        cells = re.findall(r"<w:tc>.*?</w:tc>", row, flags=re.S)
        col = 0
        new_cells = []
        for cell in cells:
            gs = re.search(r'<w:gridSpan w:val="(\d+)"/>', cell)
            span = int(gs.group(1)) if gs else 1
            w = sum(widths[col:col + span])
            bd = ""
            if ri == spec["head_rows"] - 1:
                bd += border("bottom", 4)
            elif ri < spec["head_rows"] - 1 and (col, col + span - 1) in cm_cols:
                bd += border("bottom", 3)
            if ri in spec["rule_above"]:
                bd += border("top", 4)
            mar = ('<w:left w:w="0" w:type="dxa"/>' if col == 0 else "") + ('<w:right w:w="0" w:type="dxa"/>' if col + span == len(widths) else "")
            tcpr = (f'<w:tcW w:w="{w}" w:type="dxa"/>' + (f'<w:gridSpan w:val="{span}"/>' if span > 1 else "")
                    + (f"<w:tcBorders>{bd}</w:tcBorders>" if bd else "") + (f"<w:tcMar>{mar}</w:tcMar>" if mar else ""))
            cell = re.sub(r"<w:tcPr>.*?</w:tcPr>", "", cell, count=1, flags=re.S)
            cell = cell.replace("<w:tc>", f"<w:tc><w:tcPr>{tcpr}</w:tcPr>", 1)
            # alignment of the column(s), as in the LaTeX column spec (multicolumn headers centred)
            have = re.search(r'<w:jc w:val="(\w+)"/>', cell)
            jc = (have.group(1) if have else "center") if span > 1 else spec["align"][col]
            cell = re.sub(r"<w:jc [^>]*/>", "", cell)
            cell = re.sub(r'<w:pStyle w:val="[^"]*"/>', f'<w:pStyle w:val="{style}"/><w:keepNext/><w:jc w:val="{"both" if jc == "justify" else jc}"/>', cell)
            new_cells.append(cell)
            col += span
        trpr = "<w:trPr><w:cantSplit/>" + ("<w:tblHeader/>" if ri < spec["head_rows"] else "") + "</w:trPr>"
        row_open = "<w:tr>"
        inner = re.sub(r"^<w:tr[^>]*>", "", row)
        inner = re.sub(r"<w:trPr>.*?</w:trPr>", "", inner, flags=re.S)
        inner = re.sub(r"<w:tc>.*</w:tc>", lambda _: "".join(new_cells), inner, flags=re.S)
        new_rows.append(row_open + trpr + inner)
    head, tail = xml.split(rows[0], 1)[0], xml.rsplit(rows[-1], 1)[1]
    return head + "".join(new_rows) + tail


BM = r"((?:<w:bookmark(?:Start|End) [^>]*/>)*)"


def break_ppr(inner):
    """Paragraph properties with a page break before, in schema order; a heading at the top of a page loses its space
    above, as LaTeX drops it."""
    head = "".join(re.findall(r"<w:pStyle [^>]*/>|<w:keepNext/>|<w:keepLines/>", inner))
    rest = re.sub(r"<w:pStyle [^>]*/>|<w:keepNext/>|<w:keepLines/>|<w:pageBreakBefore/>", "", inner)
    if re.search(r'w:val="Heading\d"', head) and "<w:spacing" not in rest:
        rest = '<w:spacing w:before="0"/>' + rest
    return "<w:pPr>" + head + "<w:pageBreakBefore/>" + rest + "</w:pPr>"


def postpass(docx_in, docx_out, tables):
    zin = zipfile.ZipFile(docx_in)
    doc = zin.read("word/document.xml").decode("utf-8")
    doc = re.sub(r"\s+/>", "/>", doc)
    doc = re.sub(r"(</w:[A-Za-z]+>|/>)\s+<", r"\1<", doc)
    # LaTeX's \\, (as in "140\\,mg/dL") never breaks a line; pandoc writes it as a breakable U+2006, and Arial has no
    # narrow no-break space, so use a no-break space condensed to the same 1/6-em width
    def thin(m):
        rpr, attrs, text = m.group(1) or "", m.group(2), m.group(3)
        if "\u2006" not in text:
            return m.group(0)
        sp = '<w:spacing w:val="-22"/>'
        if rpr:   # schema order: w:spacing goes before w:w, w:kern, w:position, w:sz, ..., w:vertAlign, w:lang
            later = re.search(r"<w:(w|kern|position|sz|szCs|highlight|u|effect|bdr|shd|fitText|vertAlign|rtl|cs|em|lang)\b", rpr)
            tight = rpr[:later.start()] + sp + rpr[later.start():] if later else rpr.replace("</w:rPr>", sp + "</w:rPr>")
        else:
            tight = "<w:rPr>" + sp + "</w:rPr>"
        parts = text.split("\u2006")
        out = []
        for k, part in enumerate(parts):
            if part:
                out.append(f"<w:r>{rpr}<w:t xml:space=\"preserve\">{part}</w:t></w:r>")
            if k < len(parts) - 1:
                out.append(f"<w:r>{tight}<w:t xml:space=\"preserve\">\u00a0</w:t></w:r>")
        return "".join(out)
    doc = re.sub(r"<w:r>(<w:rPr>(?:(?!</w:rPr>).)*</w:rPr>)?<w:t( [^>]*)?>([^<]*)</w:t></w:r>", thin, doc, flags=re.S)
    # section numbers: "1  Introduction" with the PDF's short gap instead of a tab
    doc = re.sub(r'(<w:rStyle w:val="SectionNumber"/></w:rPr><w:t[^>]*>[^<]*</w:t></w:r>)<w:r><w:tab/></w:r>',
                 r'\1<w:r><w:t xml:space="preserve">  </w:t></w:r>', doc)

    # tables, in document order
    tbls = re.findall(r"<w:tbl>.*?</w:tbl>", doc, flags=re.S)
    if len(tbls) != len(tables):
        sys.exit(f"expected {len(tables)} tables in the Word file, found {len(tbls)}")
    for t, spec in zip(tbls, tables):
        doc = doc.replace(t, fix_table(t, spec), 1)

    para = r"<w:p>(?:(?!</w:p>).)*?%s(?:(?!</w:p>).)*?</w:p>|<w:p [^>]*>(?:(?!</w:p>).)*?%s(?:(?!</w:p>).)*?</w:p>"
    def mk(tag):
        return re.compile(para % (tag, tag), re.S)

    # sections: portrait before a landscape block, landscape after it; a landscape block at the very end
    # turns the final section landscape instead of leaving an empty portrait page
    final = re.search(r"<w:sectPr>(?:(?!<w:sectPr>).)*</w:sectPr>\s*</w:body>", doc, re.S).group(0)
    footer_ref = re.search(r"<w:footerReference [^>]*/>", final).group(0)
    doc = mk("@@PAGEBREAK@@").sub("@@PB@@", doc)
    doc = re.sub(r"@@PB@@((?:<w:bookmark(?:Start|End) [^>]*/>)*)(?=" + (para % ("@@SECT_PORTRAIT@@", "@@SECT_PORTRAIT@@")) + ")", r"\1", doc, flags=re.S)
    doc = mk("@@SECT_PORTRAIT@@").sub('<w:p><w:pPr><w:spacing w:before="0" w:after="0" w:line="20" w:lineRule="exact"/><w:sectPr>' + footer_ref
                                      + SECT_PORTRAIT + "</w:sectPr></w:pPr></w:p>", doc)
    m_last = re.search(r"(" + (para % ("@@SECT_LANDSCAPE@@", "@@SECT_LANDSCAPE@@")) + r")\s*<w:sectPr>", doc, re.S)
    if m_last:
        doc = doc.replace(m_last.group(1), "", 1)
        doc = re.sub(r"<w:sectPr>((?:(?!<w:sectPr>).)*)</w:sectPr>(\s*</w:body>)",
                     lambda m: "<w:sectPr>" + footer_ref + SECT_LANDSCAPE + "</w:sectPr>" + m.group(2), doc, flags=re.S)
    doc = mk("@@SECT_LANDSCAPE@@").sub('<w:p><w:pPr><w:spacing w:before="0" w:after="0" w:line="20" w:lineRule="exact"/><w:sectPr>' + footer_ref
                                       + SECT_LANDSCAPE + "</w:sectPr></w:pPr></w:p>", doc)
    doc = mk("@@MEDSKIP@@").sub('<w:p><w:pPr><w:spacing w:before="0" w:after="0" w:line="120" w:lineRule="exact"/></w:pPr></w:p>', doc)

    # \clearpage: the next paragraph starts a new page
    doc = re.sub(r"@@PB@@" + BM + r"(<w:p>)", lambda m: m.group(1) + "<w:p>@@PBB@@", doc)
    if "@@" in doc.replace("@@PBB@@", ""):
        sys.exit("unresolved marker in the Word file: " + re.search(r"@@\w+@@", doc.replace("@@PBB@@", "")).group(0))
    # a figure stands on its own page, as the PDF's float pages do: the paragraph after a figure caption starts a page
    doc = re.sub(r'(<w:pStyle w:val="ImageCaption"/>(?:(?!</w:p>).)*</w:p>' + BM + r')<w:p>', r"\1<w:p>@@PBB@@", doc, flags=re.S)
    doc = doc.replace('<w:pStyle w:val="CaptionedFigure"/>', '<w:pStyle w:val="CaptionedFigure"/><w:keepNext/>')
    doc = re.sub(r"<w:p>@@PBB@@(?:<w:pPr>((?:(?!</w:pPr>).)*)</w:pPr>)?", lambda m: "<w:p>" + break_ppr(m.group(1) or ""), doc, flags=re.S)
    zout = zipfile.ZipFile(docx_out, "w", zipfile.ZIP_DEFLATED)
    for item in zin.infolist():
        if item.filename.endswith("/"):
            continue
        zout.writestr(item, doc if item.filename == "word/document.xml" else zin.read(item.filename))
    zout.close()


def main():
    stem = sys.argv[1]
    is_supp = "supplement" in stem
    tex, tables = prepass(stem, is_supp)
    with tempfile.TemporaryDirectory() as tmp:
        src = os.path.join(tmp, stem + "_docx.tex")
        with open(src, "w", encoding="utf-8") as f:
            f.write(tex)
        ref = os.path.join(tmp, "reference.docx")
        make_reference(ref)
        mid = os.path.join(tmp, "mid.docx")
        subprocess.run(["pandoc", src, "-f", "latex", "-o", mid, "--reference-doc", ref, "--number-sections",
                        "--lua-filter", os.path.join(HERE, "docx_filter.lua"), "--resource-path", PAPER + ":" + os.path.join(PAPER, "figures")],
                       check=True, cwd=PAPER)
        postpass(mid, os.path.join(PAPER, stem + ".docx"), tables)
        if os.environ.get("KEEP_DOCX_TEX"):
            with open(os.path.join(PAPER, "." + stem + "_docx.tex"), "w", encoding="utf-8") as f:
                f.write(tex)
    print(f"wrote {stem}.docx ({len(tables)} tables)")


if __name__ == "__main__":
    main()
