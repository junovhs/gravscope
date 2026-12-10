"""Check served routes, metadata, redirects and local assets of a coadd deployment."""

from concurrent.futures import ThreadPoolExecutor
from html.parser import HTMLParser
import sys
from urllib.error import HTTPError
from urllib.parse import urldefrag, urljoin, urlsplit
from urllib.request import HTTPRedirectHandler, Request, build_opener, urlopen


ORIGIN = "https://coadd.strangesystems.dev"
PLATES = (
    "/m42", "/galactic-center", "/mrc-0600-399", "/ngc-6365",
    "/abell-3376", "/eso-300-014", "/loki-patera", "/wisea-j060207",
)


class Page(HTMLParser):
    def __init__(self, markup):
        super().__init__()
        self.links = set()
        self.canonical = None
        self.open_graph = {}
        self.feed(markup)

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if attrs.get("rel") == "canonical":
            self.canonical = attrs["href"]
            return
        property_name = attrs.get("property", "")
        if property_name.startswith("og:"):
            self.open_graph[property_name] = attrs["content"]
        self.links.update(attrs[key] for key in ("src", "href", "poster") if attrs.get(key))


class KeepRedirect(HTTPRedirectHandler):
    def redirect_request(self, request, response, code, reason, headers, new_url):
        return None


def check(base):
    targets = set()
    for route in ("/", "/studio", *PLATES):
        with urlopen(base + route, timeout=20) as response:
            assert response.geturl() == base + route, response.geturl()
            markup = response.read().decode("utf-8")
        page = Page(markup)
        assert page.canonical == ORIGIN + route, (route, page.canonical)
        assert page.open_graph.get("og:url") == ORIGIN + route, route
        assert page.open_graph.get("og:site_name") == "coadd", route
        assert "<title>" in markup and "Project Lookback" not in markup, route
        if route == "/":
            assert '<body class="gs coadd-home">' in markup
            assert set(PLATES).issubset(page.links), page.links
            assert "/studio" in page.links and "Files never leave your machine" in markup
            assert "https://github.com/junovhs/gravscope#readme" in page.links
            assert "https://strangesystems.dev" in page.links
        elif route == "/studio":
            assert "data-local-only" in markup and 'id="open-fits"' in markup
            assert any(link.startswith("/assets/studio/studio.js") for link in page.links)
        else:
            assert "<main" in markup and "og:image" in page.open_graph, route
        for link in page.links | {page.open_graph.get("og:image", "")}:
            # Canonical-origin metadata is tested against the same local deployment.
            link = link.removeprefix(ORIGIN)
            resolved = urldefrag(urljoin(base + route, link))[0]
            if urlsplit(resolved).netloc == urlsplit(base).netloc:
                targets.add(resolved)

    no_redirect = build_opener(KeepRedirect)
    for route, destination in (
        ("/spotlights", "/"), ("/spotlights/orion-nebula", "/m42"),
        ("/spotlights/loki-patera", "/loki-patera"),
        ("/deep-dives/io-loki-patera.html", "/loki-patera"),
        ("/lightfield/", "/studio"), ("/docs", None), ("/missing-plate", None),
    ):
        try:
            with no_redirect.open(base + route, timeout=20):
                raise AssertionError(f"{route} unexpectedly returned a successful response")
        except HTTPError as error:
            with error:
                if destination:
                    assert error.code == 301, (route, error.code)
                    assert urljoin(base, error.headers["Location"]) == base + destination
                else:
                    assert error.code == 404, (route, error.code)

    def check_target(target):
        try:
            with urlopen(Request(target, method="HEAD"), timeout=20):
                return None
        except HTTPError as error:
            with error:
                return f"{error.code} {target}"

    with ThreadPoolExecutor(max_workers=12) as executor:
        broken = [result for result in executor.map(check_target, sorted(targets)) if result]
    assert not broken, "\n" + "\n".join(broken)
    print(f"Verified {len(PLATES)} plate routes, Spotlights, Studio, redirects, 404s and {len(targets)} local URLs.")


if __name__ == "__main__":
    check(sys.argv[1].rstrip("/"))
