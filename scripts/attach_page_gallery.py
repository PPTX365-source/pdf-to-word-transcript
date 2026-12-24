#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Insert original page images (facsimile galleries) into an existing DOCX, in place.

Usage:
    python attach_page_gallery.py doc.docx pages_dir layout.json

layout.json:
{
  "width_cm": 15.0,
  "page_ext": "jpg",
  "printed_offset": 1,                      // printed page = pdf page - offset; omit to only show PDF page
  "caption": "原刊第 {printed:02d} 页（PDF 第 {pdf} 页）",
  "captions": {"1": "封面"},                 // optional overrides by pdf page number (string keys)
  "front": {"title": "原刊前置页 ｜ PDF 第 1–2 页", "pages": [1, 2]},
  "galleries": [
    {"heading": "文章大标题（与 Heading 1 完全一致或为其子串）",
     "title": "原刊版面 ｜ 原刊第 02–03 页（PDF 第 3–4 页）",
     "pages": [3, 4]}
  ]
}
A gallery is inserted at the END of the section that starts with the matched Heading 1,
i.e. right before the next Heading 1 (or at document end for the last section).
The DOCX is modified in place; keep a backup copy before running if needed.
"""
import json
import sys
from pathlib import Path

import docx
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml.ns import qn
from docx.shared import Cm, Pt, RGBColor

DARK = RGBColor(0x1A, 0x1A, 0x1A)
GRAY = RGBColor(0x66, 0x66, 0x66)


def fmt_caption(n, layout):
    caps = layout.get("captions") or {}
    if str(n) in caps:
        return caps[str(n)]
    pat = layout.get("caption")
    if pat:
        off = layout.get("printed_offset")
        try:
            return pat.format(pdf=n, printed=(n - off) if off is not None else n)
        except Exception:  # noqa: BLE001
            pass
    return f"PDF 第 {n} 页"


def make_title(doc, text):
    p = doc.add_paragraph()
    pf = p.paragraph_format
    pf.page_break_before = True
    pf.space_before = Pt(0); pf.space_after = Pt(10)
    pf.keep_with_next = True; pf.line_spacing = 1.2
    r = p.add_run(text)
    r.font.name = "Arial"
    r._element.rPr.rFonts.set(qn("w:eastAsia"), "黑体")
    r.font.size = Pt(12.5); r.font.bold = True; r.font.color.rgb = DARK
    return p


def make_image(doc, img_path: Path, width_cm: float, new_page: bool):
    p = doc.add_paragraph()
    pf = p.paragraph_format
    pf.page_break_before = new_page
    pf.space_before = Pt(0); pf.space_after = Pt(2)
    pf.line_spacing = 1.0; pf.keep_with_next = True
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run = p.add_run()
    run.add_picture(str(img_path), width=Cm(width_cm))
    return p


def make_caption(doc, text):
    style = "图注" if "图注" in [s.name for s in doc.styles] else None
    p = doc.add_paragraph(style=style)
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    pf = p.paragraph_format
    pf.space_before = Pt(0); pf.space_after = Pt(0)
    pf.keep_with_next = False; pf.line_spacing = 1.0
    r = p.add_run(text)
    r.font.size = Pt(9); r.font.color.rgb = GRAY
    return p


def build_elements(doc, gallery, layout, pages_dir: Path, ext: str, width_cm: float):
    els = []
    title = gallery.get("title") or "原刊版面"
    els.append(make_title(doc, title))
    pages = gallery["pages"]
    for i, n in enumerate(pages):
        img = pages_dir / f"{n}.{ext}"
        if not img.exists():
            # try alternative extension
            for alt in ("jpg", "jpeg", "png", "webp"):
                cand = pages_dir / f"{n}.{alt}"
                if cand.exists():
                    img = cand
                    break
        if not img.exists():
            raise FileNotFoundError(img)
        els.append(make_image(doc, img, width_cm, new_page=(i > 0)))
        els.append(make_caption(doc, fmt_caption(n, gallery)))
    return els


def main() -> int:
    if len(sys.argv) != 4:
        print(__doc__)
        return 1
    doc_path, pages_arg, layout_arg = Path(sys.argv[1]), Path(sys.argv[2]), Path(sys.argv[3])
    layout = json.loads(layout_arg.read_text(encoding="utf-8-sig"))
    pages_dir = pages_arg.expanduser().resolve()
    ext = layout.get("page_ext", "jpg")
    width_cm = float(layout.get("width_cm", 15.0))

    doc = docx.Document(str(doc_path))
    h1 = [p for p in doc.paragraphs if p.style.name == "Heading 1"]

    # 1) galleries anchored before the next H1
    for g in layout.get("galleries", []):
        key = g["heading"].strip()
        idx = None
        for i, p in enumerate(h1):
            if p.text.strip() == key:
                idx = i
                break
        if idx is None:
            for i, p in enumerate(h1):
                if key in p.text:
                    idx = i
                    break
        if idx is None:
            print(f"[warn] heading not found, gallery skipped: {key}", file=sys.stderr)
            continue
        anchor = h1[idx + 1] if idx + 1 < len(h1) else None
        els = build_elements(doc, g, layout, pages_dir, ext, width_cm)
        for p in els:
            if anchor is not None:
                anchor._p.addprevious(p._p)

    # 2) front pages: before the first H1
    front = layout.get("front")
    if front:
        anchor = h1[0] if h1 else None
        els = build_elements(doc, front, layout, pages_dir, ext, width_cm)
        for p in els:
            if anchor is not None:
                anchor._p.addprevious(p._p)

    doc.save(str(doc_path))
    print(f"[done] galleries attached -> {doc_path} ({doc_path.stat().st_size / 1024 / 1024:.2f} MB), inline shapes={len(doc.inline_shapes)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
