"""Build a sparse, display-only repair from ESO 300-014's working layers."""

import argparse
from pathlib import Path

import numpy as np
from scipy.ndimage import distance_transform_edt


def fill_missing(planes, missing):
    height, width = missing.shape
    nearest = distance_transform_edt(missing, return_distances=False, return_indices=True)
    yy, xx = np.nonzero(missing)
    planes[yy, xx] = planes[tuple(nearest[:, yy, xx])]

    # Solve the four-neighbor average only at missing samples. Keep every
    # measured pixel fixed and use a zero-flux condition at the image edges.
    above, below = np.maximum(yy - 1, 0), np.minimum(yy + 1, height - 1)
    left, right = np.maximum(xx - 1, 0), np.minimum(xx + 1, width - 1)
    for _ in range(180):
        estimate = (
            planes[above, xx] + planes[below, xx]
            + planes[yy, left] + planes[yy, right]
        ) * 0.25
        if np.max(np.abs(estimate - planes[yy, xx]), initial=0) < 1e-6:
            break
        planes[yy, xx] = estimate


def repair(planes):
    height, width, _ = planes.shape
    missing = ~np.isfinite(planes).all(axis=-1)
    corrected = planes.copy()
    fill_missing(corrected, missing)

    changed = missing.copy()
    neutral = np.zeros(missing.shape, dtype=np.float32)
    # The two clipped edge stars have visibly broken color in their inner
    # wings. Keep their VIS structure and fade the unreliable DECam chroma.
    for x, y, rx, ry in [(351, 8, 45, 25), (-4, 1320, 61, 18)]:
        x0, x1 = max(0, x - rx), min(width, x + rx + 1)
        y0, y1 = max(0, y - ry), min(height, y + ry + 1)
        dy, dx = np.ogrid[y0 - y:y1 - y, x0 - x:x1 - x]
        blend = np.clip((1 - np.hypot(dx / rx, dy / ry)) / 0.32, 0, 1)
        blend = (blend * blend * (3 - 2 * blend)).astype(np.float32)
        # A gain-independent neutral marker lets the renderer preserve
        # neutrality even under the user's strong channel gains.
        changed[y0:y1, x0:x1] |= blend > 0
        neutral[y0:y1, x0:x1] = blend
    return changed, corrected, neutral


def write_patch(work):
    import json

    meta = json.loads((work / "observation.json").read_text())
    shape = meta["height"], meta["width"], 4
    planes = np.fromfile(work / "observation.f32", "<f4").reshape(shape)
    changed, corrected, neutral = repair(planes)
    records = np.empty(changed.sum(), dtype=[("index", "<u4"), ("data", "<f4", 5)])
    records["index"] = np.flatnonzero(changed)
    records["data"][:, :4] = corrected[changed]
    records["data"][:, 4] = neutral[changed]
    pending = work / "display-repair.part"
    records.tofile(pending)
    pending.replace(work / "display-repair.bin")
    print(f"Repaired {np.count_nonzero(~np.isfinite(planes[..., 3]))} gaps. Patch covers {len(records)} pixels.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("work", type=Path)
    write_patch(parser.parse_args().work)
