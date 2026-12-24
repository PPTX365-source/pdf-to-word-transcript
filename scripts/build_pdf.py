#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Pack numbered page images into a lossless PDF (JPEG streams kept as-is).

Usage:
    python build_pdf.py pages_dir out.pdf [--title "标题"] [--subject "说明"] [--dpi 150]
"""
import argparse
import re
from pathlib import Path

import img2pdf


def natkey(p: Path):
    m = re.search(r"(\d+)", p.stem)
    return (0, int(m.group(1))) if m else (1, p.stem)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("pages")
    ap.add_argument("out")
    ap.add_argument("--title", default="")
    ap.add_argument("--subject", default="")
    ap.add_argument("--dpi", type=int, default=150)
    args = ap.parse_args()

    pages = sorted([p for p in Path(args.pages).iterdir() if p.suffix.lower() in (".jpg", ".jpeg", ".png")], key=natkey)
    if not pages:
        print("[error] no images found")
        return 1
    layout = img2pdf.get_fixed_dpi_layout_fun((args.dpi, args.dpi))
    kwargs = {"layout_fun": layout, "producer": "pdf-to-word-transcript"}
    if args.title:
        kwargs["title"] = args.title
    if args.subject:
        kwargs["subject"] = args.subject
    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    with open(out, "wb") as f:
        f.write(img2pdf.convert([str(p) for p in pages], **kwargs))
    print(f"[done] {len(pages)} pages -> {out} ({out.stat().st_size / 1024 / 1024:.1f} MB)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
