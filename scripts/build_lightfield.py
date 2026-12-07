#!/usr/bin/env python3
"""Publish the gradient studio (sidequest/studio) as the website's Lightfield at docs/lightfield/.

The site opens on MRC 0600-399; each target opens on its published grade. Only the 1200 px preview data is
published: the ~740 MB of native strips stay local, so native 100% view and 8K export are
local-only.

    python3 scripts/build_lightfield.py
    python3 scripts/build_lightfield.py --check

A grade saved from the local studio ("Save grade") goes in
sidequest/studio/published/<target>.grade.json and is baked in as the default grade.
"""
from __future__ import annotations

import argparse
import json
import re
import shutil
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
STUDIO = ROOT / "sidequest" / "studio"
WORK = ROOT / "sidequest" / ".work" / "studio"
OUT = ROOT / "docs" / "lightfield"
TARGETS = {
    "mrc-0600-399": "MRC 0600-399 · Abell 3376",
    "abell-3376-60": "Abell 3376 · 60′ Double Relic",
    "galactic-center-8k": "Milky Way Galactic Center",
}
DEFAULT = "mrc-0600-399"
VERSION = "2"  # bump to bust caches after republishing

HEAD = """  <meta name="description" content="Lightfield: the browser astrophotography studio used to grade Project Lookback’s images. Multi-wavelength layers, gradient maps, masks and full edit history.">
  <link rel="canonical" href="https://junovhs.github.io/gravscope/lightfield/">
  <meta property="og:type" content="website">
  <meta property="og:site_name" content="Project Lookback">
  <meta property="og:title" content="Lightfield — Astrophotography Studio">
  <meta property="og:description" content="Grade real Euclid, MeerKAT and Chandra data in your browser, starting from the grade behind our MRC 0600-399 image.">
  <meta property="og:url" content="https://junovhs.github.io/gravscope/lightfield/">
  <meta property="og:image" content="https://junovhs.github.io/gravscope/deep-dives/assets/mrc-0600-399/complete-1536.webp">
  <meta name="twitter:card" content="summary_large_image">
"""


def page() -> str:
    html = (STUDIO / "index.html").read_text()
    html = html.replace("<title>Lightfield — Astrophotography Studio</title>",
                        "<title>Lightfield — Astrophotography Studio · Project Lookback</title>\n" + HEAD.rstrip("\n"))
    html = re.sub(r"\?v=[\w-]+", "?v=web-" + VERSION, html)
    html = html.replace("<body>", f'<body data-data-root="data/" data-default-target="{DEFAULT}">', 1)
    html = html.replace(
        '<span>Lightfield<small>ASTROPHOTOGRAPHY STUDIO</small></span></div>',
        '<span>Lightfield<small>ASTROPHOTOGRAPHY STUDIO</small></span>'
        '<a class="back-link" href="../">← Project Lookback</a></div>', 1)

    def options(m: re.Match) -> str:
        keep = [f'<option value="{k}">{label}</option>' for k, label in TARGETS.items()]
        keep.append('<option value="local" hidden>Imported FITS</option>')
        return m.group(1) + "\n        " + "\n        ".join(keep) + "\n      </select>"

    html = re.sub(r'(<select id="observations"[^>]*>).*?</select>', options, html, count=1, flags=re.S)
    html = re.sub(r"\n\s*\n", "\n", html)
    assert 'id="open-fits"' in html and DEFAULT in html
    return html


def web_assets() -> list[Path]:
    return sorted(f for f in STUDIO.iterdir()
                  if f.suffix in {".js", ".css"} or f.name == "credit.schema.json")


def check() -> None:
    assets = web_assets()
    expected = {"index.html", "data"} | {asset.name for asset in assets}
    actual = {path.name for path in OUT.iterdir()}
    issues = [f"Unexpected published file: {name}" for name in sorted(actual - expected)]
    issues += [f"Missing published file: {name}" for name in sorted(expected - actual)]
    if not (OUT / "index.html").is_file() or (OUT / "index.html").read_text() != page():
        issues.append("The published index differs from the canonical studio page")
    for asset in assets:
        live = OUT / asset.name
        if not live.is_file() or live.read_bytes() != asset.read_bytes():
            issues.append(f"Published asset differs from studio source: {asset.name}")
    for target in TARGETS:
        directory = OUT / "data" / target
        for filename in ("observation.json", "observation.f32"):
            if not (directory / filename).is_file():
                issues.append(f"Missing published target data: {target}/{filename}")
        grade = STUDIO / "published" / f"{target}.grade.json"
        published_grade = directory / "published.grade.json"
        if grade.is_file() and (not published_grade.is_file()
                                 or grade.read_bytes() != published_grade.read_bytes()):
            issues.append(f"Published grade differs from studio source: {target}")
    if issues:
        raise SystemExit("\n".join(issues))
    print(f"Verified {len(assets)} assets and {len(TARGETS)} targets in the canonical Lightfield build")


def build() -> None:
    if OUT.exists():
        for child in OUT.iterdir():
            shutil.rmtree(child) if child.is_dir() else child.unlink()
    OUT.mkdir(parents=True, exist_ok=True)
    for asset in web_assets():
        shutil.copy2(asset, OUT / asset.name)
    (OUT / "index.html").write_text(page())
    for key in TARGETS:
        src, dst = WORK / key, OUT / "data" / key
        dst.mkdir(parents=True, exist_ok=True)
        meta = json.loads((src / "observation.json").read_text())
        meta["previewOnly"] = True  # native strips are not published
        (dst / "observation.json").write_text(json.dumps(meta, indent=2, ensure_ascii=False) + "\n")
        shutil.copy2(src / "observation.f32", dst / "observation.f32")
        for name in ("starting-grade.json", "optical-repair-preview.bin"):
            if (src / name).exists():
                shutil.copy2(src / name, dst / name)
        grade = STUDIO / "published" / f"{key}.grade.json"
        if grade.exists():
            json.loads(grade.read_text())
            shutil.copy2(grade, dst / "published.grade.json")
        print(key, "grade:", "published" if grade.exists() else "starting grade only")
    print("wrote", OUT.relative_to(ROOT))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="Check the committed website without rebuilding")
    (check if parser.parse_args().check else build)()
