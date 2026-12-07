"""Carry a saved Abell 3376 grade and verified repairs onto a wider grid."""

import argparse
import base64
import json
from pathlib import Path

from astropy.io import fits
from astropy.wcs import WCS
import numpy as np
from scipy.ndimage import map_coordinates

from repair_abell3376 import (
    BROAD_REPAIRS,
    GROUND_GAP,
    STREAK_GAP,
    VIS_RING_CENTERS,
    run,
)

WORK = Path("sidequest/.work")
OBSERVATIONS = {
    "abell-3376": "abell-3376-double-relic",
    "abell-3376-52": "abell-3376-52",
    "abell-3376-60": "abell-3376-60",
}
FULL_HEIGHT = 4320
PREVIEW_WIDTH, PREVIEW_HEIGHT = 1920, 1080
PREVIEW_FACTOR = 4
# Centers of the nine arrows in the annotated full-field revision.
MARKED = [
    (4362, 1470),
    (4287, 1853),
    (4388, 1898),
    (4470, 2011),
    (5058, 2064),
    (4162, 2277),
    (5287, 2567),
    (5491, 2634),
    (4458, 2665),
]


def wcs(folder):
    return WCS(
        fits.Header.fromstring((folder / "8k.wcs").read_text(), sep="\n")
    ).celestial


def remap(grade_file, target):
    grade = json.loads(grade_file.read_text())
    source = OBSERVATIONS.get(grade["target"])
    if not source or grade["maskSize"] != [PREVIEW_WIDTH, PREVIEW_HEIGHT]:
        raise ValueError("Expected a saved Abell 3376 double relic grade.")
    wide = WORK / OBSERVATIONS[target]
    studio = WORK / "studio" / target
    old = wcs(WORK / OBSERVATIONS["abell-3376"] / "masters")
    mask_grid = wcs(WORK / source / "masters")
    new = wcs(wide / "masters")

    def footprint(spec):
        x, y, inner, outer = spec
        sky = old.pixel_to_world([x, x + outer], [FULL_HEIGHT - 1 - y] * 2)
        ax, ay = new.world_to_pixel(sky)
        scale = np.hypot(ax[1] - ax[0], ay[1] - ay[0]) / outer
        return (
            int(np.rint(ax[0])),
            int(np.rint(FULL_HEIGHT - 1 - ay[0])),
            int(np.ceil(inner * scale)),
            int(np.ceil(outer * scale)),
        )

    x = (np.arange(PREVIEW_WIDTH) + 0.5) * PREVIEW_FACTOR - 0.5
    y = FULL_HEIGHT - 1 - ((np.arange(PREVIEW_HEIGHT) + 0.5) * PREVIEW_FACTOR - 0.5)
    ax, ay = mask_grid.world_to_pixel_values(
        *new.pixel_to_world_values(*np.meshgrid(x, y))
    )
    mask_coords = (
        (FULL_HEIGHT - 0.5 - ay) / PREVIEW_FACTOR - 0.5,
        (ax + 0.5) / PREVIEW_FACTOR - 0.5,
    )
    for layer in grade["layers"]:
        if layer["mask"]:
            mask = np.frombuffer(
                base64.b64decode(layer["mask"], validate=True), np.uint8
            ).reshape(PREVIEW_HEIGHT, PREVIEW_WIDTH)
            widened = map_coordinates(
                mask, mask_coords, order=1, prefilter=False, mode="constant", cval=0
            )
            layer["mask"] = base64.b64encode(widened).decode("ascii")
    grade["target"] = target
    studio.mkdir(exist_ok=True, parents=True)
    temporary = studio / "starting-grade.partial"
    temporary.write_text(json.dumps(grade))
    temporary.replace(studio / "starting-grade.json")

    regions = (
        [(x, y, 20, 27) for x, y in VIS_RING_CENTERS]
        + BROAD_REPAIRS
        + [GROUND_GAP, STREAK_GAP]
    )
    pairs = []
    for spec in regions:
        px, py, *_ = spec
        dest = footprint(spec)
        sky = old.pixel_to_world(px, FULL_HEIGHT - 1 - py)
        sky_check = new.pixel_to_world(dest[0], FULL_HEIGHT - 1 - dest[1])
        pairs.append(
            {
                "old_display_xy": [px, py],
                "new_display_xy": list(dest[:2]),
                "new_radii_pixels": list(dest[2:]),
                "sky_j2000_deg": [float(sky.ra.deg), float(sky.dec.deg)],
                "rounding_error_arcsec": float(sky.separation(sky_check).arcsec),
                "user_marked": (px, py) in MARKED,
            }
        )
    assert sum(row["user_marked"] for row in pairs) == len(MARKED)
    (wide / "repair-remap.json").write_text(json.dumps(pairs, indent=2))
    run(studio, wide / "masters", footprint)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("grade", type=Path)
    parser.add_argument(
        "--target", choices=("abell-3376-52", "abell-3376-60"), default="abell-3376-52"
    )
    options = parser.parse_args()
    remap(options.grade, options.target)
