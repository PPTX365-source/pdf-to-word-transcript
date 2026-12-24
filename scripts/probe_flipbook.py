#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Probe an online flipbook (Flip PDF / 电子刊) or a local mirror folder.

Usage:
    python probe_flipbook.py <http(s)-url | local-folder | local-index.html> [-o flipbook.json]

Output (JSON, also printed):
    kind, source, base_url, total_pages, image_dir, image_ext,
    image_url_pattern, has_search_text, title
"""
import argparse
import json
import re
import sys
import urllib.parse
import urllib.request
from pathlib import Path

UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0 Safari/537.36"


def to_base(source: str) -> str:
    """Return a base URL (ending with '/') for an http URL or a local folder/index.html."""
    s = source.strip()
    if s.lower().startswith(("http://", "https://")):
        s = s.split("#", 1)[0]
        if s.endswith(".html") or s.endswith("/"):
            s = s.rsplit("/", 1)[0] + "/"
        else:
            s += "/"
        return s
    p = Path(s).expanduser().resolve()
    if p.is_file():
        p = p.parent
    return p.as_uri().rstrip("/") + "/"


def fetch(url: str, timeout: int = 25) -> bytes:
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return r.read()


def try_fetch(url: str, timeout: int = 20):
    try:
        return fetch(url, timeout)
    except Exception:
        return None


def parse_config(js: str) -> dict:
    out = {}

    def grab(key):
        m = re.search(r'"%s"\s*:\s*"([^"]*)"' % re.escape(key), js)
        if not m:
            m = re.search(r"'%s'\s*:\s*'([^']*)'" % re.escape(key), js)
        return m.group(1) if m else None

    tp = grab("totalPageCount")
    if tp and tp.strip().isdigit():
        out["total_pages"] = int(tp.strip())
    for k in ("largePath", "normalPath", "thumbPath", "searchTextJS", "searchPositionJS", "bookTitle", "title"):
        v = grab(k)
        if v:
            out[k] = v
    return out


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("source", help="flipbook URL or local mirror directory / index.html")
    ap.add_argument("-o", "--out", default="", help="write manifest json to this path")
    args = ap.parse_args()

    base = to_base(args.source)
    index_bytes = try_fetch(base + "index.html")
    if index_bytes is None and "/" in args.source.rstrip("/"):
        # maybe the URL itself is an entry html, e.g. index.html?page=1
        pass
    html = (index_bytes or b"").decode("utf-8", errors="ignore")
    if not html:
        print(f"[error] cannot read index.html from {base}", file=sys.stderr)
        return 1

    markers = ["flipbook", "FlipPDF", "flip-pdf", "mobile/javascript/config.js", "filePath", "fileName"]
    if not any(m.lower() in html.lower() for m in markers):
        print("[warn] page does not look like a Flip PDF flipbook; will still try config.js", file=sys.stderr)

    title_m = re.search(r"<title[^>]*>(.*?)</title>", html, flags=re.I | re.S)
    title = re.sub(r"\s+", " ", title_m.group(1)).strip() if title_m else ""

    config = {}
    config_js = ""
    for cand in ("mobile/javascript/config.js", "javascript/config.js", "config.js"):
        b = try_fetch(base + cand)
        if b:
            config_js = b.decode("utf-8", errors="ignore")
            config = parse_config(config_js)
            break

    total = config.get("total_pages")
    if not total:
        # fall back: scan for N.jpg references in config or HTML
        ns = [int(x) for x in re.findall(r"(?:files/[A-Za-z0-9_\-/]+/)?(\d+)\.(?:jpe?g|png|webp)", config_js or html)]
        if ns:
            total = max(ns)
    if not total:
        print("[error] totalPageCount not found; not a recognised flipbook or config.js unreachable", file=sys.stderr)
        return 2

    has_search = False
    for cand in ("mobile/javascript/search_config.js", "mobile/javascript/text_position[1].js", "files/search"):
        if try_fetch(base + urllib.parse.quote(cand, safe="/")) is not None:
            has_search = True
            break
    if config.get("searchTextJS"):
        has_search = True

    # candidate image directories, priority order
    cands = []
    for k in ("largePath", "normalPath"):
        v = config.get(k)
        if v:
            v = v if v.endswith("/") else v + "/"
            if v not in cands:
                cands.append(v)
    for d in ("files/page/", "files/large/", "files/mobile/", "files/normal/"):
        if d not in cands:
            cands.append(d)

    chosen = None
    for d in cands:
        for ext in ("jpg", "jpeg", "png", "webp"):
            u1 = urllib.parse.urljoin(base, f"{d}1.{ext}")
            uN = urllib.parse.urljoin(base, f"{d}{total}.{ext}")
            if try_fetch(u1) is not None and try_fetch(uN) is not None:
                chosen = (d, ext)
                break
        if chosen:
            break

    if not chosen:
        print("[error] page images not found in any candidate directory. "
              "Open the flipbook in a browser, inspect the first page image URL and pass it via fetch_pages.py --url-pattern.",
              file=sys.stderr)
        return 3

    img_dir, ext = chosen
    pattern = urllib.parse.urljoin(base, img_dir) + "{n}." + ext
    manifest = {
        "kind": "flipbook",
        "source": args.source,
        "base_url": base,
        "total_pages": total,
        "image_dir": img_dir,
        "image_ext": ext,
        "image_url_pattern": pattern,
        "has_search_text": has_search,
        "title": config.get("bookTitle") or title,
    }
    text = json.dumps(manifest, ensure_ascii=False, indent=2)
    print(text)
    if args.out:
        outp = Path(args.out)
        outp.parent.mkdir(parents=True, exist_ok=True)
        outp.write_text(text, encoding="utf-8")
        print(f"[saved] {outp}", file=sys.stderr)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
