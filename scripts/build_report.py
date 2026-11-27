"""
Build the Word report (deliverables/MalariaScope_Report.docx) from docs/report.md.

Supported Markdown subset (kept simple on purpose):
  TITLEPAGE block       lines between '<!-- TITLE' and '-->' : key: value pairs
  ## Heading            -> Heading 1 (numbered in the text itself)
  ### Heading           -> Heading 2
  **bold**, *italic*    inline formatting
  | table |             pipe tables (first row = header); preceded by a '**Table N.** caption' line
  FIGURE: path | width_cm | Figure N. caption
  - bullet / 1. numbered
  PAGEBREAK
Then (optional) export to PDF with Microsoft Word to check the page count:
  python scripts/build_report.py --pdf
"""
import argparse
import re
import sys
from pathlib import Path

from docx import Document
from docx.enum.section import WD_SECTION
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_BREAK
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Pt, RGBColor

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "docs" / "report.md"
OUT = ROOT / "deliverables" / "MalariaScope_Report.docx"
BODY_FONT, HEAD_FONT = "Calibri", "Cambria"
INK = RGBColor(0x1D, 0x2A, 0x3A)
ACCENT = RGBColor(0x2A, 0x6F, 0x97)


def set_cell_shading(cell, hex_fill):
    tcPr = cell._tc.get_or_add_tcPr()
    shd = OxmlElement("w:shd")
    shd.set(qn("w:val"), "clear"); shd.set(qn("w:color"), "auto"); shd.set(qn("w:fill"), hex_fill)
    tcPr.append(shd)


def add_runs(par, text, size=None, color=None):
    """Inline **bold** and *italic*."""
    for tok in re.split(r"(\*\*[^*]+\*\*|\*[^*]+\*)", text):
        if not tok:
            continue
        if tok.startswith("**"):
            r = par.add_run(tok[2:-2]); r.bold = True
        elif tok.startswith("*"):
            r = par.add_run(tok[1:-1]); r.italic = True
        else:
            r = par.add_run(tok)
        if size:
            r.font.size = Pt(size)
        if color:
            r.font.color.rgb = color


def page_number_footer(section):
    p = section.footer.paragraphs[0]
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run = p.add_run()
    for tag, txt in (("begin", None), (None, "PAGE"), ("end", None)):
        if tag:
            fc = OxmlElement("w:fldChar"); fc.set(qn("w:fldCharType"), tag); run._r.append(fc)
        else:
            it = OxmlElement("w:instrText"); it.set(qn("xml:space"), "preserve"); it.text = txt; run._r.append(it)
    run.font.size = Pt(9)


def styles(doc):
    st = doc.styles
    n = st["Normal"]
    n.font.name = BODY_FONT; n.font.size = Pt(11)
    n.element.rPr.rFonts.set(qn("w:eastAsia"), BODY_FONT)
    n.paragraph_format.space_after = Pt(5); n.paragraph_format.line_spacing = 1.12
    for name, size, before, after in (("Heading 1", 14, 12, 4), ("Heading 2", 11.5, 8, 3)):
        h = st[name]
        h.font.name = HEAD_FONT; h.font.size = Pt(size); h.font.bold = True
        h.font.color.rgb = INK if name == "Heading 1" else ACCENT
        rf = h.element.rPr.rFonts
        for att in ("w:asciiTheme", "w:hAnsiTheme", "w:eastAsiaTheme", "w:cstheme"):
            if rf.get(qn(att)) is not None:
                del rf.attrib[qn(att)]          # theme fonts would override Cambria
        rf.set(qn("w:eastAsia"), HEAD_FONT)
        h.paragraph_format.space_before = Pt(before); h.paragraph_format.space_after = Pt(after)
        h.paragraph_format.keep_with_next = True
    cap = st["Caption"]
    cap.font.name = BODY_FONT; cap.font.size = Pt(9.5); cap.font.italic = False
    cap.font.color.rgb = RGBColor(0x3A, 0x47, 0x57)
    cap.paragraph_format.space_after = Pt(8)


def title_page(doc, meta):
    for _ in range(4):
        doc.add_paragraph()
    p = doc.add_paragraph(); p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r = p.add_run(meta.get("course", "").upper()); r.font.size = Pt(10); r.font.color.rgb = RGBColor(0x8E, 0x3B, 0x8E); r.bold = True
    p = doc.add_paragraph(); p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_before = Pt(18)
    r = p.add_run(meta["title"]); r.font.size = Pt(24); r.font.name = HEAD_FONT; r.bold = True; r.font.color.rgb = INK
    p = doc.add_paragraph(); p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r = p.add_run(meta.get("subtitle", "")); r.font.size = Pt(13); r.font.color.rgb = ACCENT; r.font.name = HEAD_FONT
    p.paragraph_format.space_after = Pt(48)
    for key in ("author", "programme", "school", "instructor", "date"):
        if meta.get(key):
            p = doc.add_paragraph(); p.alignment = WD_ALIGN_PARAGRAPH.CENTER
            r = p.add_run(meta[key]); r.font.size = Pt(12 if key == "author" else 11); r.bold = key == "author"
    for _ in range(6):
        doc.add_paragraph()
    p = doc.add_paragraph(); p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r = p.add_run(meta.get("note", "")); r.font.size = Pt(9); r.italic = True; r.font.color.rgb = RGBColor(0x6B, 0x75, 0x82)
    p.add_run().add_break(WD_BREAK.PAGE)


