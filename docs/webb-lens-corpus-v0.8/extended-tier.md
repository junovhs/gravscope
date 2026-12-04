# Gravscope v0.7 extended development match audit, Dec. 4, 2026, 1:30 p.m. PST

Training/development case only: COSJ095955+021900, B7, 149.98316205400624°, +2.316880569919107°, COWLS modeled Einstein radius 2.1115221193796043″. No held-outs were opened, no synthetic or real images rendered, no model fit, no external compute, no file edits.

## Observations and disposition

Existing v0.7 is unchanged: of 148 full-support B7 comparisons, 30 pass the original two-band factor-2 core bracket, nine pass the factor-1.75 pooled annular MAD bracket, intersection zero. The 1.6–2.2″ MAD annulus intersects the modeled Einstein radius, and directional structure (possibly host, arc or neighbor) badly confounds it as a sky depth measure. The same-ring MAD is 0.0693771 / 0.0561129 MJy/sr for F277W / F444W versus B7 medians 0.00749772 / 0.00775612. Positive sector medians across eight equal 45° subdivisions span 0.029198–0.323159 / 0.019317–0.241053 MJy/sr; respective quietest sector MAD minima 0.008636 / 0.008055. Background structure also affects the outer annulus: 2.35–2.75″ pooled MAD is 0.0476773 / 0.0368527 (B7 medians 0.00612636 / 0.00684571; 4/148 pass that MAD bracket and zero pass it plus old core bracket).

Diagnostic only: adjacent-pixel first differences divided by sqrt(2) reduce smooth foreground structure but are sensitive to the drizzle covariance and are not true pixel or aperture noise. For 1.6–2.2″, positive differential MAD = 0.007461 / 0.007205, ordinary/unlabeled B7 medians = 0.003963 / 0.004549, 51 near same differential scale, 6 coincide with old core. For 2.35–2.75″, positive differential MAD = 0.005284 / 0.005430, B7 medians = 0.003600 / 0.004412, 108 near same differential scale, 17 with old core. The 6 and 17 are post-hoc diagnostic counts ONLY, not admissions. Original cutouts' 5.76″ side is just 2.73 times Einstein radius.

Exploratory extent diagnostic: outer-median (2.35–2.75″) subtracted positive-clipped R80 within r<2.65″ gives 1.592545″ in both bands, vs B7 medians 1.095688″ / 1.142366″. Signed outer flow ratio sum(1.6–2.35″) / sum(<2.35″) gives 0.161069 / 0.160186 versus B7 medians 0.051457 / 0.050654 (cross-contamination possible; this is a diagnostic, not structural labeling). Positive clipping induces a depth-dependent bias for faint sources; switch to signed masked growth curves with numerical uncertainties for prospective matching, not thresholds from this single target.

Exact prior native positive verification: reprojecting the already preserved (parent-verified B7 science and paired native WHT) onto 120² (7.2″ side) yields 12,850/14,400 four-band joint support, not full coverage, although the circular 2.65–3.35″ annulus has 3,656 full-support samples. On those points the nearest-neighbor native WHT values' 10/50/90 percentiles are F277W 33588.873 / 42841.615 / 47124.861 and F444W 51200.475 / 62881.420 / 68153.473. Units unspecified in receipt, so never treat as absolute inverse variance. Outer raw annular SCI MAD 0.0326953 / 0.0265428 MJy/sr remains high. See matching transport fingerprints in v0.4 and below.

## Prospective extended development stratum

Prepare native 8.4″ side (140² at same 0.06″ grid), ~4 times the known Einstein radius, on the original exact v0.8 B7 SCI/WHT parents; fetch enough around rotation and no padding with invented values. Re-measure this positive on the same 140² grid and keep the four-neighbor WHT masks; if the required round cannot obtain full native coverage, use separate scope-declared tiers or withhold rather than silently mix masks. Independently quantify relative exposure coverage with native WHT ratios and quality flags, then measure empirical blank-source aperture sums on same native mosaics, same registered representation/weight strata. Exclude the positive/targets/neighbor masks and any nonvalid support. At least 32 separated independent blank apertures per radius and depth stratum as a practical floor; several radii in arcseconds e.g. 0.18, 0.36, 0.72, use MAD and uncertainty. Recompute equal-aperture core contrast against source-masked local sky and use signed masked aperture-growth curves, with neighbors and the known model arc mask excluded where measuring only foreground extent (and retain a separately reported total-footprint extent). Preserve original factor-2 and factor-1.75 descriptive brackets separately, and do not set a newly chosen extended threshold by looking at these 148 candidates or blind positives. A blind/independent review precedes admission. No data masking rule should act as a custom lens detector. If depth comparison and extent support are unavailable, retain as a scoped unmatched positive; do not fill a class artificially.

