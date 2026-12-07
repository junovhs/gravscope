// Dual-pass glowing telemetry filament renderer for FIREPLACE 214 um magnetic streamlines.
// Features:
//  - True geometric width-tapered polygon ribbons (zero vertex beads, razor needle tips)
//  - True GPU Gaussian optical glow (scale-invariant across preview & 8K export)
//  - Three color modes:
//      1. "solid": single Line color
//      2. "intensity": 3-stop gradient driven by real FIREPLACE polarized intensity w (0..1)
//      3. "plane-angle": 2-stop gradient driven by |sin(dtheta)| relative to Galactic plane
//         (0 = parallel, 1 = perpendicular; invariant to 180-deg polarization ambiguity),
//         with real w driving opacity and glow brightness.

function parseHexColor(hex, fallback = "#ffdca8") {
  const clean = (hex || fallback).replace("#", "");
  const full = clean.length === 3
    ? clean[0] + clean[0] + clean[1] + clean[1] + clean[2] + clean[2]
    : clean.padEnd(6, "0");
  const num = parseInt(full.slice(0, 6), 16);
  return [(num >> 16) & 255, (num >> 8) & 255, num & 255];
}

function lerpRgb(a, b, t) {
  const u = Math.max(0, Math.min(1, t));
  return [
    Math.round(a[0] + (b[0] - a[0]) * u),
    Math.round(a[1] + (b[1] - a[1]) * u),
    Math.round(a[2] + (b[2] - a[2]) * u),
  ];
}

function brightenCore(rgb, amount = 0.42) {
  return [
    Math.round(rgb[0] + (255 - rgb[0]) * amount),
    Math.round(rgb[1] + (255 - rgb[1]) * amount),
    Math.round(rgb[2] + (255 - rgb[2]) * amount),
  ];
}

function smoothstep01(x) {
  const t = Math.max(0, Math.min(1, x));
  return t * t * (3 - 2 * t);
}

/**
 * Precompute C1-smoothed sample points, arc lengths, unit normals, per-vertex
 * real polarized-intensity w, and true Galactic plane-angle |sin(dtheta)| for each path.
 */
function getRibbonData(geometry) {
  if (geometry._ribbonCache && geometry._ribbonCache.length === geometry.paths.length) {
    return geometry._ribbonCache;
  }
  const cache = geometry.paths.map((path) => {
    const n = path.length;
    if (n < 2) return null;

    // Build C1-smoothed polyline points via midpoint subdivision so ribbons curve like silk
    const pts = [];
    const w0 = path[0].length >= 3 ? path[0][2] : 0.7;
    pts.push([path[0][0], path[0][1], w0]);

    if (n === 2) {
      const w1 = path[1].length >= 3 ? path[1][2] : 0.7;
      pts.push([path[1][0], path[1][1], w1]);
    } else {
      for (let i = 1; i < n - 1; i++) {
        const ax = i === 1 ? path[0][0] : 0.5 * (path[i - 1][0] + path[i][0]);
        const ay = i === 1 ? path[0][1] : 0.5 * (path[i - 1][1] + path[i][1]);
        const aw = i === 1 ? w0 : 0.5 * ((path[i - 1][2] ?? 0.7) + (path[i][2] ?? 0.7));
        const bx = path[i][0], by = path[i][1], bw = path[i][2] ?? 0.7;
        const cx = i === n - 2 ? path[n - 1][0] : 0.5 * (path[i][0] + path[i + 1][0]);
        const cy = i === n - 2 ? path[n - 1][1] : 0.5 * (path[i][1] + path[i + 1][1]);
        const cw = i === n - 2 ? (path[n - 1][2] ?? 0.7) : 0.5 * (bw + (path[i + 1][2] ?? 0.7));

        // Evaluate quadratic Bezier at u = 0.5 and u = 1.0
        for (const u of [0.5, 1.0]) {
          const mu = 1 - u;
          const x = mu * mu * ax + 2 * mu * u * bx + u * u * cx;
          const y = mu * mu * ay + 2 * mu * u * by + u * u * cy;
          const w = mu * mu * aw + 2 * mu * u * bw + u * u * cw;
          pts.push([x, y, w]);
        }
      }
    }

    const m = pts.length;
    const dist = new Float32Array(m);
    const nx = new Float32Array(m);
    const ny = new Float32Array(m);
    const sinPlane = new Float32Array(m); // |sin(dtheta)| in [0, 1] relative to horizontal Galactic plane

    let total = 0;
    for (let i = 1; i < m; i++) {
      total += Math.hypot(pts[i][0] - pts[i - 1][0], pts[i][1] - pts[i - 1][1]);
      dist[i] = total;
    }
    if (total < 1e-3) return null;

    for (let i = 0; i < m; i++) {
      const pPrev = pts[Math.max(0, i - 1)];
      const pNext = pts[Math.min(m - 1, i + 1)];
      const dx = pNext[0] - pPrev[0];
      const dy = pNext[1] - pPrev[1];
      const len = Math.hypot(dx, dy) || 1;
      nx[i] = -dy / len;
      ny[i] = dx / len;
      // Galactic plane is horizontal (+X/-X) on Galactic-north-up canvas -> |sin(dtheta)| = |dy| / len
      sinPlane[i] = Math.min(1, Math.max(0, Math.abs(dy) / len));
    }

    let sumW = 0, maxW = 0;
    for (let i = 0; i < m; i++) {
      const wv = pts[i][2];
      sumW += wv;
      if (wv > maxW) maxW = wv;
    }
    const meanW = sumW / m;
    // Blend peak & mean intensity so threshold smoothly peels away fainter dust regions
    const intensityScore = 0.65 * maxW + 0.35 * meanW;

    return { pts, dist, total, nx, ny, sinPlane, meanW, maxW, intensityScore };
  });
  geometry._ribbonCache = cache;
  return cache;
}

