#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Build a numbered contact sheet to visually verify page count/order/content.

Usage:
    python make_contact_sheet.py pages_dir out_contact.jpg [--cols 8] [--thumb 240]
"""
import argparse
import re
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont


def natkey(p: Path):
    m = re.search(r"(\d+)", p.stem)
    return (0, int(m.group(1))) if m else (1, p.stem)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("pages")
    ap.add_argument("out")
    ap.add_argument("--cols", type=int, default=8)
    ap.add_argument("--thumb", type=int, default=240)
    args = ap.parse_args()

    pages = sorted([p for p in Path(args.pages).iterdir() if p.suffix.lower() in (".jpg", ".jpeg", ".png", ".webp")], key=natkey)
    if not pages:
        print("[error] no images found")
        return 1
    tw = args.thumb
    # use first image aspect for cell height
    with Image.open(pages[0]) as im:
        ratio = im.height / im.width
    th = int(tw * ratio)
    cols = min(args.cols, len(pages))
    rows = (len(pages) + cols - 1) // cols
    label_h = 22
    sheet = Image.new("RGB", (cols * tw, rows * (th + label_h)), "white")
    draw = ImageDraw.Draw(sheet)
    try:
        font = ImageFont.truetype("C:/Windows/Fonts/arial.ttf", 15)
    except Exception:
        font = ImageFont.load_default()
    for idx, p in enumerate(pages):
        im = Image.open(p).convert("RGB")
        im.thumbnail((tw - 8, th - 8))
        cx = (idx % cols) * tw + (tw - im.width) // 2
        cy = (idx // cols) * (th + label_h) + (th - im.height) // 2
        sheet.paste(im, (cx, cy))
        draw.text(((idx % cols) * tw + 6, (idx // cols) * (th + label_h) + th), p.stem, fill=(120, 120, 120), font=font)
    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    sheet.save(out, quality=85)
    print(f"[done] contact sheet {len(pages)} pages -> {out} ({sheet.width}x{sheet.height})")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