Catalog proposal (metadata only, no SCI downloaded): B7-raw COSMOS2020 Classic clean K_s filtered list has 3,986 entries. ±4.35″ cardinal/corner geometry using all four exact native SCI headers supports 2,283; 12″ guard to all 440 original COWLS rows leaves 2,126; excluding the original 160 frozen B7 positions leaves 1,967 fresh positions. Fresh counts within 90, 180, 360″ of positive are 165 / 584 / 1,386. K_s PSF-homogenized FLUX_RADIUS is a ground 50%-light radius in catalog native pixels, not JWST angular extent. Equal draw 8 per distance × proxy bin preserves a local-depth lane and oversamples catalog-extended sources without testing their images. Keep existing COSMOS field grouping; do not promote near neighbors to holdout or negatives.

Eligible strata counts in order [distance=0–90, 90–180, 180–270, 270–360″) × [K_s flux_radius 5–6, >=6 px]: 38, 10, 72, 40, 84, 55, 70, 48. Frozen deterministic 64 IDs as comma-separated + LF SHA-256 5aca8fc000e50a2ffd3baeb02feb74aadb95ad9a5289bbb00896c5a7240bc847:

928059,969700,955000,960475,933384,936438,953065,949562,962925,940008,935865,953197,946396,956653,926697,926797,980133,938793,996600,919716,913525,931548,979758,922253,980896,944496,927456,974990,986900,969071,970855,916621,884383,1012575,902890,1029798,958241,977904,881926,993872,893073,1024224,904377,965882,987423,929453,987795,931062,999698,1031150,987931,876672,865922,873563,911120,941756,923452,876799,920519,1047633,1050662,922501,894870,873819

## Reproduce catalog stage (no file writes)

Run from gravscope-bright-controls-preflight with PYTHONPATH=/tmp/lens/pylibs if required. B7-raw.csv SHA-256 959f4a4fa7331979cb10a0062123a70f5fde01161b334580fa088ba8a5d50ad4. Existing headers and original frozen sample from v0.5 preselection; catalog is IRSA COSMOS2020 Classic, K_s in 16–23 and same original cleanliness.

```python
import csv, json, hashlib, warnings
import numpy as np
from astropy.coordinates import SkyCoord
from astropy import units as u
from astropy.io.fits import Header
from astropy.wcs import WCS
warnings.filterwarnings('ignore')
rows = list(csv.DictReader(open('B7-raw.csv')))
headers = sorted((r for r in json.load(open('source-headers.json')) if r['tile'] == 'B7'), key=lambda r:r['band'])
known_rows = list(csv.DictReader(open('../gravscope-0015-archive/COWLS-catalogue.csv')))
p = {int(r['id']) for r in csv.DictReader(open('frozen-unlabeled-proxy-draw.csv')) if r['tile'] == 'B7'}
ra, dec = np.asarray([[float(r['ra']), float(r['dec'])] for r in rows]).T
coords = SkyCoord(ra*u.deg, dec*u.deg)
known = SkyCoord([float(r['ra']) for r in known_rows]*u.deg, [float(r['dec']) for r in known_rows]*u.deg)
lens = SkyCoord(149.98316205400624*u.deg, 2.316880569919107*u.deg)
d = coords.separation(lens).arcsec
_, dup, _ = coords.match_to_catalog_sky(known)
size = np.array([float(r['flux_radius']) if r['flux_radius'] not in ('','nan') else np.nan for r in rows])
pad = 4.35
geom = np.ones(len(rows), bool)
for hd in headers:
    h = Header.fromstring(hd['fits_header'], sep='')
    w = WCS(h).celestial
    for x, y in [(x, y) for x in [-pad,0,pad] for y in [-pad,0,pad] if x or y]:
        xx, yy = w.world_to_pixel_values(ra + x/(3600*np.cos(np.deg2rad(dec))), dec + y/3600)
        geom &= (xx>=2)&(yy>=2)&(xx<h['NAXIS1']-3)&(yy<h['NAXIS2']-3)
fresh = geom & (dup.arcsec>=12) & np.array([int(r['id']) not in p for r in rows])
out = []
for lo, hi in [(0,90),(90,180),(180,270),(270,360)]:
    for a, b in [(5,6),(6,np.inf)]:
        idx = np.flatnonzero(fresh & (d>=lo) & (d<hi) & (size>=a) & (size<b))
        rank = lambda i: hashlib.sha256(('GRAVSCOPE-B7-EXTENT-20261204:'+rows[i]['id']).encode()).digest()
        out += [int(rows[i]['id']) for i in sorted(idx, key=rank)[:8]]
print(len(out), hashlib.sha256((','.join(map(str, out))+'\n').encode()).hexdigest())
```

