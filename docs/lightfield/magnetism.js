// Dual-pass glowing telemetry filament renderer for FIREPLACE 214 um magnetic streamlines.
// Draws each streamline as a single continuous unbroken stroke (zero interior vertex beads/dots)
// with multi-stop real polarized-intensity shading [x, y, w] and smooth 14% organic end tapers.

function parseHexColor(hex) {
  const clean = (hex || "#ffdca8").replace("#", "");
  const full = clean.length === 3
    ? clean[0] + clean[0] + clean[1] + clean[1] + clean[2] + clean[2]
    : clean.padEnd(6, "0");
  const num = parseInt(full.slice(0, 6), 16);
  return [(num >> 16) & 255, (num >> 8) & 255, num & 255];
}

function smoothstep01(x) {
  const t = Math.max(0, Math.min(1, x));
  return t * t * (3 - 2 * t);
}

function getPathMetrics(geometry) {
  if (geometry._pathMetrics && geometry._pathMetrics.length === geometry.paths.length) {
    return geometry._pathMetrics;
  }
  const metrics = geometry.paths.map((path) => {
    const n = path.length;
    const dist = new Float32Array(n);
    let total = 0;
    for (let i = 1; i < n; i++) {
      total += Math.hypot(path[i][0] - path[i - 1][0], path[i][1] - path[i - 1][1]);
      dist[i] = total;
    }
    return { dist, total };
  });
  geometry._pathMetrics = metrics;
  return metrics;
}

function sampleWeightAtFraction(path, dist, total, frac) {
  const target = frac * total;
  let lo = 0, hi = path.length - 1;
  while (lo < hi - 1) {
    const mid = (lo + hi) >> 1;
    if (dist[mid] <= target) lo = mid;
    else hi = mid;
  }
  const segLen = dist[hi] - dist[lo];
  const u = segLen > 1e-6 ? (target - dist[lo]) / segLen : 0;
  const wA = path[lo].length >= 3 ? path[lo][2] : 0.7;
  const wB = path[hi].length >= 3 ? path[hi][2] : 0.7;
  return wA + (wB - wA) * u;
}

function traceSmoothPolyline(context, path) {
  const n = path.length;
  context.beginPath();
  context.moveTo(path[0][0], path[0][1]);
  if (n === 2) {
    context.lineTo(path[1][0], path[1][1]);
    return;
  }
  // Quadratic midpoint smoothing produces razor-sleek C1 curves with zero kinks or vertex overlap
  for (let i = 1; i < n - 1; i++) {
    const mx = 0.5 * (path[i][0] + path[i + 1][0]);
    const my = 0.5 * (path[i][1] + path[i + 1][1]);
    context.quadraticCurveTo(path[i][0], path[i][1], mx, my);
  }
  context.lineTo(path[n - 1][0], path[n - 1][1]);
}

