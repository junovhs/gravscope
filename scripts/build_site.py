#!/usr/bin/env python3
"""Write the shared masthead and footer into every Project Lookback page.

The site stays plain static HTML. This script rewrites only the regions
between these marker comments, in docs/*.html and docs/deep-dives/*.html:

  <!-- gs:mast:start KEY --> ... <!-- gs:mast:end -->     masthead + nav (KEY = current page)
  <!-- gs:foot:start --> ... <!-- gs:foot:end -->         footer

    python3 scripts/build_site.py          # rewrite in place
    python3 scripts/build_site.py --check  # exit 1 if anything is stale
"""
from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

DOCS = Path(__file__).resolve().parent.parent / "docs"
REPO = "https://github.com/junovhs/gravscope"
NAME = "Project Lookback"
CSS_VERSION = "20261206f"

NAV = [("c100", "case-studies.html", "Cosmic 100"), ("search", "live-search.html", "Lens Search"),
       ("images", "gallery.html", "Images"), ("lightfield", "lightfield/", "Lightfield"), ("about", "about.html", "About")]

MARK = ('<svg viewBox="0 0 26 26" aria-hidden="true"><circle cx="13" cy="13" r="12" fill="#14161b" stroke="rgba(255,255,255,.25)"/>'
        '<circle cx="13" cy="13" r="7.4" fill="none" stroke="#f2c879" stroke-width="1.4" stroke-dasharray="13 3 8 2.2" transform="rotate(-24 13 13)"/>'
        '<circle cx="13" cy="13" r="2" fill="#fff"/></svg>')


def mast(key: str, p: str) -> str:
    cur = ' aria-current="page"'
    links = "".join(f'<a href="{p}{href}"{cur if k == key else ""}>{label}</a>' for k, href, label in NAV)
    return ('<a class="skip" href="#main">Skip to content</a>\n<header class="mast">\n <div class="mast-inner">\n'
            f'  <a class="wordmark" href="{p or "./"}" aria-label="{NAME} home">{MARK}<span><small>Project</small><b>Lookback</b></span></a>\n'
            f'  <nav class="links" aria-label="Primary">{links}<a class="ext" href="{REPO}">GitHub</a></nav>\n </div>\n</header>\n')


def foot(p: str) -> str:
    return ('<footer class="foot">\n<div class="foot-inner">\n'
            f' <div><a class="wordmark" href="{p or "./"}">{MARK}<span><small>Project</small><b>Lookback</b></span></a>\n'
            f'  <p>{NAME} is an independent science project built on public data from JWST, Euclid, DECam, MeerKAT and Chandra. '
            'It is not affiliated with NASA, ESA or any observatory.</p></div>\n'
            ' <nav aria-label="Explore"><h2>Explore</h2><ul>'
            f'<li><a href="{p}case-studies.html">The Cosmic 100</a></li><li><a href="{p}live-search.html">Lens Search</a></li>'
            f'<li><a href="{p}gallery.html">Images</a></li><li><a href="{p}about.html">About</a></li></ul></nav>\n'
            ' <nav aria-label="Open records"><h2>Open records</h2><ul>'
            f'<li><a href="{REPO}/blob/main/RESEARCH_LEDGER.md">Research ledger</a></li><li><a href="{p}status.json">Live status feed</a></li>'
            f'<li><a href="{REPO}">Source code</a></li></ul></nav>\n'
            '</div>\n</footer>\n')


def replace(text: str, start_re: str, end: str, fn) -> str:
    pat = re.compile(r"(<!-- " + start_re + r" -->\n?)(.*?)(<!-- " + re.escape(end) + r" -->)", re.S)
    return pat.sub(lambda m: m.group(1) + fn(m) + m.group(3), text)


def build_text(text: str, rel: Path) -> str:
    p = "../" * (len(rel.parts) - 1)
    text = replace(text, r"gs:mast:start \w+", "gs:mast:end", lambda m: mast(re.search(r"start (\w+)", m.group(1)).group(1), p))
    text = replace(text, r"gs:foot:start", "gs:foot:end", lambda m: foot(p))
    return text


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--check", action="store_true")
    args = ap.parse_args()
    targets: dict[Path, str] = {}
    for path in sorted(DOCS.glob("*.html")) + sorted((DOCS / "deep-dives").glob("*.html")):
        targets[path] = build_text(path.read_text(encoding="utf-8"), path.relative_to(DOCS))
    stale = [p for p, t in targets.items() if p.read_text(encoding="utf-8") != t]
    if args.check:
        if stale:
            print("Stale:", ", ".join(str(p.relative_to(DOCS)) for p in stale))
            return 1
        print("Up to date.")
        return 0
    for p in stale:
        p.write_text(targets[p], encoding="utf-8")
    print(f"Rebuilt {len(stale)} file(s).")
    return 0


if __name__ == "__main__":
    sys.exit(main())
