import type { GradeParams, LayerState, LayerStats } from "./types";

export const DEFAULT_GRADE: GradeParams = {
  autoStretch: true,
  palette: "natural",
  exposure: 0,
  sky: 0.25,
  faintDetail: 62,
  midtones: 0,
  contrast: 8,
  highlights: 55,
  saturation: 112,
  warmth: 0,
  tint: 0,
  scnrGreen: 0,
  thermalFloor: 0,
  thermalGamma: 100,
  thermalSaturation: 115,
  thermalCore: 55,
  radioFloor: 0,
  radioGamma: 100,
  radioSaturation: 105,
  radioSpine: 20,
  xrayFloor: 0,
  xrayGamma: 100,
  xraySaturation: 105,
  xrayContrast: 0,
};

export const STRETCH_LUT_SIZE = 2048;

/**
 * Precompute a 2049-entry transfer LUT mapping linear x in [0, 1] -> stretched y in [0, 1].
 * Eliminates all per-pixel Math.asinh / Math.pow calls for instant 60-120fps grading.
 */
export function buildStretchLut(
  layerGain: number,
  grade: GradeParams,
  compareLinear = false,
  kindGamma = 100,
  kindContrast = 0
): Float32Array {
  const lut = new Float32Array(STRETCH_LUT_SIZE + 1);
  const evMul = Math.pow(2, grade.exposure * 0.85) * layerGain;
  const q = 0.5 + (grade.faintDetail / 100) * 28;
  const denom = Math.asinh(q);
  const h = (grade.highlights / 100) * 1.4;
  const gamma = grade.midtones !== 0 ? Math.pow(2, -grade.midtones / 60) : 1;
  const c = 1 + grade.contrast / 75;
  const kGammaExp = kindGamma !== 100 ? 100 / kindGamma : 1;
  const kContrastMul = 1 + kindContrast / 70;

  for (let i = 1; i <= STRETCH_LUT_SIZE; i++) {
    const xRaw = i / STRETCH_LUT_SIZE;
    if (compareLinear) {
      lut[i] = xRaw;
      continue;
    }
    const x = xRaw * evMul;
    let y = !grade.autoStretch && grade.faintDetail === 0 ? Math.min(1, x) : Math.asinh(q * x) / denom;
    if (grade.highlights > 0 && y > 0.5) {
      y = y / (1 + h * (y - 0.5));
    }
    if (gamma !== 1) {
      y = Math.pow(Math.max(0, Math.min(1, y)), gamma);
    }
    if (grade.contrast !== 0) {
      y = 0.5 + (y - 0.5) * c;
    }
    y = Math.max(0, Math.min(1, y));
    if (kGammaExp !== 1 && y > 0) {
      y = Math.pow(y, kGammaExp);
    }
    if (kindContrast !== 0) {
      y = Math.max(0, Math.min(1, 0.5 + (y - 0.5) * kContrastMul));
    }
    lut[i] = y;
  }
  return lut;
}

export function computeBlackAndSpan(
  stats: LayerStats,
  blackOffsetSigma: number,
  grade: GradeParams
): { blackPoint: number; invSpan: number } {
  if (!grade.autoStretch) {
    const floorShift = (grade.sky + blackOffsetSigma) * 0.05;
    return { blackPoint: floorShift, invSpan: 1 / Math.max(0.05, 1 - floorShift) };
  }
  const blackPoint = stats.median + (grade.sky + blackOffsetSigma) * stats.madSigma;
  const span = Math.max(stats.p999 - blackPoint, stats.madSigma * 12, 1e-6);
  return { blackPoint, invSpan: 1 / span };
}

/**
 * Downsample a Float32Array plane to <= maxEdge pixels on the long side for instant 60fps preview.
 * Export PNG always uses the full-resolution alignedValues buffer.
 */
export function buildPreviewPlane(
  values: Float32Array,
  width: number,
  height: number,
  maxEdge = 600
): { values: Float32Array; width: number; height: number } {
  const maxDim = Math.max(width, height);
  if (maxDim <= maxEdge) {
    return { values, width, height };
  }
  const scale = maxEdge / maxDim;
  const pw = Math.max(2, Math.round(width * scale));
  const ph = Math.max(2, Math.round(height * scale));
  const out = new Float32Array(pw * ph);
  const stepX = width / pw;
  const stepY = height / ph;

  for (let py = 0; py < ph; py++) {
    const sy = Math.min(height - 1, Math.floor((py + 0.5) * stepY));
    const srcRow = sy * width;
    const dstRow = py * pw;
    for (let px = 0; px < pw; px++) {
      const sx = Math.min(width - 1, Math.floor((px + 0.5) * stepX));
      out[dstRow + px] = values[srcRow + sx];
    }
  }
  return { values: out, width: pw, height: ph };
}