def add_table(doc, rows):
    cells = [[c.strip() for c in r.strip().strip("|").split("|")] for r in rows]
    cells = [r for r in cells if not all(re.fullmatch(r":?-{2,}:?", c) for c in r)]
    ncol = len(cells[0])
    t = doc.add_table(rows=len(cells), cols=ncol)
    t.style = "Table Grid"; t.alignment = WD_TABLE_ALIGNMENT.CENTER
    for i, row in enumerate(cells):
        for j in range(ncol):
            c = t.cell(i, j)
            c.text = ""
            par = c.paragraphs[0]
            par.paragraph_format.space_after = Pt(1); par.paragraph_format.line_spacing = 1.0
            add_runs(par, row[j] if j < len(row) else "", size=9)
            if i == 0:
                for r in par.runs:
                    r.bold = True
                set_cell_shading(c, "E9F1F7")
    doc.add_paragraph().paragraph_format.space_after = Pt(2)


def build(src=SRC, out=OUT):
    text = src.read_text(encoding="utf-8")
    meta = {}
    m = re.search(r"<!-- TITLE(.*?)-->", text, re.S)
    if m:
        for line in m.group(1).strip().splitlines():
            k, _, v = line.partition(":")
            meta[k.strip()] = v.strip()
        text = text[m.end():]

    doc = Document()
    sec = doc.sections[0]
    sec.page_height, sec.page_width = Cm(29.7), Cm(21.0)
    for side in ("left_margin", "right_margin"):
        setattr(sec, side, Cm(2.3))
    sec.top_margin, sec.bottom_margin = Cm(2.2), Cm(2.2)
    styles(doc)
    page_number_footer(sec)
    sec.different_first_page_header_footer = True
    title_page(doc, meta)

    lines = text.splitlines()
    i = 0
    while i < len(lines):
        ln = lines[i].rstrip()
        if not ln.strip() or ln.strip().startswith("<!--"):
            i += 1; continue
        if ln.strip() == "PAGEBREAK":
            doc.add_paragraph().add_run().add_break(WD_BREAK.PAGE); i += 1; continue
        if ln.startswith("## "):
            doc.add_heading(ln[3:].strip(), level=1); i += 1; continue
        if ln.startswith("### "):
            doc.add_heading(ln[4:].strip(), level=2); i += 1; continue
        if ln.startswith("FIGURE:"):
            path, width, caption = [s.strip() for s in ln[7:].split("|", 2)]
            p = doc.add_paragraph(); p.alignment = WD_ALIGN_PARAGRAPH.CENTER
            p.paragraph_format.keep_with_next = True; p.paragraph_format.space_after = Pt(2)
            p.add_run().add_picture(str(ROOT / path), width=Cm(float(width)))
            c = doc.add_paragraph(style="Caption"); add_runs(c, caption)
            i += 1; continue
        if ln.startswith("|"):
            rows = []
            while i < len(lines) and lines[i].startswith("|"):
                rows.append(lines[i]); i += 1
            add_table(doc, rows); continue
        if re.match(r"^\*\*Table \d+\.\*\*", ln):
            c = doc.add_paragraph(style="Caption"); c.paragraph_format.keep_with_next = True
            add_runs(c, ln); i += 1; continue
        if re.match(r"^(- |\d+\. )", ln):
            numbered = bool(re.match(r"^\d+\. ", ln))
            p = doc.add_paragraph(style="List Number" if numbered else "List Bullet")
            p.paragraph_format.space_after = Pt(2)
            add_runs(p, re.sub(r"^(- |\d+\. )", "", ln))
            i += 1; continue
        if ln.startswith("REF "):           # reference list entry: hanging indent, smaller font
            p = doc.add_paragraph()
            p.paragraph_format.left_indent = Cm(0.75); p.paragraph_format.first_line_indent = Cm(-0.75)
            p.paragraph_format.space_after = Pt(2)
            add_runs(p, ln[4:], size=9.5)
            i += 1; continue
        # paragraph: join following non-empty, non-special lines
        buf = [ln.strip()]
        i += 1
        while i < len(lines) and lines[i].strip() and not re.match(r"^(#|\||FIGURE:|- |\d+\. |\*\*Table|PAGEBREAK|REF )", lines[i]):
            buf.append(lines[i].strip()); i += 1
        p = doc.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
        add_runs(p, " ".join(buf))

    out.parent.mkdir(parents=True, exist_ok=True)
    doc.core_properties.author = meta.get("author", "")
    doc.core_properties.title = meta.get("title", "")
    doc.save(out)
    return out


def to_pdf(docx_path):
    import win32com.client  # noqa
    word = win32com.client.Dispatch("Word.Application")
    word.Visible = False
    try:
        d = word.Documents.Open(str(docx_path))
        pdf = docx_path.with_suffix(".pdf")
        d.SaveAs(str(pdf), FileFormat=17)
        pages = d.ComputeStatistics(2)
        d.Close(False)
    finally:
        word.Quit()
    return pdf, pages


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--pdf", action="store_true")
    a = ap.parse_args()
    out = build()
    print("saved", out)
    if a.pdf:
        pdf, pages = to_pdf(out)
        print(f"PDF: {pdf}  pages: {pages}")
