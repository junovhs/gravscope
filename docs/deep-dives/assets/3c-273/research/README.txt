3C 273 (1226+023, J1229+0203) | Coadd Spotlight
2026-12-11 • Spencer Nunamaker

Final cut:
  ../3c273_30yr_epoch_audit.csv gives all 133 public 15 GHz MOJAVE Stokes I
  images, including all retained and rejected dates, input SHA-256 hashes,
  restoring-beam axes and position angle, and off-source noise.
  full-render-receipt.json records the retained and excluded observations,
  display stretch, fixed hold, and calibrated Hubble dataset. The final
  subtitle reads “Central ~300 light-years.”

Inputs:
  The radio input images are publicly hosted by NRAO/MOJAVE at the exact
  FITS URLs in the audit. These are naturally weighted restored images.
  An original FITS can be verified against the recorded SHA-256 digest.
  The May 2014 optical context is HST ACS/WFC F606W, GO-13327, product
  hst_13327_01_acs_wfc_f606w_jca201_drc.fits (MAST obsid 26467388).
  https://mast.stsci.edu/api/v0.1/Download/file?uri=mast:HST/product/hst_13327_01_acs_wfc_f606w_jca201_drc.fits

Radio method:
  Use the Stokes axis value at its first FITS pixel to identify I. Audit
  the native maps in an off-jet annulus at 8–20 mas, taking pixels east
  of or north of the archive core reference. The robust noise estimate
  is 1.4826 times the median absolute deviation. RMS is computed around
  the median in the same region. For the final cut reject native major
  axes at or above 1.55 mas and the three dates flagged for strong
  off-source residuals in the CSV.
  Form each native beam's two-dimensional Gaussian covariance from its
  FWHM axes and sky position angle. Subtract it from the target circular
  beam covariance to obtain the smoothing kernel. Apply that kernel to
  zero-padded maps in Fourier space, then multiply by the target beam
  area divided by the native beam area to keep Jy per restoring beam.
  Use CRPIX as the archive's core reference. Bilinearly sample a north-up
  grid at 0.05 mas per pixel with west and north bounds of [-5.5, 28.5]
  and [-24.5, 9.5] mas. Its 34 mas field spans about 302 projected light-years.
  No epoch is interpolated. Resizing for display adds no angular detail.

Color and timing:
  With black floor B = 0.019351262513099543 Jy/beam, use
  a = asinh(max(I - B, 0) / 0.04).
  The palette coordinate is 1 - exp(-2.7 * (a / asinh(6 / 0.04))^1.42).
  Interpolate RGB through stops 0, .12, .25, .39, .54, .71, .87, 1:
  (0,0,0), (15,7,7), (47,17,12), (103,37,17), (179,77,27),
  (237,143,61), (255,210,142), (255,244,220).
  Hold the Hubble frame for 2.5 s, then each radio image for 0.1 s.
  The marker position is proportional to elapsed observation date.

Earlier work:
  archive-inventory.json is the three-candidate directory and FITS-header
  audit for 3C 273, BL Lac and 3C 279. It includes single-hand and other
  downloadable intensity products that were excluded from strict Stokes I
  counts. pilot-40-epoch-receipt.json records matched I/Q/U inputs and the
  2.00 mas test. Polarization angle -999 denotes a sample that did not pass
  screening. Both published movies use total intensity alone.
  mojave_test_movie.gif and mojave_contact_sheet.png are the initial
  40-epoch render and 12-panel review. prior-art-review.txt records the
  earlier movie and optical-context investigation.

Acknowledgments:
  This research has made use of data from the MOJAVE database that is
  maintained by the MOJAVE team (Lister et al. 2018,
  https://doi.org/10.3847/1538-4365/aa9c44).
  Optical data from NASA/ESA Hubble, ACS/WFC GO-13327, via MAST.