function sampleFieldAtFraction(arr, dist, total, frac) {
  const target = frac * total;
  let lo = 0, hi = dist.length - 1;
  while (lo < hi - 1) {
    const mid = (lo + hi) >> 1;
    if (dist[mid] <= target) lo = mid;
    else hi = mid;
  }
  const segLen = dist[hi] - dist[lo];
  const u = segLen > 1e-6 ? (target - dist[lo]) / segLen : 0;
  return arr[lo] + (arr[hi] - arr[lo]) * u;
}

function sampleWeightAtFraction(pts, dist, total, frac) {
  const target = frac * total;
  let lo = 0, hi = dist.length - 1;
  while (lo < hi - 1) {
    const mid = (lo + hi) >> 1;
    if (dist[mid] <= target) lo = mid;
    else hi = mid;
  }
  const segLen = dist[hi] - dist[lo];
  const u = segLen > 1e-6 ? (target - dist[lo]) / segLen : 0;
  return pts[lo][2] + (pts[hi][2] - pts[lo][2]) * u;
}

/**
 * Trace a closed geometric tapered ribbon polygon around a streamline.
 * When taper > 0, the half-width smoothly narrows down to a razor needle tip at both ends.
 */
function traceTaperedRibbon(context, ribbon, halfWidth, taperAmount) {
  const { pts, dist, total, nx, ny } = ribbon;
  const m = pts.length;
  // Taper zone extends from 0% (no taper) up to 34% of each end at taperAmount = 1.0
  const taperZone = 0.04 + 0.30 * taperAmount;

  context.beginPath();
  // Forward along left edge (+N)
  for (let i = 0; i < m; i++) {
    const t = dist[i] / total;
    const endCurve = taperAmount > 0.001
      ? Math.pow(smoothstep01(t / taperZone) * smoothstep01((1 - t) / taperZone), 0.72)
      : 1.0;
    const hw = halfWidth * (1 - taperAmount + taperAmount * endCurve);
    const x = pts[i][0] + nx[i] * hw;
    const y = pts[i][1] + ny[i] * hw;
    if (i === 0) context.moveTo(x, y);
    else context.lineTo(x, y);
  }
  // Backward along right edge (-N)
  for (let i = m - 1; i >= 0; i--) {
    const t = dist[i] / total;
    const endCurve = taperAmount > 0.001
      ? Math.pow(smoothstep01(t / taperZone) * smoothstep01((1 - t) / taperZone), 0.72)
      : 1.0;
    const hw = halfWidth * (1 - taperAmount + taperAmount * endCurve);
    context.lineTo(pts[i][0] - nx[i] * hw, pts[i][1] - ny[i] * hw);
  }
  context.closePath();
}

function traceCenterline(context, ribbon) {
  const { pts } = ribbon;
  context.beginPath();
  context.moveTo(pts[0][0], pts[0][1]);
  for (let i = 1; i < pts.length; i++) context.lineTo(pts[i][0], pts[i][1]);
}

