const clamp = (x, lo = 0, hi = 1) => Math.min(hi, Math.max(lo, x));
const knots = [0, .16, .36, .63, .85, 1];
const curveKeys = ["shadows", "lowerMid", "upperMid", "highlights"];
const linearize = x => x <= .04045 ? x / 12.92 : ((x + .055) / 1.055) ** 2.4;
const encode = x => x <= .0031308 ? 12.92 * x : 1.055 * x ** (1 / 2.4) - .055;
const smooth = (a, b, x) => { const t = clamp((x - a) / (b - a)); return t * t * (3 - 2 * t); };
export const toneGroups = [
  ["Levels", [
    ["exposure", "Exposure", -3, 3, .05, 0, " EV"],
    ["black", "Black point", 0, 40, .1, 0, "%"],
    ["white", "White point", 45, 100, .1, 100, "%"],
  ]],
  ["Tone Curve", [
    ["shadows", "Shadows", -100, 100, 1, 0, ""],
    ["lowerMid", "Lower mids", -100, 100, 1, 0, ""],
    ["upperMid", "Upper mids", -100, 100, 1, 0, ""],
    ["highlights", "Highlights", -100, 100, 1, 0, ""],
  ]],
  ["Sky & Faint Detail", [
    ["sky", "Sky brightness", -100, 100, 1, 0, ""],
    ["toe", "Shadow softness", -100, 100, 1, 0, ""],
    ["faint", "Faint-detail lift", 0, 100, 1, 0, ""],
  ]],
  ["Highlight Roll-off", [
    ["knee", "Shoulder start", 40, 95, 1, 72, "%"],
    ["compression", "Compression", 0, 100, 1, 0, "%"],
    ["protect", "Core protection", 0, 100, 1, 0, "%"],
    ["highlightColor", "Highlight color", 0, 150, 1, 100, "%"],
  ]],
  ["RGB Balance", [
    ["red", "Red gain", -100, 100, 1, 0, "%"],
    ["green", "Green gain", -100, 100, 1, 0, "%"],
    ["blue", "Blue gain", -100, 100, 1, 0, "%"],
  ]],
];
const controls = toneGroups.flatMap(([, fields]) => fields);
const defaults = Object.fromEntries(controls.map(([key, , , , , value]) => [key, value]));

export function normalizeTone(input) {
  const value = Object.fromEntries(controls.map(([key, , min, max, , initial]) => [
    key, Number.isFinite(input?.[key]) ? clamp(input[key], min, max) : initial,
  ]));
  return { ...value, white: Math.max(value.white, value.black + 5), linked: input?.linked !== false };
}

function curveHeights(tone) {
  return knots.map((x, i) => {
    if (!i || i === knots.length - 1) return x;
    const amount = tone[curveKeys[i - 1]] / 100;
    return x + amount * .47 * (amount < 0 ? x - knots[i - 1] : knots[i + 1] - x);
  });
}

function curveAt(x, heights) {
  let i = 0;
  while (i < knots.length - 2 && x > knots[i + 1]) i++;
  const slopes = (a, b) => (heights[b] - heights[a]) / (knots[b] - knots[a]);
  const average = (a, b) => 2 * a * b / (a + b);
  const dx = knots[i + 1] - knots[i], t = (x - knots[i]) / dx;
  const m = slopes(i, i + 1);
  const a = i ? average(slopes(i - 1, i), m) : m;
  const b = i + 2 < heights.length ? average(m, slopes(i + 1, i + 2)) : m;
  return heights[i] + (heights[i + 1] - heights[i]) * t * t * (3 - 2 * t)
    + dx * t * (1 - t) * (a * (1 - t) - b * t);
}

export function toneCurve(input) {
  const values = normalizeTone(input);
  const points = curveHeights(values);
  return {
    points: knots.map((x, i) => [x, points[i]]).slice(1, -1),
    samples: Array.from({ length: 97 }, (_, i) => curveAt(i / 96, points)),
  };
}

export function makeTone(input) {
  if (!input) return null;
  const t = normalizeTone(input);
  if (Object.keys(defaults).every(key => t[key] === defaults[key])) return null;
  const exposure = 2 ** t.exposure;
  const black = t.black / 100, white = t.white / 100;
  const knee = t.knee / 100, shoulder = t.compression / 24;
  const heights = curveHeights(t);
  const table = new Float32Array(4097);
  for (let i = 0; i < table.length; i++) {
    const source = i / 4096;
    let x = (encode(linearize(source) * exposure) - black) / (white - black);
    if (x > 0 && x < 1) x = curveAt(x, heights);
    if (x > 0 && x < .32) {
      const low = x / .32;
      x += (t.sky / 100) * .062 * low * (1 - low) ** 2 * 5;
      x += (t.toe / 100) * .075 * Math.sqrt(low) * (1 - low) ** 3;
    }
    if (x > 0 && x < .54) {
      const low = x / .54;
      x += (t.faint / 100) * .095 * (16 * low * low * (1 - low) ** 2);
    }
    if (shoulder && x > knee) x = knee + (1 - Math.exp(-shoulder * (x - knee))) / shoulder;
    x += (source - x) * (t.protect / 100) * smooth(.60, .99, source);
    table[i] = i ? Math.max(table[i - 1], x) : x;
  }
  return { table, gains: [2 ** (t.red/100), 2 ** (t.green/100), 2 ** (t.blue/100)],
    linked: t.linked, color: t.highlightColor / 100 - 1, knee };
}

// Source and destination may alias. Diagnostics never modify these graded pixels.
export function applyTone(source, transform, out = source) {
  if (!transform) {
    if (source !== out) out.set(source);
    return out;
  }
  const { table, gains: [gr, gg, gb], linked, color, knee } = transform;
  for (let i = 0; i < source.length; i += 4) {
    const alpha = source[i + 3];
    if (!alpha) {
      out[i] = out[i + 1] = out[i + 2] = out[i + 3] = 0;
      continue;
    }
    const r = source[i], g = source[i + 1], b = source[i + 2];
    const original = .2126*r + .7152*g + .0722*b;
    let rr = r*gr, rg = g*gg, rb = b*gb;
    const balanced = .2126*rr + .7152*rg + .0722*rb;
    if (linked && balanced > 0) {
      const gain = original / balanced;
      rr *= gain; rg *= gain; rb *= gain;
    }
    const light = linked ? original : balanced;
    const position = Math.min(4096, Math.max(0, light * (4096 / 255)));
    const low = position | 0;
    const tone = 255 * (table[low] + (table[Math.min(4096, low + 1)] - table[low]) * (position - low));
    const strength = tone > 0 ? Math.max(0, tone / Math.max(5, light)) : 0;
    // Include bright individual channels, which can clip before luma reaches the shoulder.
    const brightChannel = color ? Math.max(r, g, b, tone) / 255 : 0;
    const chroma = strength * (1 + color * smooth(knee, 1, brightChannel));
    out[i] = tone + (rr - light) * chroma;
    out[i + 1] = tone + (rg - light) * chroma;
    out[i + 2] = tone + (rb - light) * chroma;
    out[i + 3] = alpha;
  }
  return out;
}
