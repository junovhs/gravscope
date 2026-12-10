"""Export the coadd Pages site from the public plates and canonical Studio mirror."""

import argparse
from hashlib import sha256
from html import escape
from pathlib import Path
import re
from shutil import copyfile


ROOT = Path(__file__).resolve().parents[1]
DOCS = ROOT / "docs"
PLATES = DOCS / "deep-dives"
STUDIO = DOCS / "lightfield"
ORIGIN = "https://coadd.strangesystems.dev"
LEGACY_ORIGIN = "https://junovhs.github.io/gravscope"
README = "https://github.com/junovhs/gravscope#readme"
UMBRELLA = "https://strangesystems.dev"
MAX_ASSET_SIZE = 25 * 1024 * 1024
RENAMED_PLATES = {"orion-nebula": "m42", "io-loki-patera": "loki-patera"}
RESERVED = {"index", "404", "studio", "spotlights", "docs", "assets"}

NAV = f"""<header class="mast">
  <div class="mast-inner">
    <a class="wordmark" href="/">coadd</a>
    <nav class="links" aria-label="Primary">
      <a href="/studio">Studio</a>
      <a href="{README}">GitHub</a>
    </nav>
  </div>
</header>"""
FOOT = f"""<footer class="foot">
  <div class="foot-inner"><a href="{UMBRELLA}">strangesystems.dev</a></div>
</footer>"""
INTRO = "coadd is an open-source astrophotography development tool that runs locally in your browser."
CARD = re.compile(r'<a class="work(?: wide)?" href="deep-dives/([a-z0-9-]+)\.html">(.*?)</a>', re.S)
ASSET_URL = re.compile(r"""(["'`])(?:deep-dives/|\./)?assets/""")


def metadata(title, description, route, image=None):
    canonical = ORIGIN + route
    tags = [
        f"<title>{escape(title)}</title>",
        f'<meta name="description" content="{escape(description)}">',
        f'<link rel="canonical" href="{canonical}">',
        '<meta property="og:type" content="website">',
        '<meta property="og:site_name" content="coadd">',
        f'<meta property="og:title" content="{escape(title)}">',
        f'<meta property="og:description" content="{escape(description)}">',
        f'<meta property="og:url" content="{canonical}">',
    ]
    if image:
        tags.extend([
            f'<meta property="og:image" content="{ORIGIN}{image}">',
            '<meta name="twitter:card" content="summary_large_image">',
        ])
    return "\n".join(tags)


def shell(head, main, body_class="gs"):
    return f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="theme-color" content="#07080b">
{head}
<link rel="stylesheet" href="/assets/site.css">
</head>
<body class="{body_class}">
<a class="skip" href="#main">Skip to content</a>
{NAV}
{main}
{FOOT}
</body>
</html>
"""


def render_home(cards, slugs):
    grid = []
    for index, (old, body) in enumerate(cards):
        if index < 3:
            body = body.replace('loading="lazy"', 'loading="eager"', 1)
        slug = slugs[old]
        grid.append(f'<a class="work" href="/{slug}" id="{slug}">{body}</a>')
    grid = ASSET_URL.sub(r"\1/assets/plates/", "\n".join(grid))
    head = metadata(
        "coadd · Spotlights", f"{INTRO} Files never leave your machine.", "/",
        "/assets/plates/orion-nebula/complete-1536.webp",
    )
    head += """
