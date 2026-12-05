"""Engineering-only registration of five vote PNGs against five archive PNGs.

Fixed before output: intensity high-pass (Gaussian sigma 2 pixels), archive
center 168x168, translation plus isotropic scale 0.60..2.20 in 0.02 steps,
no flips or rotations. Fit on alternate 12-pixel detector-grid tiles; evaluate
Pearson correlation only on the other tiles, for all 25 pairs. This is a
same-structure diagnostic, not a lens classifier or a label-admission rule.
"""
import argparse
import hashlib
import json
from pathlib import Path

import cv2
import numpy as np
from PIL import Image

SCALES = range(60, 221, 2)
cv2.setNumThreads(1)
cv2.ocl.setUseOpenCL(False)


def digest_bytes(a):
    return hashlib.sha256(a).hexdigest()


def load(p, expected):
    raw = p.read_bytes()
    if digest_bytes(raw) != expected:
        raise ValueError(f"Input SHA-256 mismatch: {p.name}")
    with Image.open(p) as im:
        return cv2.cvtColor(np.asarray(im.convert("RGB")), cv2.COLOR_RGB2GRAY).astype("float32") / 255


def hp(a):
    return a - cv2.GaussianBlur(a, (0, 0), 2.0)


def register(src, target):
    target = hp(target)
    center = src[28:196, 28:196]
    fit_mask0 = ((np.indices(center.shape) // 12).sum(axis=0) % 2 == 0).astype("uint8")
    best = None
    for scale in SCALES:
        w = round(168 * scale / 100)
        if w > min(target.shape):
            continue
        raw = cv2.resize(src, (round(224 * scale / 100),) * 2, interpolation=cv2.INTER_LINEAR)
        f = hp(raw)
        lo = (f.shape[0] - w) // 2
        template = f[lo:lo+w, lo:lo+w].copy()
        mask = cv2.resize(fit_mask0, (w, w), interpolation=cv2.INTER_NEAREST)
        sim = cv2.matchTemplate(target, template, cv2.TM_CCORR_NORMED, mask=mask)
        sim[~np.isfinite(sim)] = -np.inf
        y, x = np.unravel_index(np.argmax(sim), sim.shape)
        value = float(sim[y, x])
        if best is None or value > best[0]:
            held = mask == 0
            a = template[held]
            b = target[y:y+w, x:x+w][held]
            held_score = float(np.corrcoef(a, b)[0, 1])
            if not np.isfinite(held_score):
                raise ValueError("Non-finite held-out correlation")
            best = (value, held_score, scale, int(x), int(y), w, int(held.sum()))
    v, held, scale, x, y, size, n = best
    return dict(fit_corr=v, held_tile_corr=held, scale=scale/100, x=x, y=y, template_size=size, withheld_pixels=n)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("provenance", type=Path)
    p.add_argument("vote_dir", type=Path)
    p.add_argument("archive_dir", type=Path)
    p.add_argument("output", type=Path)
    a = p.parse_args()
    rows = json.loads(a.provenance.read_text())["public_subject_image_checks"]["pairs"]
    inputs = [load(a.archive_dir / f"cutout-{i:02}.bin", r["archive_render"]["sha256"]) for i, r in enumerate(rows)]
    refs = [load(a.vote_dir / f"vote-png-{i:02}.bin", r["vote_render"]["sha256"]) for i, r in enumerate(rows)]
    identifiers = [r["subject_id"] for r in rows]
    out = dict(subject_order=identifiers, matrix=[[register(src, target) for target in refs] for src in inputs],
               diagnostic_only=True, labels_admitted=0, versions=dict(opencv=cv2.__version__, numpy=np.__version__))
    a.output.write_text(json.dumps(out, indent=2) + "\n")


if __name__ == "__main__":
    main()
