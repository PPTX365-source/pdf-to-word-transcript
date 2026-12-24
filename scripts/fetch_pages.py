#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Download flipbook page images (or rasterise a scanned PDF) into pages/1..N.ext

Usage:
    python fetch_pages.py --manifest flipbook.json --out pages
    python fetch_pages.py --url-pattern "http://host/book/files/mobile/{n}.jpg" --count 31 --out pages
    python fetch_pages.py --pdf scanned.pdf --out pages --dpi 150
"""
import argparse
import json
import sys
import time
import urllib.request
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0 Safari/537.36"


def download_one(url: str, dest: Path, retries: int = 3) -> tuple[int, int]:
    last_err = None
    for attempt in range(retries):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": UA})
            with urllib.request.urlopen(req, timeout=60) as r:
                data = r.read()
            if len(data) < 1024:
                raise ValueError(f"too small ({len(data)} bytes)")
            if data[:2] != b"\xff\xd8" and not data[:8].startswith(b"\x89PNG") and data[:4] != b"RIFF":
                raise ValueError("not a JPEG/PNG/WebP payload")
            dest.write_bytes(data)
            return len(data), 0
        except Exception as e:  # noqa: BLE001
            last_err = e
            time.sleep(1.5 * (attempt + 1))
    print(f"[fail] {url}: {last_err}", file=sys.stderr)
    return 0, 1


def run_fetch(pattern: str, count: int, out: Path, workers: int = 6) -> int:
    out.mkdir(parents=True, exist_ok=True)
    ext = Path(pattern.format(n=1)).suffix or ".jpg"
    jobs = [(pattern.format(n=i), out / f"{i}{ext}") for i in range(1, count + 1)]
    ok = bad = 0
    with ThreadPoolExecutor(max_workers=workers) as ex:
        futs = {ex.submit(download_one, u, p): (u, p) for u, p in jobs}
        for fut in as_completed(futs):
            n, err = fut.result()
            if err:
                bad += 1
            else:
                ok += 1
    total_mb = sum(p.stat().st_size for _, p in jobs if p.exists()) / 1024 / 1024
    print(f"[done] {ok}/{count} pages -> {out} ({total_mb:.1f} MB), failed={bad}")
    return 0 if bad == 0 else 4


def run_pdf(pdf_path: Path, out: Path, dpi: int) -> int:
    import pymupdf

    out.mkdir(parents=True, exist_ok=True)
    doc = pymupdf.open(str(pdf_path))
    zoom = dpi / 72.0
    mat = pymupdf.Matrix(zoom, zoom)
    n = 0
    for i, page in enumerate(doc, start=1):
        pix = page.get_pixmap(matrix=mat, alpha=False)
        dest = out / f"{i}.png"
        pix.save(str(dest))
        n += 1
    print(f"[done] rasterised {n} pages from {pdf_path.name} at {dpi} dpi -> {out}")
    return 0


def main() -> int:
    ap = argparse.ArgumentParser()
    src = ap.add_mutually_exclusive_group(required=True)
    src.add_argument("--manifest", help="flipbook.json produced by probe_flipbook.py")
    src.add_argument("--url-pattern", help="image URL template containing {n}")
    src.add_argument("--pdf", help="local scanned PDF to rasterise")
    ap.add_argument("--count", type=int, default=0, help="page count for --url-pattern")
    ap.add_argument("--out", required=True)
    ap.add_argument("--dpi", type=int, default=150, help="dpi for --pdf rasterisation")
    ap.add_argument("--workers", type=int, default=6)
    args = ap.parse_args()
    out = Path(args.out).expanduser().resolve()

    if args.manifest:
        m = json.loads(Path(args.manifest).read_text(encoding="utf-8"))
        pattern = m["image_url_pattern"]
        count = int(m["total_pages"])
        return run_fetch(pattern, count, out, args.workers)
    if args.url_pattern:
        if not args.count:
            print("[error] --count is required with --url-pattern", file=sys.stderr)
            return 1
        return run_fetch(args.url_pattern, args.count, out, args.workers)
    return run_pdf(Path(args.pdf).expanduser().resolve(), out, args.dpi)


if __name__ == "__main__":
    raise SystemExit(main())