<style>
  .coadd-home .mast-inner { flex-direction: row; align-items: center; padding-top: 0; }
  .coadd-home .mast nav { margin: 0; padding: 0; }
  .coadd-home .spotlight-intro {
    display: grid;
    grid-template-columns: minmax(0, 1fr) minmax(0, 28rem);
    align-items: center;
    gap: 1.5rem clamp(2rem, 4vw, 5rem);
    padding-block: clamp(2rem, 4vw, 3.5rem) clamp(1.5rem, 3vw, 2.5rem);
  }
  .spotlight-intro h1 { font-size: clamp(2.5rem, 1.75rem + 3vw, 4rem); }
  .spotlight-intro p { color: var(--lb-text-2); margin-top: .55rem; }
  .spotlight-intro .spotlight-studio {
    border-inline-start: 1px solid var(--lb-line);
    padding-inline-start: 1.5rem;
  }
  .spotlight-intro .spotlight-studio p { margin-top: 0; }
  .spotlight-intro .spotlight-action {
    display: inline-flex;
    align-items: center;
    gap: .65rem;
    margin-top: .85rem;
    padding: .45rem .85rem;
    border: 1px solid var(--lb-line);
    border-radius: 4px;
    color: var(--lb-text);
    text-decoration: none;
    font-size: .9rem;
    font-weight: 600;
  }
  .spotlight-intro .spotlight-action:hover { border-color: var(--lb-gold); color: var(--lb-gold); }
  @media (max-width: 720px) {
    .coadd-home .spotlight-intro { grid-template-columns: 1fr; gap: 1.15rem; }
    .spotlight-intro .spotlight-studio { border: 0; padding: 0; }
  }
  .coadd-home .section.spotlight-grid { padding-top: 0; }
</style>"""
    return shell(head, f"""<main id="main">
  <header class="wrap spotlight-intro">
    <div>
      <h1>Spotlights</h1>
      <p>Astronomy plates made from public telescope observations.</p>
    </div>
    <div class="spotlight-studio">
      <p>{INTRO} Files never leave your machine.</p>
      <a class="spotlight-action" href="/studio">Open Studio <span aria-hidden="true">→</span></a>
    </div>
  </header>
  <section class="section tight spotlight-grid" aria-label="Spotlight plates">
    <div class="wrap"><div class="works spots">{grid}</div></div>
  </section>
