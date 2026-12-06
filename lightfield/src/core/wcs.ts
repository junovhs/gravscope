import type { AlignmentReport, FitsHeader, FitsPlane, TanWcs } from "./types";

const DEG2RAD = Math.PI / 180;
const RAD2DEG = 180 / Math.PI;

function num(header: FitsHeader, key: string): number | null {
  const v = header[key];
  return typeof v === "number" && Number.isFinite(v) ? v : null;
}

/**
 * Extract a linear gnomonic (TAN) WCS solution from FITS header cards.
 * Supports CD matrix, PC+CDELT, and CDELT+CROTA2 conventions, and adjusts
 * CRPIX/CD when the image plane has been block-downsampled by `downsample`.
 */
export function extractTanWcs(header: FitsHeader, downsample = 1): TanWcs | null {
  const ctype1 = String(header.CTYPE1 ?? "").toUpperCase();
  const ctype2 = String(header.CTYPE2 ?? "").toUpperCase();
  if (!ctype1.includes("TAN") || !ctype2.includes("TAN")) {
    return null;
  }

  const crpix1Raw = num(header, "CRPIX1");
  const crpix2Raw = num(header, "CRPIX2");
  const crval1 = num(header, "CRVAL1");
  const crval2 = num(header, "CRVAL2");
  if (crpix1Raw === null || crpix2Raw === null || crval1 === null || crval2 === null) {
    return null;
  }

  let cd11 = num(header, "CD1_1");
  let cd12 = num(header, "CD1_2");
  let cd21 = num(header, "CD2_1");
  let cd22 = num(header, "CD2_2");

  if (cd11 === null || cd22 === null) {
    const cdelt1 = num(header, "CDELT1");
    const cdelt2 = num(header, "CDELT2");
    if (cdelt1 === null || cdelt2 === null) return null;

    const pc11 = num(header, "PC1_1");
    const pc12 = num(header, "PC1_2");
    const pc21 = num(header, "PC2_1");
    const pc22 = num(header, "PC2_2");
    if (pc11 !== null || pc22 !== null) {
      cd11 = (pc11 ?? 1) * cdelt1;
      cd12 = (pc12 ?? 0) * cdelt1;
      cd21 = (pc21 ?? 0) * cdelt2;
      cd22 = (pc22 ?? 1) * cdelt2;
    } else {
      const crota2 = (num(header, "CROTA2") ?? 0) * DEG2RAD;
      const cos = Math.cos(crota2);
      const sin = Math.sin(crota2);
      cd11 = cdelt1 * cos;
      cd12 = -cdelt2 * sin;
      cd21 = cdelt1 * sin;
      cd22 = cdelt2 * cos;
    }
  }

  cd12 = cd12 ?? 0;
  cd21 = cd21 ?? 0;

  // Adjust for block downsampling of `downsample` x `downsample` native pixels:
  // A downsampled 0-based pixel x_d corresponds to native 0-based center x_n = x_d * d + (d - 1)/2.
  // Since FITS CRPIX is 1-based, crpix_d = (crpix_n - 0.5) / d + 0.5.
  const crpix1 = (crpix1Raw - 0.5) / downsample + 0.5;
  const crpix2 = (crpix2Raw - 0.5) / downsample + 0.5;
  const sCd11 = cd11 * downsample;
  const sCd12 = cd12 * downsample;
  const sCd21 = cd21 * downsample;
  const sCd22 = cd22 * downsample;

  const det = sCd11 * sCd22 - sCd12 * sCd21;
  if (!Number.isFinite(det) || Math.abs(det) < 1e-20) {
    return null;
  }

  const pixelScaleArcsec = Math.sqrt(Math.abs(det)) * 3600;
  // North-up East-left position angle
  const rotationDeg = Math.atan2(sCd12, sCd22) * RAD2DEG;

  return {
    crpix1,
    crpix2,
    crval1,
    crval2,
    cd11: sCd11,
    cd12: sCd12,
    cd21: sCd21,
    cd22: sCd22,
    det,
    inv11: sCd22 / det,
    inv12: -sCd12 / det,
    inv21: -sCd21 / det,
    inv22: sCd11 / det,
    pixelScaleArcsec,
    rotationDeg,
    hasSip: ctype1.includes("SIP") || ctype2.includes("SIP"),
  };
}