/**
 * Compute robust sigma-clipped statistics (median, MAD sigma, percentiles) on a Float32Array.
 * Subsamples deterministically when the plane exceeds ~120k pixels for interactive speed.
 */
export function computeLayerStats(values: Float32Array): LayerStats {
  const n = values.length;
  const stride = Math.max(1, Math.floor(n / 120_000));
  const sample: number[] = [];
  let min = Infinity;
  let max = -Infinity;
  let validCount = 0;

  for (let i = 0; i < n; i += stride) {
    const v = values[i];
    if (!Number.isFinite(v)) continue;
    validCount++;
    if (v < min) min = v;
    if (v > max) max = v;
    sample.push(v);
  }

  if (sample.length === 0) {
    return {
      median: 0,
      madSigma: 1,
      p01: 0,
      p50: 0,
      p99: 1,
      p999: 1,
      min: 0,
      max: 1,
      validCount: 0,
    };
  }

  sample.sort((a, b) => a - b);
  const at = (p: number): number => sample[Math.min(sample.length - 1, Math.max(0, Math.floor(p * (sample.length - 1))))];

  const p01 = at(0.01);
  const p50 = at(0.5);
  const p99 = at(0.99);
  const p999 = at(0.999);

  const absDev = new Float64Array(sample.length);
  for (let i = 0; i < sample.length; i++) {
    absDev[i] = Math.abs(sample[i] - p50);
  }
  absDev.sort();
  const mad = absDev[Math.floor(absDev.length * 0.5)];
  const madSigma = Math.max(mad * 1.4826, (p99 - p50) * 0.02, 1e-9);

  return {
    median: p50,
    madSigma,
    p01,
    p50,
    p99,
    p999,
    min,
    max,
    validCount,
  };
}

/**
 * Stretch a single linear pixel value into [0, 1] using background pedestal subtraction,
 * generalized asinh hyperbolic stretch, midtone transfer, and soft highlight protection.
 */
export function stretchPixel(
  value: number,
  stats: LayerStats,
  blackOffsetSigma: number,
  layerGain: number,
  grade: GradeParams,
  compareLinear = false
): number {
  if (!Number.isFinite(value)) return 0;

  let x: number;
  if (!grade.autoStretch) {
    // Pre-balanced FITS mode: preserve calibrated [0, 1] scale without per-channel MAD cast
    const floorShift = (grade.sky + blackOffsetSigma) * 0.05;
    x = (value - floorShift) / Math.max(0.05, 1 - floorShift);
  } else {
    // Pedestal subtraction anchored to robust background median + sigma shift
    const blackPoint = stats.median + (grade.sky + blackOffsetSigma) * stats.madSigma;
    const whiteSpan = Math.max(stats.p999 - blackPoint, stats.madSigma * 12, 1e-6);
    x = (value - blackPoint) / whiteSpan;
  }
  if (x <= 0) return 0;

  if (compareLinear) {
    return Math.min(1, x);
  }

  // Exposure + per-layer gain
  const evMul = Math.pow(2, grade.exposure * 0.85) * layerGain;
  x *= evMul;

  let y: number;
  if (!grade.autoStretch && grade.faintDetail === 0) {
    y = Math.min(1, x);
  } else {
    // Generalized asinh stretch (lifts faint nebulae/dust without blowing out cores)
    const q = 0.5 + (grade.faintDetail / 100) * 28;
    const denom = Math.asinh(q);
    y = Math.asinh(q * x) / denom;
  }

  // Soft highlight compression
  if (grade.highlights > 0 && y > 0.5) {
    const h = (grade.highlights / 100) * 1.4;
    y = y / (1 + h * Math.max(0, y - 0.5));
  }

  // Midtones gamma curve
  if (grade.midtones !== 0) {
    const gamma = Math.pow(2, -grade.midtones / 60);
    y = Math.pow(Math.max(0, Math.min(1, y)), gamma);
  }

  // S-curve contrast around 0.5
  if (grade.contrast !== 0) {
    const c = 1 + grade.contrast / 75;
    y = 0.5 + (y - 0.5) * c;
  }

  return Math.max(0, Math.min(1, y));
}

/**
 * Automatically neutralize sky backgrounds and balance relative channel gains
 * across all loaded layers.
 */
export function autoBalanceLayers(layers: LayerState[]): void {
  for (const layer of layers) {
    layer.gain = 1.0;
    if (layer.role === "radio" || layer.role === "xray") {
      // Radio & X-ray overlays look cleaner when lifted slightly above the noise floor
      layer.blackOffset = 1.2;
    } else {
      layer.blackOffset = 0;
    }
  }
}
