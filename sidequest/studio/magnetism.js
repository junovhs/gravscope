// Dual-pass glowing telemetry filament renderer for FIREPLACE 214 um magnetic streamlines.
// Supports per-vertex real polarized-intensity weights [x, y, w] (0..1) and legacy [x, y].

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

function getArcMetrics(geometry) {
  if (geometry._arcCache && geometry._arcCache.length === geometry.paths.length) {
    return geometry._arcCache;
  }
  const cache = geometry.paths.map((path) => {
    const n = path.length;
    const dist = new Float32Array(n);
    let total = 0;
    for (let i = 1; i < n; i++) {
      total += Math.hypot(path[i][0] - path[i - 1][0], path[i][1] - path[i - 1][1]);
      dist[i] = total;
    }
    return { dist, total };
  });
  geometry._arcCache = cache;
  return cache;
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
  // Brighter near-white tint of the chosen color for the crisp razor-thin filament core
  const coreR = Math.round(r + (255 - r) * 0.54);
  const coreG = Math.round(g + (255 - g) * 0.54);
  const coreB = Math.round(b + (255 - b) * 0.54);

  const arcMetrics = getArcMetrics(geometry);
  const TAPER_FRAC = 0.14; // Smooth organic fade over first & last 14% of arc length

  context.save();
  context.scale(width / geometry.width, height / geometry.height);
  context.lineCap = "round";
  context.lineJoin = "round";

  const drawPass = (passWidthScale, passAlphaScale, rgbStr, compositeOp, allowDash) => {
    context.globalCompositeOperation = compositeOp;
    context.setLineDash(allowDash && dashed ? [dashLen, dashLen * 0.65] : []);

    for (let pIdx = 0; pIdx < paths.length; pIdx++) {
      const path = paths[pIdx];
      const n = path.length;
      if (n < 2) continue;
      const { dist, total } = arcMetrics[pIdx];
      if (total < 1e-3) continue;

      if (allowDash && dashed) {
        // Dashed mode: stroke full polyline with smooth start-to-end linear gradient
        let wAvg = 0;
        for (let i = 0; i < n; i++) wAvg += path[i].length >= 3 ? path[i][2] : 0.7;
        wAvg /= n;
        const wMod = useIntensity ? 0.30 + 0.70 * wAvg : 1.0;
        const alpha = baseOpacity * passAlphaScale * wMod;
        if (alpha <= 0.004) continue;
        const first = path[0], last = path[n - 1];
        const grad = context.createLinearGradient(first[0], first[1], last[0], last[1]);
        grad.addColorStop(0, `rgba(${rgbStr},0)`);
        grad.addColorStop(TAPER_FRAC, `rgba(${rgbStr},${alpha.toFixed(4)})`);
        grad.addColorStop(1 - TAPER_FRAC, `rgba(${rgbStr},${alpha.toFixed(4)})`);
        grad.addColorStop(1, `rgba(${rgbStr},0)`);
        context.strokeStyle = grad;
        context.lineWidth = thickness * passWidthScale;
        context.beginPath();
        context.moveTo(first[0], first[1]);
        for (let i = 1; i < n; i++) context.lineTo(path[i][0], path[i][1]);
        context.stroke();
        continue;
      }

      // Continuous filament mode: per-segment organic arc-length taper + real polarized intensity w
      for (let i = 0; i < n - 1; i++) {
        const a = path[i];
        const bPt = path[i + 1];
        const tMid = (0.5 * (dist[i] + dist[i + 1])) / total;
        const taper = smoothstep01(tMid / TAPER_FRAC) * smoothstep01((1 - tMid) / TAPER_FRAC);
        if (taper <= 0.005) continue;

        const wA = a.length >= 3 ? a[2] : 0.7;
        const wB = bPt.length >= 3 ? bPt[2] : 0.7;
        const wMid = 0.5 * (wA + wB);
        const wMod = useIntensity ? 0.30 + 0.70 * wMid : 1.0;

        const segAlpha = baseOpacity * passAlphaScale * taper * wMod;
        if (segAlpha <= 0.003) continue;

        // Subtle organic width taper near ends (45% -> 100%)
        const wScale = 0.45 + 0.55 * taper;
        context.lineWidth = thickness * passWidthScale * wScale;
        context.strokeStyle = `rgba(${rgbStr},${segAlpha.toFixed(4)})`;
        context.beginPath();
        context.moveTo(a[0], a[1]);
        context.lineTo(bPt[0], bPt[1]);
        context.stroke();
      }
    }
  };

  const tintRgb = `${r},${g},${b}`;
  const coreRgb = `${coreR},${coreG},${coreB}`;

  // Pass 1: Two-ring feathered additive energy halo (scale-invariant on 1200px preview & 8K export)
  if (glow > 0.005) {
    drawPass(4.2, 0.16 * glow, tintRgb, "screen", false);
    drawPass(2.3, 0.30 * glow, tintRgb, "lighter", false);
  }

  // Pass 2: Crisp razor-thin bright core on top
  drawPass(1.0, 0.94, coreRgb, "lighter", true);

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
