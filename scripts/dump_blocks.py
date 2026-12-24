#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Dump each OCR page as a y/x-sorted block list, as a reading-order scaffold for proofreading.

Usage:
    python dump_blocks.py ocr_dir dumps_dir

Output line format:
    [y=0123 x=0064-0400 c=0.99] text content
"""
import argparse
import json
import re
from pathlib import Path


def natkey(p: Path):
    m = re.search(r"(\d+)", p.stem)
    return (0, int(m.group(1))) if m else (1, p.stem)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("ocr_dir")
    ap.add_argument("dumps_dir")
    args = ap.parse_args()
    ocr_dir = Path(args.ocr_dir).expanduser().resolve()
    out = Path(args.dumps_dir).expanduser().resolve()
    out.mkdir(parents=True, exist_ok=True)
    files = sorted(ocr_dir.glob("page*.json"), key=natkey)
    for f in files:
        j = json.loads(f.read_text(encoding="utf-8"))
        blocks = j.get("blocks", [])
        blocks.sort(key=lambda r: (r.get("top_left_y", 0), r.get("top_left_x", 0)))
        lines = []
        for b in blocks:
            lines.append("[y={:4d} x={:4d}-{:4d} c={:.2f}] {}".format(
                int(b.get("top_left_y", 0)), int(b.get("top_left_x", 0)),
                int(b.get("bottom_right_x", 0)), float(b.get("confidence", 0)), b.get("content", "")))
        name = f.stem.replace("page", "page") + ".txt"
        (out / name).write_text("\n".join(lines), encoding="utf-8")
    print(f"[done] {len(files)} dumps -> {out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
