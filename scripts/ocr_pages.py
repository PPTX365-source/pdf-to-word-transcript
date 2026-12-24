#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Batch OCR page images into a unified block schema.

Usage:
    python ocr_pages.py pages_dir ocr_dir [--engine auto|rapidocr|mediakit|none]

Unified output: ocr/pageN.json
    {"engine": "rapidocr", "blocks": [
        {"top_left_x": 0, "top_left_y": 0, "bottom_right_x": 0, "bottom_right_y": 0,
         "content": "...", "confidence": 0.98}, ...]}
Blocks are raw OCR lines; reading-order reconstruction happens in dump_blocks.py / proofreading.
"""
import argparse
import json
import re
import shutil
import subprocess
import sys
from pathlib import Path

IMG_EXTS = (".jpg", ".jpeg", ".png", ".webp")


def natkey(p: Path):
    m = re.search(r"(\d+)", p.stem)
    return (0, int(m.group(1))) if m else (1, p.stem)


def pick_engine(name: str) -> str:
    if name != "auto":
        return name
    if shutil.which("mediakit-cli"):
        return "mediakit"
    try:
        import rapidocr_onnxruntime  # noqa: F401

        return "rapidocr"
    except Exception:  # noqa: BLE001
        return "none"


def run_mediakit(img: Path) -> list[dict]:
    proc = subprocess.run(
        ["mediakit-cli", "image", "image-ocr", "--image-url", str(img)],
        capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=180,
    )
    out = (proc.stdout or "").strip()
    if not out:
        raise RuntimeError(f"mediakit empty stdout: {(proc.stderr or '')[:200]}")
    try:
        data = json.loads(out)
    except json.JSONDecodeError:
        i, j = out.find("{"), out.rfind("}")
        data = json.loads(out[i : j + 1])
    blocks = []
    for r in data.get("ocr_result", []) or []:
        blocks.append({
            "top_left_x": int(r.get("top_left_x", 0)),
            "top_left_y": int(r.get("top_left_y", 0)),
            "bottom_right_x": int(r.get("bottom_right_x", 0)),
            "bottom_right_y": int(r.get("bottom_right_y", 0)),
            "content": str(r.get("content", "")),
            "confidence": float(r.get("confidence", 0)),
        })
    return blocks


class RapidOCRRunner:
    def __init__(self):
        from rapidocr_onnxruntime import RapidOCR

        self.engine = RapidOCR()

    def __call__(self, img: Path) -> list[dict]:
        res = self.engine(str(img))
        if isinstance(res, tuple):
            res = res[0]
        blocks = []
        if res is None:
            return blocks
        # v1: list of [box, text, score]; v2: object with .boxes/.txts/.scores
        if hasattr(res, "boxes"):
            rows = zip(res.boxes, res.txts, res.scores)
        else:
            rows = res
        for box, text, score in rows:
            xs = [float(p[0]) for p in box]
            ys = [float(p[1]) for p in box]
            blocks.append({
                "top_left_x": int(min(xs)),
                "top_left_y": int(min(ys)),
                "bottom_right_x": int(max(xs)),
                "bottom_right_y": int(max(ys)),
                "content": str(text),
                "confidence": float(score),
            })
        return blocks


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("pages")
    ap.add_argument("ocr_out")
    ap.add_argument("--engine", default="auto", choices=["auto", "rapidocr", "mediakit", "none"])
    ap.add_argument("--resume", action="store_true", help="skip pages that already have json")
    args = ap.parse_args()

    pages_dir = Path(args.pages).expanduser().resolve()
    out_dir = Path(args.ocr_out).expanduser().resolve()
    out_dir.mkdir(parents=True, exist_ok=True)
    pages = sorted([p for p in pages_dir.iterdir() if p.suffix.lower() in IMG_EXTS], key=natkey)
    if not pages:
        print("[error] no images found")
        return 1
    engine = pick_engine(args.engine)
    print(f"[info] {len(pages)} pages, engine={engine}")
    if engine == "none":
        print("[hint] no OCR engine available. Install rapidocr: python -m pip install rapidocr_onnxruntime")
        return 0

    runner = None
    if engine == "rapidocr":
        runner = RapidOCRRunner()

    done = failed = 0
    for p in pages:
        dest = out_dir / f"page{p.stem}.json"
        if args.resume and dest.exists() and dest.stat().st_size > 10:
            done += 1
            continue
        try:
            blocks = runner(p) if engine == "rapidocr" else run_mediakit(p)
            dest.write_text(json.dumps({"engine": engine, "blocks": blocks}, ensure_ascii=False, indent=1), encoding="utf-8")
            done += 1
            print(f"  {p.name}: {len(blocks)} blocks")
        except Exception as e:  # noqa: BLE001
            failed += 1
            print(f"[fail] {p.name}: {e}", file=sys.stderr)
    print(f"[done] ocr {done}/{len(pages)} -> {out_dir}, failed={failed}")
    return 0 if failed == 0 else 2


if __name__ == "__main__":
    raise SystemExit(main())
