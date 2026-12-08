"""Deterministic cutout image-quality and artifact pre-filter for 224x224 JWST RGB PNGs.

This module is strictly a data-integrity / coverage-mask QC filter (not a lens
detector or morphology ranker). It flags three reproducible cutout defects seen
in Dima et al. (Zenodo 19147582) RGB PNGs:

1. ``missing_band_stripe``: sharp vertical or horizontal mosaic / chip-gap seams
   where one NIRCam filter drops out across a full-span strip.
2. ``magenta_saturation_mask``: vivid mid-band-dropout magenta/purple saturation
   or bad-pixel mask patches (high R and B with collapsed G, physically absent
   in smooth continuum galaxies).
3. ``dead_support_border``: large near-zero black missing-coverage regions.
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Iterable

import numpy as np
from PIL import Image


@dataclass(frozen=True, slots=True)
class CutoutQCResult:
    passed: bool
    reasons: tuple[str, ...]
    metrics: dict[str, float]


def _stripe_metrics(arr: np.ndarray) -> tuple[float, float]:
    """Return (max_seam_step, single_channel_dropout_frac) across columns and rows."""
    h, w, _ = arr.shape
    max_step = 0.0
    max_drop_frac = 0.0

    for axis in (0, 1):
        # Median RGB along each column (axis=0) or row (axis=1)
        med = np.median(arr, axis=axis)  # (N, 3)
        # Step jump across a 3-pixel window to ignore 1px noise while catching sharp seams
        if med.shape[0] > 8:
            # Trim 2px outer border in case of rendering frame
            inner = med[2:-2]
            step = np.max(np.abs(inner[3:] - inner[:-3]))
            max_step = max(max_step, float(step))

            # Missing-channel strip: one channel near zero while another is clearly elevated
            cmin = np.min(inner, axis=1)
            cmax = np.max(inner, axis=1)
            drop = (cmin <= 10.0) & ((cmax - cmin) >= 24.0)
            max_drop_frac = max(max_drop_frac, float(np.mean(drop)))

    return max_step, max_drop_frac


def evaluate_rgb_array(
    arr: np.ndarray,
    *,
    seam_step_threshold: float = 42.0,
    dropout_strip_frac_threshold: float = 0.05,
    magenta_frac_threshold: float = 0.0004,
    dead_black_frac_threshold: float = 0.08,
) -> CutoutQCResult:
    """Evaluate a uint8 (H, W, 3) RGB cutout array for deterministic pipeline defects."""
    if arr.ndim != 3 or arr.shape[2] != 3:
        raise ValueError(f"Expected (H, W, 3) RGB array, got {arr.shape}")

    rgb = arr.astype(np.float32, copy=False)
    r, g, b = rgb[..., 0], rgb[..., 1], rgb[..., 2]

    # 1. Missing-band vertical/horizontal chip-gap seams
    max_step, drop_frac = _stripe_metrics(rgb)

    # 2. Vivid magenta saturation / bad-pixel mask patches (high R & B, collapsed G)
    min_rb = np.minimum(r, b)
    magenta = (r >= 135.0) & (b >= 105.0) & (g <= 0.60 * min_rb) & ((min_rb - g) >= 48.0)
    magenta_frac = float(np.mean(magenta))

    # 3. Dead / zero-coverage black regions
    dead_black_frac = float(np.mean(np.max(rgb, axis=2) <= 5.0))

    reasons: list[str] = []
    if max_step >= seam_step_threshold or drop_frac >= dropout_strip_frac_threshold:
        reasons.append("missing_band_stripe")
    if magenta_frac >= magenta_frac_threshold:
        reasons.append("magenta_saturation_mask")
    if dead_black_frac >= dead_black_frac_threshold:
        reasons.append("dead_support_border")

    metrics = {
        "max_seam_step": round(max_step, 3),
        "dropout_strip_frac": round(drop_frac, 5),
        "magenta_mask_frac": round(magenta_frac, 6),
        "dead_black_frac": round(dead_black_frac, 5),
    }
    return CutoutQCResult(passed=not reasons, reasons=tuple(reasons), metrics=metrics)


def evaluate_image_path(path: str | Path) -> CutoutQCResult:
    with Image.open(path) as im:
        arr = np.asarray(im.convert("RGB"))
    return evaluate_rgb_array(arr)


def evaluate_image_bytes(raw: bytes) -> CutoutQCResult:
    import io

    with Image.open(io.BytesIO(raw)) as im:
        arr = np.asarray(im.convert("RGB"))
    return evaluate_rgb_array(arr)


def summarize_results(results: Iterable[CutoutQCResult]) -> dict[str, int]:
    counts: dict[str, int] = {"total": 0, "passed": 0, "rejected": 0}
    for res in results:
        counts["total"] += 1
        if res.passed:
            counts["passed"] += 1
        else:
            counts["rejected"] += 1
            for reason in res.reasons:
                counts[f"reason:{reason}"] = counts.get(f"reason:{reason}", 0) + 1
    return counts