/**
 * Forward gnomonic (TAN) projection: 0-based pixel (x, y) -> celestial (ra, dec) in degrees.
 */
export function pixelToSky(wcs: TanWcs, x: number, y: number): { ra: number; dec: number } {
  // Convert 0-based pixel to FITS 1-based offset from CRPIX
  const dx = x + 1 - wcs.crpix1;
  const dy = y + 1 - wcs.crpix2;
  const xi = (wcs.cd11 * dx + wcs.cd12 * dy) * DEG2RAD;
  const eta = (wcs.cd21 * dx + wcs.cd22 * dy) * DEG2RAD;

  const ra0 = wcs.crval1 * DEG2RAD;
  const dec0 = wcs.crval2 * DEG2RAD;
  const sinD0 = Math.sin(dec0);
  const cosD0 = Math.cos(dec0);

  const rho = Math.hypot(xi, eta);
  if (rho < 1e-14) {
    return { ra: ((wcs.crval1 % 360) + 360) % 360, dec: wcs.crval2 };
  }

  const c = Math.atan(rho);
  const sinC = Math.sin(c);
  const cosC = Math.cos(c);

  const dec = Math.asin(Math.max(-1, Math.min(1, cosC * sinD0 + (eta * sinC * cosD0) / rho)));
  const ra = ra0 + Math.atan2(xi * sinC, rho * cosD0 * cosC - eta * sinD0 * sinC);

  return {
    ra: ((ra * RAD2DEG) % 360 + 360) % 360,
    dec: dec * RAD2DEG,
  };
}

/**
 * Inverse gnomonic (TAN) projection: celestial (ra, dec) in degrees -> 0-based pixel (x, y).
 * Returns null if the sky point lies on the opposite hemisphere.
 */
export function skyToPixel(wcs: TanWcs, raDeg: number, decDeg: number): { x: number; y: number } | null {
  const ra = raDeg * DEG2RAD;
  const dec = decDeg * DEG2RAD;
  const ra0 = wcs.crval1 * DEG2RAD;
  const dec0 = wcs.crval2 * DEG2RAD;

  const dRa = ra - ra0;
  const sinD = Math.sin(dec);
  const cosD = Math.cos(dec);
  const sinD0 = Math.sin(dec0);
  const cosD0 = Math.cos(dec0);
  const cosDRa = Math.cos(dRa);

  const denom = sinD0 * sinD + cosD0 * cosD * cosDRa;
  if (denom <= 1e-9) return null;

  const xiDeg = ((cosD * Math.sin(dRa)) / denom) * RAD2DEG;
  const etaDeg = ((cosD0 * sinD - sinD0 * cosD * cosDRa) / denom) * RAD2DEG;

  const dx = wcs.inv11 * xiDeg + wcs.inv12 * etaDeg;
  const dy = wcs.inv21 * xiDeg + wcs.inv22 * etaDeg;

  return {
    x: dx + wcs.crpix1 - 1,
    y: dy + wcs.crpix2 - 1,
  };
}

function sampleBilinear(values: Float32Array, width: number, height: number, x: number, y: number): number {
  if (x < 0 || y < 0 || x > width - 1 || y > height - 1) return NaN;
  const x0 = Math.floor(x);
  const y0 = Math.floor(y);
  const x1 = Math.min(x0 + 1, width - 1);
  const y1 = Math.min(y0 + 1, height - 1);
  const fx = x - x0;
  const fy = y - y0;

  const v00 = values[y0 * width + x0];
  const v10 = values[y0 * width + x1];
  const v01 = values[y1 * width + x0];
  const v11 = values[y1 * width + x1];

  const w00 = (1 - fx) * (1 - fy);
  const w10 = fx * (1 - fy);
  const w01 = (1 - fx) * fy;
  const w11 = fx * fy;

  let acc = 0;
  let wSum = 0;
  if (Number.isFinite(v00)) { acc += v00 * w00; wSum += w00; }
  if (Number.isFinite(v10)) { acc += v10 * w10; wSum += w10; }
  if (Number.isFinite(v01)) { acc += v01 * w01; wSum += w01; }
  if (Number.isFinite(v11)) { acc += v11 * w11; wSum += w11; }
  return wSum > 0.25 ? acc / wSum : NaN;
}

