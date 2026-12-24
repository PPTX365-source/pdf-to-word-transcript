#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Compose proofread per-page markdown files into a styled A4 Word transcript.

Usage:
    python md_to_docx.py text_dir out.docx [cover options ...]

Markdown conventions (per file, files sorted by number in name):
    # 标题            -> Heading 1 (article / section)
    ## 标题           -> Heading 2
    ### 标题          -> Heading 3
    **整行加粗**       -> Heading 3
    〔配图说明〕...     -> caption block (small grey) until next heading
    - item            -> bullet
    （页脚：...）      -> dropped
    anything else     -> body paragraph (first-line indent, justified)
"""
import argparse
import re
from pathlib import Path

from docx import Document
from docx.enum.style import WD_STYLE_TYPE
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Pt, RGBColor

DARK = RGBColor(0x1A, 0x1A, 0x1A)
GRAY = RGBColor(0x66, 0x66, 0x66)
CJK = re.compile(r"[\u4e00-\u9fff]")


def natkey(p: Path):
    m = re.search(r"(\d+)", p.stem)
    return (0, int(m.group(1)), p.name) if m else (1, 0, p.name)


def set_style_font(style, east, ascii_f, size, bold=False, color=DARK):
    style.font.name = ascii_f
    style.font.size = Pt(size)
    style.font.bold = bold
    style.font.color.rgb = color
    rpr = style.element.get_or_add_rPr()
    rfonts = rpr.find(qn("w:rFonts"))
    if rfonts is None:
        rfonts = OxmlElement("w:rFonts")
        rpr.append(rfonts)
    rfonts.set(qn("w:ascii"), ascii_f)
    rfonts.set(qn("w:hAnsi"), ascii_f)
    rfonts.set(qn("w:eastAsia"), east)


def add_page_field(par):
    run = par.add_run()
    f1 = OxmlElement("w:fldChar"); f1.set(qn("w:fldCharType"), "begin")
    it = OxmlElement("w:instrText"); it.set(qn("xml:space"), "preserve"); it.text = " PAGE "
    f2 = OxmlElement("w:fldChar"); f2.set(qn("w:fldCharType"), "end")
    run._r.append(f1); run._r.append(it); run._r.append(f2)


def build_styles(doc):
    normal = doc.styles["Normal"]
    set_style_font(normal, "宋体", "Times New Roman", 10.5, False, DARK)
    normal.paragraph_format.line_spacing = 1.5
    normal.paragraph_format.space_before = Pt(0)
    normal.paragraph_format.space_after = Pt(4)

    specs = {"Heading 1": ("黑体", "Arial", 18, 20, 10),
             "Heading 2": ("黑体", "Arial", 13, 14, 6),
             "Heading 3": ("黑体", "Arial", 11.5, 10, 4)}
    for name, (east, asc, size, before, after) in specs.items():
        st = doc.styles[name]
        set_style_font(st, east, asc, size, True, DARK)
        st.paragraph_format.space_before = Pt(before)
        st.paragraph_format.space_after = Pt(after)
        st.paragraph_format.line_spacing = 1.25
        st.paragraph_format.keep_with_next = True

    cap = doc.styles.add_style("图注", WD_STYLE_TYPE.PARAGRAPH)
    cap.base_style = normal
    set_style_font(cap, "宋体", "Times New Roman", 9, False, GRAY)
    cap.paragraph_format.line_spacing = 1.3
    cap.paragraph_format.space_before = Pt(2)
    cap.paragraph_format.space_after = Pt(2)
    return doc


def add_para(doc, text, style=None, align=None, indent=False, bullet=False,
             size=None, bold=False, color=None, space_after=None, space_before=None):
    p = doc.add_paragraph(style=style)
    if align is not None:
        p.alignment = align
    if indent:
        p.paragraph_format.first_line_indent = Pt(21)
    if bullet:
        p.paragraph_format.left_indent = Cm(0.74)
        p.paragraph_format.first_line_indent = Cm(-0.4)
    if space_after is not None:
        p.paragraph_format.space_after = Pt(space_after)
    if space_before is not None:
        p.paragraph_format.space_before = Pt(space_before)
    run = p.add_run(text)
    if size:
        run.font.size = Pt(size)
    if bold:
        run.font.bold = True
    if color:
        run.font.color.rgb = color
    return p


def add_cover(doc, a):
    if a.cover_kicker:
        add_para(doc, a.cover_kicker, align=WD_ALIGN_PARAGRAPH.CENTER, size=11, color=GRAY, space_after=10)
    if a.cover_title:
        add_para(doc, a.cover_title, align=WD_ALIGN_PARAGRAPH.CENTER, size=26, bold=True, space_after=4)
    if a.cover_subtitle:
        add_para(doc, a.cover_subtitle, align=WD_ALIGN_PARAGRAPH.CENTER, size=18, bold=True, space_after=6)
    if a.cover_en:
        add_para(doc, a.cover_en, align=WD_ALIGN_PARAGRAPH.CENTER, size=8.5, color=GRAY, space_after=40)
    if a.cover_meta:
        add_para(doc, a.cover_meta, align=WD_ALIGN_PARAGRAPH.CENTER, size=11, space_after=4)
    if a.cover_org:
        add_para(doc, a.cover_org, align=WD_ALIGN_PARAGRAPH.CENTER, size=10.5, color=GRAY, space_after=60)
    if a.doc_label:
        add_para(doc, a.doc_label, align=WD_ALIGN_PARAGRAPH.CENTER, size=16, bold=True, space_after=4)
    if a.doc_label_sub:
        add_para(doc, a.doc_label_sub, align=WD_ALIGN_PARAGRAPH.CENTER, size=10.5, color=GRAY, space_after=30)
    if a.note:
        add_para(doc, a.note, align=WD_ALIGN_PARAGRAPH.JUSTIFY, size=9.5, color=GRAY)
    doc.add_page_break()


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("text_dir")
    ap.add_argument("out")
    ap.add_argument("--cover-kicker", default="")
    ap.add_argument("--cover-title", default="")
    ap.add_argument("--cover-subtitle", default="")
    ap.add_argument("--cover-en", default="")
    ap.add_argument("--cover-meta", default="")
    ap.add_argument("--cover-org", default="")
    ap.add_argument("--doc-label", default="全文文字稿")
    ap.add_argument("--doc-label-sub", default="")
    ap.add_argument("--note", default="")
    ap.add_argument("--header", default="")
    args = ap.parse_args()

    src = Path(args.text_dir).expanduser().resolve()
    files = sorted([p for p in src.glob("*.md")], key=natkey)
    if not files:
        print("[error] no .md files found in", src)
        return 1

    doc = Document()
    for s in doc.sections:
        s.page_width = Cm(21.0); s.page_height = Cm(29.7)
        s.top_margin = Cm(2.54); s.bottom_margin = Cm(2.3)
        s.left_margin = Cm(2.6); s.right_margin = Cm(2.4)
        s.header_distance = Cm(1.4); s.footer_distance = Cm(1.3)
    build_styles(doc)

    sec = doc.sections[0]
    if args.header:
        hp = sec.header.paragraphs[0]
        hp.alignment = WD_ALIGN_PARAGRAPH.RIGHT
        hr = hp.add_run(args.header)
        hr.font.size = Pt(8.5); hr.font.color.rgb = GRAY
        hr.font.name = "宋体"; hr._element.rPr.rFonts.set(qn("w:eastAsia"), "宋体")
    fp = sec.footer.paragraphs[0]
    fp.alignment = WD_ALIGN_PARAGRAPH.CENTER
    add_page_field(fp)
    for r in fp.runs:
        r.font.size = Pt(9); r.font.color.rgb = GRAY

    if any([args.cover_kicker, args.cover_title, args.cover_subtitle, args.note]):
        add_cover(doc, args)

    n_h, n_p = 0, 0
    for f in files:
        lines = [l.strip() for l in f.read_text(encoding="utf-8-sig").splitlines() if l.strip()]
        in_caption = False
        for line in lines:
            if line.startswith("<!--"):
                continue
            if line.startswith("（页脚："):
                continue
            if line.startswith("# "):
                in_caption = False; doc.add_paragraph(line[2:].strip(), style="Heading 1"); n_h += 1; continue
            if line.startswith("## "):
                in_caption = False; doc.add_paragraph(line[3:].strip(), style="Heading 2"); n_h += 1; continue
            if line.startswith("### ") or line.startswith("#### "):
                in_caption = False; doc.add_paragraph(line.lstrip("#").strip(), style="Heading 3"); n_h += 1; continue
            m = re.fullmatch(r"\*\*(.+)\*\*", line)
            if m:
                in_caption = False; doc.add_paragraph(m.group(1).strip(), style="Heading 3"); n_h += 1; continue
            if line.startswith("〔配图说明〕") or line.startswith("[配图说明]"):
                in_caption = True; add_para(doc, line, style="图注"); n_p += 1; continue
            if in_caption:
                add_para(doc, line, style="图注"); n_p += 1; continue
            if line.startswith("- "):
                add_para(doc, "• " + line[2:].strip(), bullet=True); n_p += 1; continue
            add_para(doc, line, indent=True); n_p += 1

    doc.core_properties.title = args.cover_title or args.header or Path(args.out).stem
    doc.core_properties.author = "AI鱼塘社 / pdf-to-word-transcript"
    out = Path(args.out); out.parent.mkdir(parents=True, exist_ok=True)
    doc.save(str(out))
    print(f"[done] {len(files)} md files -> {out} ({out.stat().st_size / 1024:.1f} KB), headings={n_h}, paragraphs={n_p}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
