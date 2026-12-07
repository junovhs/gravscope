"""Build reversible Lightfield luminance repairs from registered DECam and NISP.

Run from the repository root after the Abell 3376 8K masters and studio strips
are built. Coordinates are zero-based from the upper left of the 8K image.
"""
import json
from contextlib import ExitStack
from pathlib import Path

import numpy as np
from astropy.io import fits
from scipy.ndimage import gaussian_filter


WORK = Path("sidequest/.work")
STUDIO = WORK / "studio/abell-3376"
MASTERS = WORK / "abell-3376-double-relic/masters"
PALETTE = WORK / "abell-3376-proof/review/palette.json"
# Full-frame annular residual search, with candidates reviewed in VIS, NISP,
# and DECam. Only confirmed display artifacts are listed.
VIS_RING_CENTERS = [
    (5293, 69), (7125, 143), (2003, 305), (6547, 381), (397, 519),
    (4909, 543), (2853, 559), (6377, 643), (6465, 643), (5173, 793),
    (2515, 811), (175, 859), (3847, 927), (2471, 971), (7037, 977),
    (6831, 981), (6203, 1185), (2769, 1209), (6537, 1221), (3411, 1379),
    (6905, 1423), (4362, 1470), (595, 1481), (733, 1533), (6757, 1607),
    (3298, 1774), (6179, 1849), (4287, 1853), (4388, 1898), (6497, 1915),
    (6397, 1969), (4470, 2011), (7669, 2027), (606, 2057), (5058, 2064),
    (959, 2130), (7145, 2181), (7549, 2183), (5301, 2221), (1577, 2223),
    (4162, 2277), (650, 2311), (6803, 2355), (6719, 2445), (704, 2550),
    (2673, 2565), (5287, 2567), (5491, 2634), (4458, 2665), (6983, 2693),
    (3259, 2831), (3733, 2857), (6529, 2887), (2933, 3111), (4804, 3115),
    (4318, 3138), (2995, 3207), (5423, 3211), (2985, 3271), (6045, 3367),
    (6329, 3523), (925, 3557), (5335, 3579), (2987, 3695), (1487, 3873),
    (3769, 3877), (4857, 4015), (3423, 4079), (215, 4121), (3787, 4179),
    (1027, 4183), (7341, 4221), (6731, 4273), (11, 4277),
]
# The deepest holes have broader rims than the VIS-only rings.
BROAD_REPAIRS = [
    (6521, 2081, 29, 36),
    (1861, 997, 24, 31),
    (64, 3139, 23, 30),
    (3139, 3366, 23, 30),
]
GROUND_GAP = (4272, 3329, 32, 40)
STREAK_GAP = (5639, 896, 28, 36)


def reference(planes, stats, region, bands):
    channels = []
    for band in bands:
        values = planes[band][region].astype(np.float32)
        channels.append((values - stats[band]["floor"]) / stats[band]["white"])
    stack = np.stack(channels)
    valid = np.isfinite(stack)
    count = valid.sum(axis=0)
    # A single filter can contain its own streak. Use the median when all three cover a pixel.
    ordered = np.sort(np.where(valid, stack, np.inf), axis=0)
    median = np.where(count == 3, ordered[1], (ordered[0] + ordered[1]) * 0.5)
    return np.where(count >= 2, np.maximum(median, 0), np.nan)


def streak_gap_reference(planes, stats, region, infrared):
    # The same bright streak crosses both DECam R and Z here. G covers the
    # missing center without that streak. Keep NISP where it has measurements.
    g = planes["G"][region].astype(np.float32)
    light = np.maximum((g - stats["G"]["floor"]) / stats["G"]["white"], 0)
    return np.where(np.isfinite(infrared), infrared, light)


def write_patch(path, changed, lum, detail):
    records = np.empty(changed.sum(), dtype=[("index", "<u4"), ("lum", "<f4"), ("detail", "<f4")])
    records["index"] = np.flatnonzero(changed)
    records["lum"] = lum[changed]
    records["detail"] = detail[changed]
    temporary = path.with_suffix(".partial")
    records.tofile(temporary)
    temporary.replace(path)