/**
 * Reproject `source` onto `ref`'s exact pixel grid using TAN WCS if both have valid WCS.
 * Falls back cleanly to direct/scaled pixel-grid mapping if WCS headers are absent.
 */
export function reprojectPlaneToReference(
  source: FitsPlane,
  ref: FitsPlane
): { values: Float32Array; report: AlignmentReport } {
  const outWidth = ref.width;
  const outHeight = ref.height;
  const total = outWidth * outHeight;

  if (source.id === ref.id) {
    return {
      values: source.values,
      report: {
        status: "reference",
        overlapFraction: 1,
        pixelScaleArcsec: source.wcs?.pixelScaleArcsec ?? null,
        rotationDeg: source.wcs?.rotationDeg ?? null,
        detail: source.wcs
          ? `Reference WCS grid (${source.wcs.pixelScaleArcsec.toFixed(2)}″/px)`
          : "Reference pixel grid (no WCS header)",
      },
    };
  }

  // Case 1: Both planes have valid TAN WCS -> exact spherical sky reprojection!
  if (source.wcs && ref.wcs) {
    const out = new Float32Array(total);
    out.fill(NaN);
    let valid = 0;

    for (let ry = 0; ry < outHeight; ry++) {
      const rowOffset = ry * outWidth;
      for (let rx = 0; rx < outWidth; rx++) {
        const sky = pixelToSky(ref.wcs, rx, ry);
        const srcPx = skyToPixel(source.wcs, sky.ra, sky.dec);
        if (!srcPx) continue;
        const val = sampleBilinear(source.values, source.width, source.height, srcPx.x, srcPx.y);
        if (Number.isFinite(val)) {
          out[rowOffset + rx] = val;
          valid++;
        }
      }
    }

    const overlapFraction = total > 0 ? valid / total : 0;
    if (overlapFraction < 0.001) {
      return {
        values: out,
        report: {
          status: "no-overlap",
          overlapFraction: 0,
          pixelScaleArcsec: source.wcs.pixelScaleArcsec,
          rotationDeg: source.wcs.rotationDeg,
          detail: "WCS sky footprint does not overlap reference frame",
        },
      };
    }

    return {
      values: out,
      report: {
        status: "wcs-aligned",
        overlapFraction,
        pixelScaleArcsec: source.wcs.pixelScaleArcsec,
        rotationDeg: source.wcs.rotationDeg,
        detail: `WCS auto-aligned · ${(overlapFraction * 100).toFixed(0)}% overlap · ${source.wcs.pixelScaleArcsec.toFixed(2)}″/px`,
      },
    };
  }

  // Case 2: Fallback when WCS is missing -> direct or bilinear pixel-grid resize
  if (source.width === outWidth && source.height === outHeight) {
    return {
      values: source.values,
      report: {
        status: "pixel-grid",
        overlapFraction: 1,
        pixelScaleArcsec: null,
        rotationDeg: null,
        detail: "Matched pixel dimensions (no WCS header)",
      },
    };
  }

  const out = new Float32Array(total);
  const scaleX = (source.width - 1) / Math.max(1, outWidth - 1);
  const scaleY = (source.height - 1) / Math.max(1, outHeight - 1);
  let valid = 0;
  for (let ry = 0; ry < outHeight; ry++) {
    const sy = ry * scaleY;
    const rowOffset = ry * outWidth;
    for (let rx = 0; rx < outWidth; rx++) {
      const v = sampleBilinear(source.values, source.width, source.height, rx * scaleX, sy);
      out[rowOffset + rx] = v;
      if (Number.isFinite(v)) valid++;
    }
  }

  return {
    values: out,
    report: {
      status: "pixel-grid",
      overlapFraction: valid / total,
      pixelScaleArcsec: null,
      rotationDeg: null,
      detail: `Resampled to ${outWidth}×${outHeight} (no WCS header)`,
    },
  };
}
