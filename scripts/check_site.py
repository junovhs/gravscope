#!/usr/bin/env python3
"""Verify Gravscope public site HTML links, assets, unified shell, and social cards."""
from __future__ import annotations

import argparse
import re
import sys
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urlparse

SITE_ORIGIN = "https://junovhs.github.io/gravscope/"


class PageInspector(HTMLParser):
    def __init__(self) -> None:
        super().__init__()
        self.links: list[str] = []
        self.srcs: list[str] = []
        self.meta: dict[str, str] = {}
        self.stylesheets: list[str] = []
        self.canonical: str = ""
        self.nav_hrefs: list[str] = []
        self._in_nav = False

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        d = {k: (v or "") for k, v in attrs}
        if tag == "nav" and "links" in d.get("class", "").split():
            self._in_nav = True
        if tag == "a" and "href" in d:
            self.links.append(d["href"])
            if self._in_nav:
                self.nav_hrefs.append(d["href"])
        if tag == "link" and "href" in d:
            self.links.append(d["href"])
            if d.get("rel") == "stylesheet":
                self.stylesheets.append(d["href"])
            if d.get("rel") == "canonical":
                self.canonical = d["href"]
        if tag in ("img", "script", "source") and "src" in d:
            self.srcs.append(d["src"])
        if tag == "meta":
            key = d.get("property") or d.get("name")
            if key and "content" in d:
                self.meta[key] = d["content"]

    def handle_endtag(self, tag: str) -> None:
        if tag == "nav":
            self._in_nav = False


def check_local_ref(docs_dir: Path, page_path: Path, ref: str) -> str | None:
    if not ref or ref.startswith(("#", "http://", "https://", "mailto:", "data:", "javascript:")):
        return None
    clean = ref.split("#", 1)[0].split("?", 1)[0]
    if not clean:
        return None
    target = (page_path.parent / clean).resolve()
    if clean.endswith("/") or target.is_dir():
        if not (target / "index.html").exists():
            return f"missing directory index for {ref}"
        return None
    if not target.exists():
        return f"broken local ref: {ref}"
    return None


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--root", default="docs", help="Path to docs directory")
    parser.add_argument("--strict-redesign", action="store_true", help="Require unified site.css, nav, and OG/Twitter cards on all public pages")
    args = parser.parse_args()

    docs_dir = Path(args.root).resolve()
    css_path = docs_dir / "site.css"
    errors: list[str] = []

    if not css_path.exists():
        errors.append("docs/site.css does not exist")
    else:
        css_text = css_path.read_text(encoding="utf-8")
        if css_text.count("{") != css_text.count("}"):
            errors.append("docs/site.css has unbalanced braces")

    pages = sorted(docs_dir.glob("*.html")) + sorted((docs_dir / "deep-dives").glob("*.html"))
    for page in pages:
        rel = page.relative_to(docs_dir).as_posix()
        text = page.read_text(encoding="utf-8")
        insp = PageInspector()
        insp.feed(text)

        for ref in insp.links + insp.srcs:
            err = check_local_ref(docs_dir, page, ref)
            if err:
                errors.append(f"{rel}: {err}")

        if args.strict_redesign and rel != "how-it-works.html":
            if not any("site.css" in s for s in insp.stylesheets):
                errors.append(f"{rel}: missing site.css stylesheet")
            for req_meta in ("og:title", "og:description", "og:image", "og:url", "twitter:card"):
                if not insp.meta.get(req_meta):
                    errors.append(f"{rel}: missing meta {req_meta}")
            if not insp.canonical or not insp.canonical.startswith(SITE_ORIGIN):
                errors.append(f"{rel}: missing or invalid rel=canonical link")
            og_img = insp.meta.get("og:image", "")
            if og_img.startswith(SITE_ORIGIN):
                img_rel = og_img[len(SITE_ORIGIN):]
                if not (docs_dir / img_rel).exists():
                    errors.append(f"{rel}: og:image asset does not exist: {img_rel}")
            if not any("about.html" in h for h in insp.nav_hrefs):
                errors.append(f"{rel}: primary nav missing about.html link")

    if errors:
        print("SITE CHECK FAILED:")
        for e in errors:
            print("  -", e)
        return 1
    print(f"SITE CHECK OK: verified {len(pages)} HTML pages and docs/site.css.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