export function drawMagnetism(context, geometry, settings, width, height) {
  if (!settings.magneticVisible || settings.magneticOpacity <= 0) return;
  const paths = geometry?.paths;
  if (!paths || paths.length === 0) return;

  const baseOpacity = Math.max(0, Math.min(1, settings.magneticOpacity / 100));
  const thickness = Math.max(0.5, Number(settings.magneticThickness) || 4.0);
  const glow = Math.max(0, Math.min(1, (settings.magneticGlow ?? 65) / 100));
  const useIntensity = settings.magneticIntensityShading !== false;
  const dashed = Boolean(settings.magneticDashed);
  const dashLen = Number(settings.magneticDashLength) || 28;
  const showArrows = Boolean(settings.magneticArrows);

  const [r, g, b] = parseHexColor(settings.magneticColor || "#ffdca8");
  const coreR = Math.round(r + (255 - r) * 0.54);
  const coreG = Math.round(g + (255 - g) * 0.54);
  const coreB = Math.round(b + (255 - b) * 0.54);
  const tintRgb = `${r},${g},${b}`;
  const coreRgb = `${coreR},${coreG},${coreB}`;

  const metrics = getPathMetrics(geometry);
  const TAPER_FRAC = 0.14;
  const STOPS = [0.0, 0.07, 0.14, 0.28, 0.42, 0.58, 0.72, 0.86, 0.93, 1.0];

  context.save();
  context.scale(width / geometry.width, height / geometry.height);
  context.lineCap = "round";
  context.lineJoin = "round";

  const scaleFactor = width / geometry.width;

  const drawPass = (passWidthScale, passAlphaScale, rgbStr, compositeOp, allowDash, blurPx = 0) => {
    context.globalCompositeOperation = compositeOp;
    context.lineWidth = thickness * passWidthScale;
    context.setLineDash(allowDash && dashed ? [dashLen, dashLen * 0.65] : []);
    if (blurPx > 0) {
      context.shadowColor = `rgba(${rgbStr},${Math.min(1, baseOpacity * passAlphaScale * 1.45).toFixed(4)})`;
      context.shadowBlur = blurPx;
      context.shadowOffsetX = 0;
      context.shadowOffsetY = 0;
    } else {
      context.shadowColor = "transparent";
      context.shadowBlur = 0;
    }

    for (let pIdx = 0; pIdx < paths.length; pIdx++) {
      const path = paths[pIdx];
      const n = path.length;
      if (n < 2) continue;
      const { dist, total } = metrics[pIdx];
      if (total < 1e-3) continue;

      const first = path[0];
      const last = path[n - 1];
      const chord = Math.hypot(last[0] - first[0], last[1] - first[1]);

      if (chord > 1e-3) {
        const grad = context.createLinearGradient(first[0], first[1], last[0], last[1]);
        for (const t of STOPS) {
          const taper = smoothstep01(t / TAPER_FRAC) * smoothstep01((1 - t) / TAPER_FRAC);
          const wVal = useIntensity ? sampleWeightAtFraction(path, dist, total, t) : 1.0;
          const wMod = useIntensity ? 0.30 + 0.70 * wVal : 1.0;
          const a = baseOpacity * passAlphaScale * taper * wMod;
          grad.addColorStop(t, `rgba(${rgbStr},${a.toFixed(4)})`);
        }
        context.strokeStyle = grad;
      } else {
        const wMid = useIntensity ? sampleWeightAtFraction(path, dist, total, 0.5) : 1.0;
        const a = baseOpacity * passAlphaScale * (useIntensity ? 0.30 + 0.70 * wMid : 1.0);
        context.strokeStyle = `rgba(${rgbStr},${a.toFixed(4)})`;
      }

      traceSmoothPolyline(context, path);
      context.stroke();
    }
  };

  // Pass 1: True GPU Gaussian optical glow (zero hard-edged outer bands at any thickness or zoom!)
  if (glow > 0.005) {
    const blurPx = Math.max(1.5, thickness * scaleFactor * (1.2 + 2.8 * glow));
    drawPass(1.15, 0.52 * glow, tintRgb, "screen", false, blurPx);
  }

  // Pass 2: Crisp razor-thin bright core on top (no shadow)
  drawPass(1.0, 0.94, coreRgb, "lighter", true, 0);

  // Optional paired headless arrows (OFF by default)
  if (showArrows) {
    context.globalCompositeOperation = "screen";
    context.setLineDash([]);
    context.lineWidth = Math.max(1.5, thickness * 0.85);
    for (let pIdx = 0; pIdx < paths.length; pIdx++) {
      const path = paths[pIdx];
      if (path.length < 6) continue;
      for (const sign of [-1, 1]) {
        const index = Math.round((path.length - 1) * (0.5 + sign * 0.18));
        const tip = path[index], tail = path[index - sign];
        const wTip = tip.length >= 3 ? tip[2] : 0.7;
        const wMod = useIntensity ? 0.30 + 0.70 * wTip : 1.0;
        const angle = Math.atan2(tip[1] - tail[1], tip[0] - tail[0]);
        const size = Math.max(10, thickness * 3.0);
        context.strokeStyle = `rgba(${coreRgb},${(baseOpacity * 0.85 * wMod).toFixed(4)})`;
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
