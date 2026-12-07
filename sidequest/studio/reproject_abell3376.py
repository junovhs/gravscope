"""Reproject the cached Euclid VIS strips onto the full 0.10 arcsec output grid."""

from pathlib import Path
import json

from astropy.io import fits
from astropy.wcs import WCS
import numpy as np
from numpy.lib.format import open_memmap
from scipy.ndimage import map_coordinates


root = Path("sidequest/.work/abell-3376-double-relic")
header = fits.Header.fromstring((root / "frame.wcs").read_text(), sep="\n")
frame = WCS(header).celestial
width, height = header["NAXIS1"], header["NAXIS2"]


def homography(source):
    normal = np.array([width / 2, height / 2])
    pts = np.array([[-1, -1], [1, -1], [1, 1], [-1, 1]], float)
    actual = source.world_to_pixel(frame.pixel_to_world(*((pts + 1) * normal).T))
    eq = []
    for (x, y), u, v in zip(pts, *actual):
        eq.extend(
            ([x, y, 1, 0, 0, 0, -x * u, -y * u], [0, 0, 0, x, y, 1, -x * v, -y * v])
        )
    c = np.linalg.solve(eq, np.array(actual).T.ravel())

    def map(x, y):
        a, b = x / normal[0] - 1, y / normal[1] - 1
        den = 1 + c[6] * a + c[7] * b
        return (c[0] * a + c[1] * b + c[2]) / den, (c[3] * a + c[4] * b + c[5]) / den

    xy = np.meshgrid(np.linspace(0, width - 1, 7), np.linspace(0, height - 1, 7))
    err = float(
        np.max(
            np.abs(
                np.array(source.world_to_pixel(frame.pixel_to_world(*xy)))
                - np.array(map(*xy))
            )
        )
    )
    assert err < 0.001
    return map, err


class Tile:
    def __init__(self, r):
        x0, y0, x1, y1 = r["bounds"]
        self.x0 = x0
        self.y0 = y0
        self.h, self.w = r["shape"]
        a = np.memmap(
            root / "source" / (r["name"] + ".bin"),
            mode="r",
            dtype=">f4",
            shape=(y1 - y0, self.w),
        )
        self.a = np.ascontiguousarray(a[:, x0:x1], dtype=np.float32)
        self.good = (np.isfinite(self.a) & (self.a != 0)).astype(np.float32)
        self.a[self.good == 0] = 0
        self.factor = 10 ** (0.4 * (30 - r["magzero"]))
        src = WCS(fits.Header.fromstring(r["wcs"])).celestial
        self.map, self.err = homography(src)
        edge = src.pixel_to_world([x0, x1, x1, x0], [y0, y0, y1, y1])
        yy = frame.world_to_pixel(edge)[1]
        self.y_extent = (yy.min(), yy.max())
        self.name = r["tile"]

    def evaluate(self, x, y):
        sx, sy = self.map(x, y)
        edge = np.minimum(
            np.minimum(sx + 0.01, self.w - 1.0 - sx),
            np.minimum(sy + 0.01, self.h - 1.0 - sy),
        )
        inside = (
            (edge >= 0)
            & (sx >= self.x0)
            & (sy >= self.y0)
            & (sx <= self.x0 + self.a.shape[1] - 1)
            & (sy <= self.y0 + self.a.shape[0] - 1)
        )
        coords = (sy[inside] - self.y0, sx[inside] - self.x0)
        q = map_coordinates(self.good, coords, order=1, prefilter=False)
        v = map_coordinates(self.a, coords, order=1, prefilter=False)
        sample = self.factor * np.divide(v, q, out=np.zeros_like(v), where=q > 0.6)
        return (
            inside,
            sample,
            (
                np.clip((1 + edge[inside]) / 800, 0, 1) * np.clip((q - 0.6) / 0.4, 0, 1)
            ).astype(np.float32),
        )


def sky_offsets(tiles):
    x, y = np.meshgrid(np.arange(0, width, 96), np.arange(0, height, 96))
    sampled = []
    for t in tiles:
        m, v, q = t.evaluate(x, y)
        a = np.full(x.shape, np.nan, np.float32)
        a[m] = np.where(q > 0.15, v, np.nan)
        sampled.append(a)
    n = len(tiles)
    eq = []
    offsets = []
    pairs = {}
    for i in range(n):
        for j in range(i + 1, n):
            a, b = sampled[i], sampled[j]
            good = np.isfinite(a) & np.isfinite(b)
            if good.sum() < 8:
                continue
            delta = float(np.median(b[good] - a[good]))
            weight = min(np.sqrt(good.sum()), 40)
            row = np.zeros(n)
            row[i] = -weight
            row[j] = weight
            eq.append(row)
            offsets.append(weight * delta)
            pairs[f"{tiles[i].name}/{tiles[j].name}"] = [int(good.sum()), delta]
    anchor = np.zeros(n)
    anchor[[t.name for t in tiles].index("102029877")] = 50
    eq.append(anchor)
    offsets.append(0)
    return np.linalg.lstsq(eq, offsets, rcond=None)[0], pairs


def render():
    target = root / "native-vis.npy"
    if target.exists():
        assert np.load(target, mmap_mode="r").shape == (height, width)
        return
    selected = [
        row
        for row in json.loads((root / "plan.json").read_text())
        if row["band"] == "VIS"
    ]
    for row in selected:
        path = root / "source" / (row["name"] + ".bin")
        assert path.stat().st_size == row["data_range"][1] - row["data_range"][0]
    tiles = [Tile(row) for row in selected]
    offsets, _ = sky_offsets(tiles)
    temporary = target.with_suffix(".partial")
    output = open_memmap(temporary, mode="w+", dtype=np.float32, shape=(height, width))
    x = np.arange(width, dtype=np.float64)[None, :]
    for start in range(0, height, 144):
        end = min(start + 144, height)
        y = np.arange(start, end)[:, None]
        sums = np.zeros((end - start, width), dtype=np.float32)
        weights = np.zeros_like(sums)
        for tile, bias in zip(tiles, offsets):
            if tile.y_extent[0] > end or tile.y_extent[1] < start:
                continue
            inside, values, weight = tile.evaluate(x, y)
            sums[inside] += (values - bias) * weight
            weights[inside] += weight
        output[start:end] = np.divide(
            sums, weights, out=np.full_like(sums, np.nan), where=weights > 0
        )
        if start % 1440 == 0:
            print(f"Native VIS {end:,}/{height:,} rows", flush=True)
    output.flush()
    temporary.replace(target)
    print(f"Registered native VIS at {width:,} × {height:,}", flush=True)


if __name__ == "__main__":
    render()
