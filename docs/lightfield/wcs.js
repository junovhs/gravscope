// Gnomonic (TAN) WCS, ported from the Lightfield TypeScript app (lightfield/src/core/wcs.ts),
// so bands from different telescopes can be resampled onto one reference grid in the browser.
const D2R = Math.PI / 180, R2D = 180 / Math.PI;
const num = (h, k) => (typeof h[k] === "number" && Number.isFinite(h[k]) ? h[k] : null);

// `block` is the preview's downsampling factor; pixel coordinates are 0-based, FITS row order (bottom-up).
export function tanWcs(h, block = 1) {
  const t1 = String(h.CTYPE1 ?? "").toUpperCase(), t2 = String(h.CTYPE2 ?? "").toUpperCase();
  if (!t1.includes("TAN") || !t2.includes("TAN")) return null;
  const [p1, p2, v1, v2] = ["CRPIX1", "CRPIX2", "CRVAL1", "CRVAL2"].map((k) => num(h, k));
  if ([p1, p2, v1, v2].includes(null)) return null;
  let c11 = num(h, "CD1_1"), c12 = num(h, "CD1_2"), c21 = num(h, "CD2_1"), c22 = num(h, "CD2_2");
  if (c11 === null || c22 === null) {
    const d1 = num(h, "CDELT1"), d2 = num(h, "CDELT2");
    if (d1 === null || d2 === null) return null;
    if (num(h, "PC1_1") !== null || num(h, "PC2_2") !== null) {
      c11 = (num(h, "PC1_1") ?? 1) * d1; c12 = (num(h, "PC1_2") ?? 0) * d1;
      c21 = (num(h, "PC2_1") ?? 0) * d2; c22 = (num(h, "PC2_2") ?? 1) * d2;
    } else {
      const r = (num(h, "CROTA2") ?? 0) * D2R;
      c11 = d1 * Math.cos(r); c12 = -d2 * Math.sin(r); c21 = d1 * Math.sin(r); c22 = d2 * Math.cos(r);
    }
  }
  c12 ??= 0; c21 ??= 0;
  const [a, b, c, d] = [c11, c12, c21, c22].map((v) => v * block);
  const det = a * d - b * c;
  if (!Number.isFinite(det) || Math.abs(det) < 1e-20) return null;
  return {
    crpix1: (p1 - 0.5) / block + 0.5, crpix2: (p2 - 0.5) / block + 0.5, crval1: v1, crval2: v2,
    a, b, c, d, i11: d / det, i12: -b / det, i21: -c / det, i22: a / det,
    scale: Math.sqrt(Math.abs(det)) * 3600,
  };
}

export function pixelToSky(w, x, y) {
  const dx = x + 1 - w.crpix1, dy = y + 1 - w.crpix2;
  const xi = (w.a * dx + w.b * dy) * D2R, eta = (w.c * dx + w.d * dy) * D2R;
  const ra0 = w.crval1 * D2R, dec0 = w.crval2 * D2R, rho = Math.hypot(xi, eta);
  if (rho < 1e-14) return [w.crval1, w.crval2];
  const cc = Math.atan(rho), s = Math.sin(cc), co = Math.cos(cc);
  const dec = Math.asin(Math.max(-1, Math.min(1, co * Math.sin(dec0) + (eta * s * Math.cos(dec0)) / rho)));
  const ra = ra0 + Math.atan2(xi * s, rho * Math.cos(dec0) * co - eta * Math.sin(dec0) * s);
  return [((ra * R2D) % 360 + 360) % 360, dec * R2D];
}

export function skyToPixel(w, raDeg, decDeg) {
  const ra = raDeg * D2R, dec = decDeg * D2R, ra0 = w.crval1 * D2R, dec0 = w.crval2 * D2R;
  const dRa = ra - ra0;
  const cosc = Math.sin(dec0) * Math.sin(dec) + Math.cos(dec0) * Math.cos(dec) * Math.cos(dRa);
  if (cosc <= 1e-9) return null;
  const xi = (Math.cos(dec) * Math.sin(dRa)) / cosc * R2D;
  const eta = (Math.cos(dec0) * Math.sin(dec) - Math.sin(dec0) * Math.cos(dec) * Math.cos(dRa)) / cosc * R2D;
  return [w.i11 * xi + w.i12 * eta + w.crpix1 - 1, w.i21 * xi + w.i22 * eta + w.crpix2 - 1];
}

// Bilinear resample of `src` (display rows top-down) onto the reference plane's grid.
export function reproject(ref, src) {
  const { width, height } = ref, out = new Float32Array(width * height).fill(NaN);
  for (let y = 0; y < height; y++) {
    for (let x = 0; x < width; x++) {
      const [ra, dec] = pixelToSky(ref.wcs, x, height - 1 - y);
      const p = skyToPixel(src.wcs, ra, dec);
      if (!p) continue;
      const sx = p[0], sy = src.height - 1 - p[1];
      const x0 = Math.floor(sx), y0 = Math.floor(sy);
      if (x0 < 0 || y0 < 0 || x0 + 1 >= src.width || y0 + 1 >= src.height) continue;
      const fx = sx - x0, fy = sy - y0, v = src.values, i = y0 * src.width + x0;
      out[y * width + x] = (v[i] * (1 - fx) + v[i + 1] * fx) * (1 - fy) + (v[i + src.width] * (1 - fx) + v[i + src.width + 1] * fx) * fy;
    }
  }
  return out;
}
