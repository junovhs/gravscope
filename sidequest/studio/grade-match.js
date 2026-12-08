/**
 * Match Reference Grade — fits Lightfield's live tone & color sliders to match
 * any reference PNG/JPG/WebP image (e.g. matching a 2005 Hubble epoch to a
 * graded 2026 Roman epoch so both look cohesive in a blink or side-by-side).
 */

const QUANTILES_LUMA = [0.02, 0.10, 0.25, 0.50, 0.75, 0.90, 0.98];
const QUANTILES_CH = [0.10, 0.25, 0.50, 0.75, 0.90];

function sampleQuantiles(sorted, qs) {
  const n = sorted.length;
  if (!n) return qs.map(() => 0);
  return qs.map((q) => sorted[Math.min(n - 1, Math.max(0, Math.floor(q * (n - 1))))]);
}

export function computeColorStats(rgba, pixelStep = 1) {
  const totalPixels = Math.floor(rgba.length / 4);
  const step = Math.max(1, pixelStep);
  const rs = [];
  const gs = [];
  const bs = [];
  const ys = [];
  const cs = [];
  let sumRB = 0;
  let sumTint = 0;

  for (let p = 0; p < totalPixels; p += step) {
    const o = p * 4;
    if (rgba[o + 3] < 16) continue;
    const r = rgba[o];
    const g = rgba[o + 1];
    const b = rgba[o + 2];
    const y = 0.2126 * r + 0.7152 * g + 0.0722 * b;
    const c = Math.max(r, g, b) - Math.min(r, g, b);
    rs.push(r);
    gs.push(g);
    bs.push(b);
    ys.push(y);
    cs.push(c);
    sumRB += r - b;
    sumTint += g - 0.5 * (r + b);
  }

  const n = Math.max(1, ys.length);
  rs.sort((a, b) => a - b);
  gs.sort((a, b) => a - b);
  bs.sort((a, b) => a - b);
  ys.sort((a, b) => a - b);
  cs.sort((a, b) => a - b);

  return {
    luma: sampleQuantiles(ys, QUANTILES_LUMA),
    r: sampleQuantiles(rs, QUANTILES_CH),
    g: sampleQuantiles(gs, QUANTILES_CH),
    b: sampleQuantiles(bs, QUANTILES_CH),
    chroma: sampleQuantiles(cs, QUANTILES_CH),
    meanRB: sumRB / n,
    meanTint: sumTint / n,
  };
}

export function statsLoss(a, b) {
  let err = 0;
  for (let i = 0; i < a.luma.length; i++) {
    const d = a.luma[i] - b.luma[i];
    err += 2.2 * d * d;
  }
  for (let i = 0; i < a.r.length; i++) {
    const dr = a.r[i] - b.r[i];
    const dg = a.g[i] - b.g[i];
    const db = a.b[i] - b.b[i];
    const dc = a.chroma[i] - b.chroma[i];
    err += 1.0 * (dr * dr + dg * dg + db * db) + 1.4 * dc * dc;
  }
  const drb = a.meanRB - b.meanRB;
  const dt = a.meanTint - b.meanTint;
  err += 3.0 * drb * drb + 3.0 * dt * dt;
  return Math.sqrt(err / 29);
}

const MATCH_PARAMS = [
  ["exposure", 4, 1],
  ["sky", 20, 4],
  ["detail", 18, 4],
  ["midtones", 14, 3],
  ["contrast", 14, 3],
  ["highlights", 18, 4],
  ["warmth", 14, 3],
  ["tint", 14, 3],
  ["red", 12, 3],
  ["green", 12, 3],
  ["blue", 12, 3],
  ["color", 20, 4],
];

export function solveGradeMatch({ refStats, currentSettings, renderSample, bounds, allowColor = true }) {
  const best = { ...currentSettings };
  const evalSettings = (cand) => statsLoss(computeColorStats(renderSample(cand), 1), refStats);

  const beforeLoss = evalSettings(best);
  let bestLoss = beforeLoss;

  const params = allowColor
    ? MATCH_PARAMS
    : MATCH_PARAMS.filter(([id]) => !["warmth", "tint", "red", "green", "blue", "color"].includes(id));

  for (let pass = 0; pass < 2; pass++) {
    for (const [id, coarse, fine] of params) {
      const bound = bounds[id];
      if (!bound) continue;
      let step = pass === 0 ? coarse : fine;
      const minStep = pass === 0 ? Math.max(1, Math.round(coarse / 2)) : 1;

      while (step >= minStep) {
        let improved = false;
        for (const dir of [-1, 1]) {
          const nextVal = Math.max(bound.min, Math.min(bound.max, Math.round(best[id] + dir * step)));
          if (nextVal === best[id]) continue;
          const cand = { ...best, [id]: nextVal };
          const loss = evalSettings(cand);
          if (loss + 1e-4 < bestLoss) {
            best[id] = nextVal;
            bestLoss = loss;
            improved = true;
            break;
          }
        }
        if (!improved) step = Math.floor(step / 2);
      }
    }
  }

  return { matchedSettings: best, beforeLoss, afterLoss: bestLoss };
}

export async function extractReferenceStatsFromFile(file) {
  const bitmap = await createImageBitmap(file);
  const scale = Math.min(1, 320 / Math.max(bitmap.width, bitmap.height));
  const w = Math.max(1, Math.round(bitmap.width * scale));
  const h = Math.max(1, Math.round(bitmap.height * scale));
  const canvas = document.createElement("canvas");
  canvas.width = w;
  canvas.height = h;
  const ctx = canvas.getContext("2d", { willReadFrequently: true });
  ctx.drawImage(bitmap, 0, 0, w, h);
  bitmap.close?.();
  const { data } = ctx.getImageData(0, 0, w, h);
  return computeColorStats(data, 1);
}