export function drawMagnetism(context, geometry, settings, width, height) {
  if (!settings.magneticVisible || settings.magneticOpacity <= 0) return;
  const paths = geometry?.paths;
  if (!paths || paths.length === 0) return;

  const baseOpacity = Math.max(0, Math.min(1, settings.magneticOpacity / 100));
  const thickness = Math.max(0.5, Number(settings.magneticThickness) || 4.0);
  const glow = Math.max(0, Math.min(1, (settings.magneticGlow ?? 65) / 100));
  const taperAmount = Math.max(0, Math.min(1, (settings.magneticTaper ?? 65) / 100));
  const threshold = Math.max(0, Math.min(0.98, (settings.magneticThreshold ?? 0) / 100));
  const density = Math.max(0.05, Math.min(1, (settings.magneticDensity ?? 100) / 100));
  const useIntensity = settings.magneticIntensityShading !== false;
  const dashed = Boolean(settings.magneticDashed);
  const dashLen = Number(settings.magneticDashLength) || 28;
  const showArrows = Boolean(settings.magneticArrows);

  const colorMode = settings.magneticColorMode || "intensity";
  const solidRgb = parseHexColor(settings.magneticColor, "#ffdca8");
  const intLow = parseHexColor(settings.magneticIntLow, "#b86b2a");
  const intMid = parseHexColor(settings.magneticIntMid, "#ffd28a");
  const intHigh = parseHexColor(settings.magneticIntHigh, "#fff7e6");
  const anglePar = parseHexColor(settings.magneticAnglePar, "#ffcb74");
  const anglePerp = parseHexColor(settings.magneticAnglePerp, "#e3b5ff");

  const colorForSample = (wVal, sinVal, isCore) => {
    let rgb;
    if (colorMode === "solid") {
      rgb = solidRgb;
    } else if (colorMode === "plane-angle") {
      rgb = lerpRgb(anglePar, anglePerp, sinVal);
    } else {
      // 3-stop intensity gradient: Low (0) -> Mid (0.5) -> High (1.0)
      rgb = wVal < 0.5
        ? lerpRgb(intLow, intMid, wVal * 2)
        : lerpRgb(intMid, intHigh, (wVal - 0.5) * 2);
    }
    return isCore ? brightenCore(rgb, colorMode === "intensity" ? 0.25 : 0.44) : rgb;
  };

  const ribbons = getRibbonData(geometry);
  // Filter ribbons by real FIREPLACE polarized-intensity threshold + spatially-even density thinning
  const activeRibbons = [];
  for (let pIdx = 0; pIdx < ribbons.length; pIdx++) {
    const ribbon = ribbons[pIdx];
    if (!ribbon) continue;
    if (threshold > 0 && ribbon.intensityScore < threshold) continue;
    // Golden-ratio quasi-random selection gives spatially uniform thinning as density slides 100% -> 10%
    if (density < 0.999 && ((pIdx * 0.61803398875) % 1) > density) continue;
    activeRibbons.push(ribbon);
  }
  if (activeRibbons.length === 0) return;

  const scaleFactor = width / geometry.width;
  const STOPS = [0.0, 0.07, 0.15, 0.28, 0.42, 0.58, 0.72, 0.85, 0.93, 1.0];
  const ALPHA_TAPER_ZONE = 0.14;

  context.save();
  context.scale(scaleFactor, height / geometry.height);
  context.lineCap = "round";
  context.lineJoin = "round";

  const makeStyleForRibbon = (ribbon, passAlphaScale, isCore) => {
    const { pts, dist, total, sinPlane } = ribbon;
    const first = pts[0];
    const last = pts[pts.length - 1];
    const chord = Math.hypot(last[0] - first[0], last[1] - first[1]);

    if (chord > 1e-3) {
      const grad = context.createLinearGradient(first[0], first[1], last[0], last[1]);
      for (const t of STOPS) {
        // Gentle opacity fade at the very ends, coupled with taperAmount
        const endFade = taperAmount > 0.001
          ? smoothstep01(t / ALPHA_TAPER_ZONE) * smoothstep01((1 - t) / ALPHA_TAPER_ZONE)
          : 1.0;
        const alphaTaper = 1 - (0.85 * taperAmount) * (1 - endFade);
        const wVal = sampleWeightAtFraction(pts, dist, total, t);
        const sinVal = sampleFieldAtFraction(sinPlane, dist, total, t);
        const wMod = useIntensity ? 0.30 + 0.70 * wVal : 1.0;
        const rgb = colorForSample(wVal, sinVal, isCore);
        const a = baseOpacity * passAlphaScale * alphaTaper * wMod;
        grad.addColorStop(t, `rgba(${rgb[0]},${rgb[1]},${rgb[2]},${a.toFixed(4)})`);
      }
      return grad;
    }
    const wMid = sampleWeightAtFraction(pts, dist, total, 0.5);
    const sinMid = sampleFieldAtFraction(sinPlane, dist, total, 0.5);
    const rgb = colorForSample(wMid, sinMid, isCore);
    const a = baseOpacity * passAlphaScale * (useIntensity ? 0.30 + 0.70 * wMid : 1.0);
    return `rgba(${rgb[0]},${rgb[1]},${rgb[2]},${a.toFixed(4)})`;
  };

  const renderPass = (widthScale, passAlphaScale, isCore, compositeOp, allowDash, blurPx) => {
    context.globalCompositeOperation = compositeOp;
    const useDash = allowDash && dashed;
    context.setLineDash(useDash ? [dashLen, dashLen * 0.65] : []);
    context.lineWidth = thickness * widthScale;

    for (let pIdx = 0; pIdx < activeRibbons.length; pIdx++) {
      const ribbon = activeRibbons[pIdx];
      if (!ribbon) continue;

      if (blurPx > 0) {
        const wMid = sampleWeightAtFraction(ribbon.pts, ribbon.dist, ribbon.total, 0.5);
        const sinMid = sampleFieldAtFraction(ribbon.sinPlane, ribbon.dist, ribbon.total, 0.5);
        const rgb = colorForSample(wMid, sinMid, false);
        const wMod = useIntensity ? 0.30 + 0.70 * wMid : 1.0;
        context.shadowColor = `rgba(${rgb[0]},${rgb[1]},${rgb[2]},${Math.min(1, baseOpacity * passAlphaScale * 1.45 * wMod).toFixed(4)})`;
        context.shadowBlur = blurPx;
        context.shadowOffsetX = 0;
        context.shadowOffsetY = 0;
      } else {
        context.shadowColor = "transparent";
        context.shadowBlur = 0;
      }

      const style = makeStyleForRibbon(ribbon, passAlphaScale, isCore);
      if (useDash) {
        context.strokeStyle = style;
        traceCenterline(context, ribbon);
        context.stroke();
      } else {
        context.fillStyle = style;
        traceTaperedRibbon(context, ribbon, 0.5 * thickness * widthScale, taperAmount);
        context.fill();
      }
    }
  };

  // Pass 1: True GPU Gaussian optical glow around the tapered ribbon
  if (glow > 0.005) {
    const blurPx = Math.max(1.5, thickness * scaleFactor * (1.2 + 2.8 * glow));
    renderPass(1.15, 0.52 * glow, false, "screen", false, blurPx);
  }

  // Pass 2: Crisp razor-thin bright core ribbon on top
  renderPass(1.0, 0.94, true, "lighter", true, 0);

  // Optional paired headless arrows (OFF by default)
  if (showArrows) {
    context.globalCompositeOperation = "screen";
    context.shadowColor = "transparent";
    context.shadowBlur = 0;
    context.setLineDash([]);
    context.lineWidth = Math.max(1.5, thickness * 0.85);
    for (let pIdx = 0; pIdx < activeRibbons.length; pIdx++) {
      const ribbon = activeRibbons[pIdx];
      if (!ribbon || ribbon.pts.length < 6) continue;
      const pts = ribbon.pts;
      for (const sign of [-1, 1]) {
        const index = Math.round((pts.length - 1) * (0.5 + sign * 0.18));
        const tip = pts[index], tail = pts[index - sign];
        const wTip = tip[2] ?? 0.7;
        const sinTip = ribbon.sinPlane[index];
        const rgb = colorForSample(wTip, sinTip, true);
        const wMod = useIntensity ? 0.30 + 0.70 * wTip : 1.0;
        const angle = Math.atan2(tip[1] - tail[1], tip[0] - tail[0]);
        const size = Math.max(10, thickness * 3.0);
        context.strokeStyle = `rgba(${rgb[0]},${rgb[1]},${rgb[2]},${(baseOpacity * 0.85 * wMod).toFixed(4)})`;
        context.beginPath();
        context.moveTo(tip[0] - size * Math.cos(angle - 0.5), tip[1] - size * Math.sin(angle - 0.5));
        context.lineTo(tip[0], tip[1]);
        context.lineTo(tip[0] - size * Math.cos(angle + 0.5), tip[1] - size * Math.sin(angle + 0.5));
        context.stroke();
      }
    }
  }

  context.restore();
}
