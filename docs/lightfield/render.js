function toneTable(settings, skyStep) {
  const black = -settings.sky * skyStep;
  const strength = Math.exp(settings.detail * 0.062);
  const normalization = Math.asinh(strength);
  const compression = settings.highlights / 125;
  const exposure = 2 ** (settings.exposure / 10);
  const gamma = 0.88 * Math.exp(-settings.midtones / 125);
  const contrast = 1 + settings.contrast / 95;
  const table = new Float32Array(65537);
  for (let i = 0; i < table.length; i++) {
    const level = Math.max(i / 16384 - black, 0) * exposure;
    const stretched = Math.asinh(strength * level) / normalization;
    const mapped = Math.pow(-Math.expm1(-1.9 * stretched / (1 + compression * stretched)), gamma);
    const pivot = 0.24;
    const adjusted = mapped <= pivot
      ? pivot * (mapped / pivot) ** contrast
      : 1 - (1 - pivot) * ((1 - mapped) / (1 - pivot)) ** contrast;
    table[i] = 255 * adjusted;
  }
  return table;
}

export function makeGrade(settings, skyStep) {
  return {
    table: toneTable(settings, skyStep),
    saturation: settings.color / 100,
    redGain: 2 ** (settings.warmth / 100 + settings.tint / 220 + settings.red / 75),
    greenGain: 2 ** (-settings.tint / 140 + settings.green / 75),
    blueGain: 2 ** (-settings.warmth / 100 + settings.tint / 220 + settings.blue / 75),
  };
}

export function paintPixel(out, index, grade, red, green, blue, light, balanceFloor, chroma) {
  if (!Number.isFinite(red) || (light !== undefined && !Number.isFinite(light))) {
    out[index + 3] = 0;
    return NaN;
  }
  const r = Math.max(0, red) * grade.redGain;
  const g = Math.max(0, green) * grade.greenGain;
  const b = Math.max(0, blue) * grade.blueGain;
  const mix = 0.24 * r + 0.66 * g + 0.10 * b;
  const lum = light === undefined ? mix : Math.max(0, light);
  const tone = grade.table[Math.min(65536, Math.round(lum * 16384))];
  const scale = chroma * 0.72 * grade.saturation * tone / Math.max(mix, balanceFloor);
  out[index] = tone + (r - mix) * scale;
  out[index + 1] = tone + (g - mix) * scale;
  out[index + 2] = tone + (b - mix) * scale;
  out[index + 3] = 255;
  return tone;
}

// Match the working grid's block centers to the native samples. Only color is
// resampled. The brightness passed to paintPixel always comes from native VIS.
export function firstIndexAtOrAfter(indices, value, stride = 1) {
  let low = 0;
  let high = indices.length / stride;
  while (low < high) {
    const mid = Math.floor((low + high) / 2);
    if (indices[mid * stride] < value) low = mid + 1;
    else high = mid;
  }
  return low * stride;
}

export function prepareNativeRows({ width, height, previewWidth, previewHeight, planes, vis,
  nativePatch, colorPatch, clean, mono, grade }) {
  const channels = 4;
  const color = clean && colorPatch ? planes.slice() : planes;
  const neutral = clean && colorPatch ? new Float32Array(previewWidth * previewHeight) : null;
  if (neutral) {
    for (let i = 0; i < colorPatch.indices.length; i++) {
      const index = colorPatch.indices[i];
      const offset = i * 5;
      color.set(colorPatch.values.subarray(offset, offset + 3), index * channels);
      neutral[index] = colorPatch.values[offset + 4];
    }
  }
  const xf = new Float32Array(width);
  const x0 = new Uint32Array(width);
  const x1 = new Uint32Array(width);
  for (let x = 0; x < width; x++) {
    const sample = Math.min(previewWidth - 1, Math.max(0, (x + 0.5) * previewWidth / width - 0.5));
    x0[x] = Math.floor(sample);
    x1[x] = Math.min(previewWidth - 1, x0[x] + 1);
    xf[x] = sample - x0[x];
  }
  const repairIndices = clean ? new Uint32Array(nativePatch) : null;
  const repairValues = clean ? new Float32Array(nativePatch) : null;
  return (row, rows) => {
    let repair = repairIndices ? firstIndexAtOrAfter(repairIndices, row * width, 2) : 0;
    const count = Math.min(rows, height - row);
    const out = new Uint8ClampedArray(width * count * 4);
    for (let y = row; y < row + count; y++) {
      const sample = Math.min(previewHeight - 1, Math.max(0, (y + 0.5) * previewHeight / height - 0.5));
      const y0 = Math.floor(sample);
      const y1 = Math.min(previewHeight - 1, y0 + 1);
      const fy = sample - y0;
      for (let x = 0; x < width; x++) {
        const pixel = y * width + x;
        const light = repairIndices?.[repair] === pixel ? repairValues[(repair += 2) - 1] : vis[pixel];
        const index = ((y - row) * width + x) * 4;
        if (mono || !Number.isFinite(light)) {
          paintPixel(out, index, grade, 0, 0, 0, light, 0.022, 0);
          continue;
        }

        const a = y0 * previewWidth + x0[x];
        const b = y0 * previewWidth + x1[x];
        const c = y1 * previewWidth + x0[x];
        const d = y1 * previewWidth + x1[x];
        const f = xf[x];
        const wa = Number.isFinite(color[a * channels]) ? (1 - f) * (1 - fy) : 0;
        const wb = Number.isFinite(color[b * channels]) ? f * (1 - fy) : 0;
        const wc = Number.isFinite(color[c * channels]) ? (1 - f) * fy : 0;
        const wd = Number.isFinite(color[d * channels]) ? f * fy : 0;
        const weight = wa + wb + wc + wd;
        const offsetA = a * channels, offsetB = b * channels;
        const offsetC = c * channels, offsetD = d * channels;
        const r = wa * (color[offsetA] || 0) + wb * (color[offsetB] || 0)
          + wc * (color[offsetC] || 0) + wd * (color[offsetD] || 0);
        const g = wa * (color[offsetA + 1] || 0) + wb * (color[offsetB + 1] || 0)
          + wc * (color[offsetC + 1] || 0) + wd * (color[offsetD + 1] || 0);
        const blue = wa * (color[offsetA + 2] || 0) + wb * (color[offsetB + 2] || 0)
          + wc * (color[offsetC + 2] || 0) + wd * (color[offsetD + 2] || 0);
        const sum = weight || 1;
        const fade = neutral ? (wa * neutral[a] + wb * neutral[b] + wc * neutral[c] + wd * neutral[d]) / sum : 0;
        paintPixel(out, index, grade, r / sum, g / sum, blue / sum, light, 0.022, 1 - fade);
      }
    }
    return out;
  };
}
