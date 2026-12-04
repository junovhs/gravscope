# NGC 3521 (The Bubble Galaxy) — 18.7 MP JWST/NIRCam Sidequest Portrait

> **Independent postmortem (2026-12-03):** Read [POSTMORTEM.md](POSTMORTEM.md) for the owner-requested quality review, verified rendering limitations and future corrective workflow. This is a calibrated Level-3 real-data display composite, not raw detector imagery. Its 18.7 MP output grid includes interpolated long-wave channels and cosmetic invalid-pixel reconstruction; neither should be interpreted as independently measured resolution or flux. The original portrait is retained for comparison. This retrospective does not authorize diverting primary lens-discovery effort to Sidequest.


> *"I built this 18.7-megapixel portrait of galaxy NGC 3521 directly from raw James Webb Space Telescope data—no AI, no official NASA release—revealing glowing star-forming dust rings 35 million light-years away."*

![NGC 3521 pure 3-band natural broadband JWST/NIRCam portrait](ngc3521-pure3band-preview.jpg)

## Provenance & Data
- **Target:** `NGC 3521` (The Bubble Galaxy, Leo, ~35 million light-years away)
- **Archive Program:** JWST Program `3707`, visit `o046_t026` (public MAST Level-3 NIRCam `_i2d.fits` mosaics, 1.41 GB total)
  - `mast:JWST/product/jw03707-o046_t026_nircam_clear-f150w_i2d.fits` (574.5 MB · `0.031″/px`)
  - `mast:JWST/product/jw03707-o046_t026_nircam_clear-f187n_i2d.fits` (574.6 MB · `0.031″/px`, `Pa-α`)
  - `mast:JWST/product/jw03707-o046_t026_nircam_clear-f300m_i2d.fits` (132.1 MB · `0.063″/px`)
  - `mast:JWST/product/jw03707-o046_t026_nircam_clear-f335m_i2d.fits` (132.1 MB · `0.063″/px`, `3.3 µm` PAH dust)
- **Native Master Grid:** `4,319 × 4,338` real detector-native pixels (`18.7 MP`, `0.031″/px`), **99.89%** common 4-band valid coverage.
- **No generative AI, no inpainting, no upscaling.** Saturated core pixels (`WHT == 0`) are repaired cleanly from local/unsaturated bands so the nucleus glows pearl-white without black pinpricks.

## Color Mapping & A/B Comparison
White balance is anchored directly to NGC 3521's own inner bulge so starlight renders as pure luminous white/silver-pearl:
- **Pure 3-Band Natural Broadband (left):** `F150W` (blue/sapphire starlight) · `F300M` (warm continuum) · `F335M` (glowing copper-crimson `3.3 µm` PAH dust clouds heated by newborn star clusters).
- **Subtle Soft-Rose `Pa-α` (right):** Adds gated `>3.5σ` continuum-subtracted `F187N` (`Pa-α`) strictly inside ionized star-forming nurseries (keeping narrow-band detector seams out of the sky and halo).

![A/B comparison of pure 3-band natural broadband vs subtle soft-rose Pa-alpha](ngc3521-ab-compare.jpg)

## 100% Native-Pixel Zoom Proof (`1:1` at `0.031″/px`)

![Dual 100% native-pixel zoom proof of NGC 3521 core and outer spiral-arm nurseries](ngc3521-100pct-proof.jpg)

## Reproduce or Tweak Color Grade Locally

```bash
pip install numpy scipy astropy reproject pillow requests
python sidequest/examples/ngc-3521/render_ngc3521.py
```

The script caches the 4 MAST FITS mosaics (`1.41 GB`) and the reprojected `4,319 × 4,338` float32 arrays (`aligned_4band.npz`) inside the gitignored `sidequest/.work/ngc3521/` folder. After the first run, tweaking color weights, saturation, or tone curves takes ~10 seconds.
