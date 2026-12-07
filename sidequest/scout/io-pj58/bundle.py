"""Package the PJ58 revision-2 products as a Lightfield project bundle (lightfield.project.v1).

Output: sidequest/.work/io-pj58/lightfield-project/io-pj58-loki/ (drag the folder into Lightfield).

- base_r/g/b.fits: the calibrated JunoCam optical exactly as in phase1-proof.webp (equal-weight RDR DN =
  calibrated white, sky subtracted, clipped RED rebuilt from GREEN, one asinh stretch shared by all three
  channels so the Jupiter-lit night side stays visible), as display values in [0, 1]. Loaded with
  autoStretch false and a linear grade, Lightfield shows them unchanged: no per-channel rebalancing.
- thermal_magma_r/g/b.fits: the cleaned JIRAM M-band mapped through the magma ramp (log 0.015-1.0
  W m-2 sr-1, smoothstep roll-in over the lowest quarter). A Lightfield overlay carries one flat colour,
  so the ramp is split into its red, green and blue parts, each a pure-primary screen overlay; screened
  together at opacity 1 they reproduce the proof's fused panel exactly. Zero outside the JIRAM swath.
- thermal_m_radiance.fits: linear cleaned M-band radiance (W m-2 sr-1, NaN = no data) for reference;
  not referenced by the manifest.
FITS rows are flipped because Lightfield draws FITS row 0 at the bottom.
"""
import json
import numpy as np
from astropy.io import fits
from scipy.ndimage import median_filter, uniform_filter
import proof as P

OUT = P.WORK / "lightfield-project" / "io-pj58-loki"


def despike_single_channel(opt: np.ndarray, sigma_thresh: float = 4.5, min_delta: float = 0.014):
    """Conservative isolated single-channel cosmic-ray / hot-pixel filter.

    Replaces only localized pixels where one JunoCam channel exceeds its local median
    by > sigma_thresh * local MAD (and min_delta) while the other two channels do NOT
    spike, preserving sunlit terrain, terminator edges, and broadband hotspots.
    """
    cleaned = opt.copy()
    med = np.stack([median_filter(opt[..., c], size=7, mode="nearest") for c in range(3)], axis=-1)
    diff = opt - med
    mad = np.stack([median_filter(np.abs(diff[..., c]), size=7, mode="nearest") for c in range(3)], axis=-1)
    sig = np.maximum(1.4826 * mad, 0.0025)

    spike = diff > np.maximum(sigma_thresh * sig, min_delta)
    counts = {}
    for c, name in enumerate("rgb"):
        others = [k for k in range(3) if k != c]
        other_quiet = (diff[..., others[0]] < min_delta * 0.85) & (diff[..., others[1]] < min_delta * 0.85)
        # Isolated cosmic-ray footprint (handles 1-2 px detector hits slightly broadened by orthographic reprojection)
        nb_count = uniform_filter(spike[..., c].astype(np.float32), size=5, mode="constant") * 25.0
        mask = spike[..., c] & other_quiet & (nb_count <= 12.1)
        cleaned[mask, c] = med[mask, c]
        counts[name] = int(mask.sum())
    return cleaned, counts


def write(name, arr, head, **extra):
    h = fits.Header(); h.update(head); h.update(extra)
    fits.PrimaryHDU(np.flipud(arr).astype(np.float32), h).writeto(OUT / name, overwrite=True)


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    d = dict(np.load(P.WORK / "grid.npz"))
    meta = json.loads((P.WORK / "grid.json").read_text())
    cov = np.isfinite(d["M"])
    opt = P.optical(d)
    opt, cr_counts = despike_single_channel(opt)
    print(f"Despiked isolated single-channel cosmic rays (px): R={cr_counts['r']} G={cr_counts['g']} B={cr_counts['b']}")
    heat = P.ramp(P.thermal_t(d["M"])) * cov[..., None]
    head = dict(OBJECT="Io", TELESCOP="Juno", ORIGIN="Gravscope Sidequest", PROJ="ORTHOGRAPHIC",
                CLAT=round(meta["center_lat_deg"], 4), CLONW=round(meta["center_lon_w_deg"], 4),
                KMPERPIX=meta["scale_km_per_px"], DATE_REF=meta["reference_time_utc"])
    for i, c in enumerate("rgb"):
        write(f"base_{c}.fits", opt[..., i], head, INSTRUME="JUNOCAM", FILTER=["RED", "GREEN", "BLUE"][i],
              BUNIT="display [0,1]", COMMENT="JNCR_2024034_58C00029_V01; calibrated white; asinh OPT_SOFT 120 DN, white 2000 DN")
        write(f"thermal_magma_{c}.fits", heat[..., i], head, INSTRUME="JIRAM", FILTER="M 4.78um",
              BUNIT="display [0,1]", COMMENT=f"magma ramp {'RGB'[i]} component; log10 range {P.LOG_LO:.3f}..{P.LOG_HI:.3f}")
    write("thermal_m_radiance.fits", d["M"], head, INSTRUME="JIRAM", FILTER="M 4.78um", BUNIT="W m-2 sr-1, cleaned")

    overlay = lambda c, hexcol, name: dict(id=f"jiram-magma-{c}", label=f"JIRAM 4.78 µm thermal · magma {name}",
                                           file=f"thermal_magma_{c}.fits", kind="thermal", blend="screen",
                                           colormap=hexcol, enabled=True, opacity=1.0, floor=0.0)
    manifest = {
        "schema": "lightfield.project.v1",
        "id": "io-pj58-loki",
        "name": "Io · Loki Patera",
        "subtitle": "Juno PJ58 · 2024-02-03 · JunoCam + JIRAM 4.78 µm · 2.5 km/px orthographic",
        "base": {"mode": "rgb-fits", "r": "base_r.fits", "g": "base_g.fits", "b": "base_b.fits"},
        "overlays": [overlay("r", "#ff0000", "red part"), overlay("g", "#00ff00", "green part"),
                     overlay("b", "#0000ff", "blue part")],
        "defaultGrade": {"autoStretch": False, "palette": "natural", "exposure": 0, "sky": 0, "faintDetail": 0,
                         "midtones": 0, "contrast": 0, "highlights": 0, "saturation": 100, "warmth": 0, "tint": 0,
                         "scnrGreen": 0},
        "credit": {
            "schema": "lightfield.credit.v1",
            "enabled": True,
            # fields Lightfield reads
            "title": "Io · Loki Patera",
            "subtitle": "Juno Perijove 58 · Feb 3, 2024 · 2.5 km/px · 94° phase",
            "dataCredit": "Data: NASA/JPL-Caltech/SwRI/MSSS (JunoCam), ASI/INAF (JIRAM)",
            "processor": "Processing: Spencer Nunamaker / Gravscope · 2026",
            # fields as requested; Lightfield's lightfield.credit.v1 parser ignores these keys
            "target": "Io · Loki Patera",
            "context": "Juno Perijove 58 · Feb 3, 2024",
            "dataCredits": ["NASA/JPL-Caltech/SwRI/MSSS (JunoCam)", "ASI/INAF (JIRAM)"],
            "processing": "Spencer Nunamaker / Gravscope",
            "fieldOfView": "2.5 km/px · 94° phase",
            "year": 2026,
        },
    }
    (OUT / "lightfield-project.json").write_text(json.dumps(manifest, indent=2, ensure_ascii=False))
    print(OUT)


if __name__ == "__main__":
    main()