## Reproduce directional and first-difference diagnostics

Run from gravscope-corpus-review-1130. comparison.zip exact SHA-256 10855baa56d2c85154c91d9936690b3aff4ace2a97d227878f8c36704c3bfe96. Native data for the four bands loaded from validated v0.4 companion files, same SCI v0.8 B7 tile, 96² fixed grid (center pixel 47.5, scale 0.06″). Comparison array order F115W/F150W/F277W/F444W. Direct transport verification scripted in gravscope-corpus-native-0930/verify_evidence.py. Larger-grid checks use the same celestial transforms and bilinear four-neighbor support, except g.wcs.crpix = [(n+1)/2]*2 (n=120); WHT figures use native nearest neighbor from the preserved registered WHT window, not interpolation.

```python
import zipfile, io, numpy as np
z = zipfile.ZipFile('comparison.zip')
a = np.load(io.BytesIO(z.read('B7/aligned-science-and-masks.npz')))
val = a['valid'].all((1,2,3))
sci = a['sci'][val, -2:]
pos = np.stack([np.load('../gravscope-corpus-native-0930/verified/extended-'+b+'-aligned.npy') for b in ('f277w','f444w')])
x = np.concatenate([pos[None], sci])
yy, xx = np.mgrid[:96,:96]
ang = (np.arctan2(yy-47.5, xx-47.5)+np.pi)%(2*np.pi)
r = np.hypot(xx-47.5, yy-47.5)*.06
def mad(a):
    return 1.4826*np.median(np.abs(a-np.median(a,axis=-1,keepdims=True)),axis=-1)
def ring(lo, hi):
    return (r>=lo)&(r<hi)
core = x[:,:,r<.36].mean(-1)-np.median(x[:,:,ring(1.6,2.2)],axis=-1)
cp = ((core>=core[0]/2)&(core<=core[0]*2)).all(-1)
for k in range(8):
    m = ring(1.6, 2.2)&(ang>=k*np.pi/4)&(ang<(k+1)*np.pi/4)
    print(k,np.median(x[0][:,m],axis=-1),mad(x[0][:,m]))
dh = (x[:,:,:,1:]-x[:,:,:,:-1])/np.sqrt(2)
dv = (x[:,:,1:,:]-x[:,:,:-1,:])/np.sqrt(2)
for lo, hi in [(1.6,2.2),(2.35,2.75)]:
    m = ring(lo, hi)
    for label, a0 in [('raw',x[:,:,m]), ('diff',np.concatenate([dh[:,:,m[:,1:]&m[:,:-1]],dv[:,:,m[1:,:]&m[:-1,:]]],axis=2))]:
        v = mad(a0); good = ((v>=v[0]/1.75)&(v<=v[0]*1.75)).all(-1)
        print((lo,hi),label,v[0],np.median(v[1:],axis=0),good.sum()-1,(good&cp).sum()-1)
```