def run(studio=STUDIO, masters=MASTERS, remap=None):
    metadata = json.loads((studio / "observation.json").read_text())
    width, height = metadata["parent_pixels"]
    stride = metadata["stripRows"]
    preview_shape = (metadata["height"], metadata["width"])
    factor = height // preview_shape[0]
    assert (height, width) == tuple(n * factor for n in preview_shape)
    stats = json.loads(PALETTE.read_text())["normalization"]
    lum = np.empty((height, width), np.float32)
    detail = np.empty_like(lum)
    for y in range(0, height, stride):
        rows = min(stride, height - y)
        data = np.memmap(studio / "strips" / f"{y}.f32", dtype="<f4", mode="r",
                         shape=(rows, width, 7))
        lum[y:y + rows] = data[..., 3]
        detail[y:y + rows] = data[..., 6]

    with ExitStack() as files:
        bands = ("G", "R", "Z", "Y", "J", "H")
        planes = {b: files.enter_context(fits.open(masters / f"{b}.fits", memmap=True))[0].data[::-1]
                  for b in bands}
        changed = ~np.isfinite(lum)
        for y in range(0, height, stride):
            rows = slice(y, y + stride)
            missing = changed[rows]
            if missing.any():
                fallback = reference(planes, stats, (rows, slice(None)), ("G", "R", "Z"))
                missing &= np.isfinite(fallback)
                lum[rows][missing] = fallback[missing]
                detail[rows][missing] = 0
        filled = int(changed.sum())

        optical_rings = [(x, y, 20, 27) for x, y in VIS_RING_CENTERS]
        regions = optical_rings + BROAD_REPAIRS + [GROUND_GAP, STREAK_GAP]
        for region_spec in regions:
            x, y, inner, outer = remap(region_spec) if remap else region_spec
            size = outer + 5
            y0, y1 = max(0, y - size), min(height, y + size + 1)
            x0, x1 = max(0, x - size), min(width, x + size + 1)
            region = np.s_[y0:y1, x0:x1]
            radius = np.hypot(np.arange(y0, y1)[:, None] - y, np.arange(x0, x1) - x)
            if region_spec == GROUND_GAP:
                fallback = reference(planes, stats, region, ("G", "R", "Z"))
            else:
                fallback = reference(planes, stats, region, ("Y", "J", "H"))
                if region_spec == STREAK_GAP:
                    fallback = streak_gap_reference(planes, stats, region, fallback)
                else:
                    ground = reference(planes, stats, region, ("G", "R", "Z"))
                    fallback = np.where(np.isfinite(fallback), fallback, ground)
            light = lum[region]
            high = detail[region]
            ring = (radius >= outer) & np.isfinite(fallback) & np.isfinite(light)
            sky = np.median(light[ring])
            sky_ref = np.median(fallback[ring])
            # Match the local sky and contrast using the clean surrounding pixels.
            n, d = np.percentile(light[ring], 95) - sky, np.percentile(fallback[ring], 95) - sky_ref
            gain = np.clip(n / max(d, 0.001), 0.4, 2.5)
            replacement = np.maximum(0, sky + gain * (fallback - sky_ref))
            t = np.clip((outer - radius) / (outer - inner), 0, 1)
            weight = t * t * (3 - 2 * t)
            edit = (weight > 0) & np.isfinite(replacement) & np.isfinite(light)
            light[edit] += (weight * (replacement - light))[edit]
            smooth = gaussian_filter(np.where(np.isfinite(replacement), replacement, sky), 1.12)
            high[edit] += (weight * (replacement - smooth - high))[edit]
            changed[region] |= edit

    def blocks(array):
        return array.reshape(preview_shape[0], factor, preview_shape[1], factor)

    preview_changed = blocks(changed).any(axis=(1, 3))
    preview_lum = np.nanmean(blocks(lum).transpose(0, 2, 1, 3)[preview_changed], axis=(1, 2))
    preview_detail = blocks(detail).transpose(0, 2, 1, 3)[preview_changed].mean(axis=(1, 2))
    native_path = studio / "optical-repair-8k.bin"
    preview_path = studio / "optical-repair-preview.bin"
    write_patch(native_path, changed, lum, detail)
    preview = np.empty(preview_shape, np.float32)
    preview[preview_changed] = preview_lum
    preview_high = np.empty_like(preview)
    preview_high[preview_changed] = preview_detail
    write_patch(preview_path, preview_changed, preview, preview_high)
    print(f"{len(regions)} audited regions repaired, "
          f"{filled:,} missing VIS positions filled, {changed.sum():,} total 8K pixels updated")


if __name__ == "__main__":
    run()