</main>""", body_class="gs coadd-home")


def render_plate(source, slug, slugs, large_downloads, viewer_scripts):
    page = (PLATES / f"{source}.html").read_text(encoding="utf-8")
    page = re.sub(r'<header class="mast">.*?</header>', lambda _: NAV, page, count=1, flags=re.S)
    page = re.sub(r'<footer class="foot">.*?</footer>', lambda _: FOOT, page, count=1, flags=re.S)
    page = re.sub(
        r'(href="|content=")' + re.escape(LEGACY_ORIGIN + "/") + r'deep-dives/[a-z0-9-]+\.html"',
        lambda match: f'{match[1]}{ORIGIN}/{slug}"',
        page,
    )
    page = page.replace(f"{LEGACY_ORIGIN}/deep-dives/assets/", f"{ORIGIN}/assets/plates/")
    page = ASSET_URL.sub(r"\1/assets/plates/", page)
    for name in ("vendor/", "io-loki-patera.css", "wisea-j060207.css"):
        page = page.replace(f'"{name}', f'"/assets/plates/{name}')
    for name, asset in viewer_scripts.items():
        page = re.sub(rf'src="{re.escape(name)}(?:\?[^"]*)?"', f'src="/assets/plates/{asset}"', page)
    page = page.replace("../gs.css", "/assets/site.css")
    page = page.replace("../story-viewer.js", "/assets/story-viewer.js")
    if 'property="og:site_name"' not in page:
        page = page.replace("</head>", '<meta property="og:site_name" content="coadd">\n</head>', 1)
    for filename in large_downloads:
        page = page.replace(
            f'href="/assets/plates/{filename}"',
            f'href="https://raw.githubusercontent.com/junovhs/gravscope/main/docs/deep-dives/assets/{filename}"',
        )
    for old, new in slugs.items():
        page = re.sub(rf'href="{old}\.html(?=["?#])', f'href="/{new}', page)
        page = page.replace(f"../gallery.html#{old}", f"/#{new}")
    for filename in ("gallery.html", "case-studies.html", "index.html"):
        page = page.replace(f'href="../{filename}"', 'href="/"')
    page = re.sub(r'href="\.\./lightfield/(?:\?[^"]*)?"', 'href="/studio"', page)
    page = page.replace(">Lightfield</a>", ">coadd</a>")
    page = page.replace("—Gravscope’s browser-native astrophotography studio—", "")
    return page.replace("Project Lookback", "coadd").replace("Gravscope", "coadd")


def studio_page():
    page = (STUDIO / "index.html").read_text(encoding="utf-8")
    page = page.replace(
        "<title>Studio · coadd</title>",
        metadata("Studio · coadd", "Develop astronomical FITS files locally in your browser.", "/studio"),
    )
    page = page.replace("<body>", "<body data-local-only>")
    return re.sub(r'(href|src)="(?=(?:studio\.|credit\.schema))', r'\1="/assets/studio/', page)


def copy_tree(source, destination, max_size):
    oversized = set()
    for path in sorted(source.rglob("*")):
        if not path.is_file():
            continue
        relative = path.relative_to(source)
        if path.stat().st_size > max_size:
            oversized.add(relative.as_posix())
            continue
        target = destination / relative
        target.parent.mkdir(parents=True, exist_ok=True)
        copyfile(path, target)
    return oversized


def build(output):
    if output.exists() and any(output.iterdir()):
        raise ValueError(f"Output directory must be empty: {output}")
    output.mkdir(parents=True, exist_ok=True)
    cards = CARD.findall((DOCS / "case-studies.html").read_text(encoding="utf-8"))
    slugs = {source: RENAMED_PLATES.get(source, source) for source, _ in cards}
    if not slugs or len(set(slugs.values())) != len(cards) or RESERVED.intersection(slugs.values()):
        raise ValueError("The Spotlight index contains missing, duplicate or reserved plate routes")
    if set(slugs) != {path.stem for path in PLATES.glob("*.html")}:
        raise ValueError("Each plate must have exactly one card in the Spotlight index")

    asset_dir = output / "assets"
    plate_dir = asset_dir / "plates"
    large_downloads = copy_tree(PLATES / "assets", plate_dir, MAX_ASSET_SIZE)
    copy_tree(PLATES / "vendor", plate_dir / "vendor", MAX_ASSET_SIZE)
    viewer_scripts = {}
    for path in sorted(PLATES.iterdir()):
        if path.suffix == ".js":
            # The standalone viewers resolve their media against the document URL.
            script = ASSET_URL.sub(r"\1/assets/plates/", path.read_text(encoding="utf-8"))
            content = script.encode("utf-8")
            version = sha256(content).hexdigest()[:12]
            asset = f"{path.stem}.{version}.js"
            (plate_dir / asset).write_bytes(content)
            viewer_scripts[path.name] = asset
        elif path.suffix == ".css":
            copyfile(path, plate_dir / path.name)
    for source, destination in (("gs.css", "site.css"), ("story-viewer.js", "story-viewer.js")):
        copyfile(DOCS / source, asset_dir / destination)

    studio_dir = asset_dir / "studio"
    studio_dir.mkdir()
    for path in sorted(STUDIO.iterdir()):
        if path.suffix in {".css", ".js", ".json"}:
            copyfile(path, studio_dir / path.name)

    pages = {
        slug: render_plate(old, slug, slugs, large_downloads, viewer_scripts)
        for old, slug in slugs.items()
    }
    pages["index"] = render_home(cards, slugs)
    pages["studio"] = studio_page()
    pages["404"] = shell(
        "<title>Page not found · coadd</title>",
        '<main id="main" class="wrap"><h1>Page not found</h1><p><a href="/">Spotlights</a></p></main>',
    )
    for slug, page in pages.items():
        (output / f"{slug}.html").write_text(page, encoding="utf-8")

    redirects = {
        "/spotlights": "/", "/spotlights/": "/", "/case-studies.html": "/",
        "/gallery.html": "/", "/lightfield": "/studio", "/lightfield/": "/studio",
    }
    for old, slug in slugs.items():
        redirects[f"/deep-dives/{old}.html"] = f"/{slug}"
        redirects[f"/deep-dives/{old}"] = f"/{slug}"
        for alias in {old, slug}:
            for suffix in ("", "/", ".html"):
                redirects[f"/spotlights/{alias}{suffix}"] = f"/{slug}"
        if old != slug:
            redirects[f"/{old}"] = f"/{slug}"
    (output / "_redirects").write_text(
        "".join(f"{route} {target} 301\n" for route, target in sorted(redirects.items())),
        encoding="utf-8",
    )
    print(f"Built {len(slugs)} plates, the Spotlights grid and Studio in {output}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path, help="empty directory for the Cloudflare Pages upload")
    build(parser.parse_args().output)
