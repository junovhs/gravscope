import { editableStops, hsvToRgb } from "./gradient-editor.js";
import { mixEmission } from "./emission-color.js";

// A display transform for the registered Abell 3376 optical and radio planes.
export const hybridChannels = 7;
const clamp = (value, low, high) => Math.min(high, Math.max(low, value));
let cachedRadio;

function plasmaColor(hue) {
  const angle = ((hue % 360) + 360) % 360 / 60;
  const x = 1 - Math.abs(angle % 2 - 1);
  const colors = [[1, x, 0], [x, 1, 0], [0, 1, x], [0, x, 1], [x, 0, 1], [1, 0, x]];
  return colors[Math.floor(angle)].map((color) => 0.17 + 0.83 * color);
}

export function normalizeLayerOrder(order, hasXray) {
  const defaults = hasXray ? [0, 2, 3] : [0, 1, 2];
  const requested = Array.isArray(order) ? order.filter(index => defaults.includes(index)) : [];
  return [...new Set([...requested, ...defaults])];
}

const shadowScale = 131072;
const shadowLength = 4096;

export function makeHybridGrade(settings, layers = defaultLayers(), layerOrder, preciseShadows = false) {
  const exposure = 2 ** (settings.exposure / 10);
  const knee = 0.105 * Math.exp((68 - settings.detail) / 41);
  const shoulder = (settings.highlights - 58) / 100;
  const gamma = Math.exp(-settings.midtones / 110);
  const contrast = 1 + settings.contrast / 115;
  const gain = [
    2 ** (settings.warmth / 100 + settings.tint / 220 + settings.red / 75),
    2 ** (-settings.tint / 140 + settings.green / 75),
    2 ** (-settings.warmth / 100 + settings.tint / 220 + settings.blue / 75),
  ];
  const tone = new Float32Array(16385);
  const white = Math.asinh(4.1 / 0.105);
  const skyOffset = settings.sky * 0.0004;
  function opticalTone(light) {
    const signal = Math.max(0, light) * exposure;
    const raw = Math.asinh(signal / knee) / white;
    const rolled = raw / (1 + shoulder * Math.min(raw, 1.5));
    return clamp(0.008 + 0.985 * Math.max(0, rolled) ** (gamma * contrast), 0, 0.995);
  }
  for (let i = 0; i < tone.length; i++) tone[i] = opticalTone(i / 1024 + (preciseShadows ? 0 : skyOffset));
  // Keep the same grade while resolving the steep bottom of the VIS stretch.
  const shadowTone = preciseShadows ? new Float32Array(shadowLength + 1) : null;
  if (shadowTone) {
    for (let i = 0; i <= shadowLength; i++) shadowTone[i] = opticalTone(i / shadowScale);
  }
  const floor = settings.radioFloor;
  const diffuseKnee = 55 * 2 ** ((50 - settings.relicBoost) / 24);
  const coreShoulder = 520 * 2 ** ((50 - settings.jetCompression) / 45);
  const coreWidth = 440 * 2 ** ((settings.jetCompression - 50) / 27);
  function radioTone(value, cutoff) {
    const s = Math.max(value - cutoff, 0);
    const soft = s * s / (s + 12);
    const diffuse = clamp(Math.asinh(soft / diffuseKnee) / Math.asinh(coreShoulder / diffuseKnee), 0, 1);
    const jet = clamp(Math.log1p(Math.max(soft - coreShoulder, 0) / coreWidth) /
      Math.log1p(40000 / coreWidth), 0, 1);
    return 0.63 * diffuse + 0.37 * jet;
  }
  const radioKey = [floor, settings.relicBoost, settings.jetCompression].join(",");
  if (cachedRadio?.key !== radioKey) {
    const compact = new Float32Array(65537);
    const extended = new Float32Array(65537);
    for (let i = 0; i < compact.length; i++) {
      compact[i] = radioTone(i, floor);
      extended[i] = radioTone(i, floor * 0.65);
    }
    cachedRadio = { key: radioKey, compact, extended };
  }
  return {
    tone, shadowTone, skyOffset: preciseShadows ? skyOffset : 0,
    compactRadio: cachedRadio.compact, extendedRadio: cachedRadio.extended, gain, hue: plasmaColor(settings.plasmaHue),
    saturation: 0.75 * settings.color / 105,
    clarity: (settings.starCrispness - 50) / 115,
    glow: settings.radioGlow / 100,
    layers, layerOrder: normalizeLayerOrder(layerOrder, false),
  };
}

function compositeOptical(out, j, red, green, blue, alpha, over) {
  const under = over ? out[j + 3] / 255 * (1 - alpha) : 0;
  const combined = alpha + under;
  if (under > 0) {
    out[j] = (255 * alpha * red + under * out[j]) / combined;
    out[j + 1] = (255 * alpha * green + under * out[j + 1]) / combined;
    out[j + 2] = (255 * alpha * blue + under * out[j + 2]) / combined;
  } else {
    out[j] = 255 * red;
    out[j + 1] = 255 * green;
    out[j + 2] = 255 * blue;
  }
  out[j + 3] = 255 * combined;
}

function paintOptical(out, j, data, i, grade, selected, lum = data[i + 3], detail = data[i + 6], over = false) {
  let red = data[i];
  let green = data[i + 1];
  let blue = data[i + 2];
  if (selected >= 0) {
    lum = selected === 4 || selected === 5 ? data[i + selected] / 2600 : data[i + selected];
  }
  const pixel = j / 4;
  const channels = grade.layers;
  if (selected < 0 && channels[4]) {
    red *= visibility(channels[4], pixel);
    green *= visibility(channels[5], pixel);
    blue *= visibility(channels[6], pixel);
    const vis = visibility(channels[7], pixel);
    if (vis < 1) {
      const colorLight = .2126 * red + .7152 * green + .0722 * blue;
      if (Number.isFinite(colorLight)) lum = vis * (Number.isFinite(lum) ? lum : colorLight) + (1-vis) * colorLight;
      detail *= vis;
    }
  }
  const hasLight = Number.isFinite(lum);
  if (!hasLight && selected >= 0) {
    out[j + 3] = 0;
    return NaN;
  }
  if (selected < 0 && hasLight) {
    // Saturated cores can put orders of magnitude more flux in the detail plane than their wings.
    const limit = 0.16 * Math.max(0, lum) + 0.0005;
    lum += clamp(detail * grade.clarity, -limit, limit);
  }
  let level = 0;
  if (hasLight) {
    const sample = clamp((lum + grade.skyOffset) * 1024, 0, 16384);
    if (grade.shadowTone && (selected < 0 || selected === 3)) {
      const shadow = sample * (shadowScale / 1024);
      const table = shadow < shadowLength ? grade.shadowTone : grade.tone;
      const position = shadow < shadowLength ? shadow : sample;
      const lower = Math.floor(position);
      level = table[lower] + (position - lower) * (table[Math.min(lower + 1, table.length - 1)] - table[lower]);
    } else {
      level = grade.tone[Math.round(sample)];
    }
  }
  if (selected < 0 && Number.isFinite(red + green + blue)) {
    red = Math.max(0, red) * grade.gain[0];
    green = Math.max(0, green) * grade.gain[1];
    blue = Math.max(0, blue) * grade.gain[2];
    const mean = (red + green + blue) / 3;
    const sat = grade.saturation * (1 - 0.74 * level * level) / (mean + 0.019);
    red = level * (1 + clamp((red - mean) * sat, -0.9, 1.35));
    green = level * (1 + clamp((green - mean) * sat, -0.9, 1.35));
    blue = level * (1 + clamp((blue - mean) * sat, -0.9, 1.35));
    const white = Math.max(1, red, green, blue);
    red /= white;
    green /= white;
    blue /= white;
  } else {
    red = green = blue = level;
  }
  if (selected < 0 && channels[4]) {
    [red, green, blue] = applyChannelBlendModes(red, green, blue, level, channels, pixel);
  }
  const alpha = selected >= 0 ? 1 : (hasLight || grade.opaqueBackground) ? visibility(channels[0], pixel) : 0;
  const lift = grade.opticalHighlights;
  if (selected < 0 && lift) {
    // Capture the graded optical pixel before compositing it with any emission.
    const weight = alpha > 0 && level > lift.threshold
      ? alpha * lift.strength * ((level - lift.threshold) / (1 - lift.threshold)) ** 0.8
      : 0;
    lift.alpha = weight;
    if (weight > 0) {
      lift.red = red;
      lift.green = green;
      lift.blue = blue;
    }
  }
  compositeOptical(out, j, red, green, blue, alpha, over);
  return hasLight ? 255 * level : NaN;
}

export function paintHybrid(out, j, data, i, grade, selected, lum, detail) {
  if (selected >= 0) return paintOptical(out, j, data, i, grade, selected, lum, detail);
  return paintStack(out, j, data, i, grade, lum, detail);
}

export const blendModes = [
  ["screen", "Screen"], ["add", "Linear Dodge (Add)"], ["lighten", "Lighten"],
  ["normal", "Normal"], ["overlay", "Overlay"], ["soft-light", "Soft Light"],
  ["multiply", "Multiply"], ["difference", "Difference"],
];
export const pigmentMode = "pigment";

export function defaultLayers() {
  return [
    { opacity: 100, mode: "normal", inverted: false, maskOpacity: 100, pixels: null },
    { opacity: 100, mode: "screen", inverted: false, maskOpacity: 100, pixels: null },
    { opacity: 35, mode: "screen", inverted: false, maskOpacity: 100, pixels: null },
  ];
}

export function visibility(layer, pixel) {
  if (layer.visible === false) return 0;
  const covered = (layer.pixels?.[pixel] ?? 0) / 255;
  const mask = layer.inverted ? 1 - covered : covered;
  return layer.opacity / 100 * (1 - mask * layer.maskOpacity / 100);
}

export function blendChannel(base, source, mode) {
  switch (mode) {
    case pigmentMode:
    case "screen": return base + source * (1 - base);
    case "add": return Math.min(1, base + source);
    case "lighten": return Math.max(base, source);
    case "overlay": return base <= 0.5 ? 2 * base * source : 1 - 2 * (1 - base) * (1 - source);
    case "soft-light": {
      if (source <= 0.5) return base - (1 - 2 * source) * base * (1 - base);
      const curve = base <= 0.25 ? ((16 * base - 12) * base + 4) * base : Math.sqrt(base);
      return base + (2 * source - 1) * (curve - base);
    }
    case "multiply": return base * source;
    case "difference": return Math.abs(base - source);
    default: return source;
  }
}

export function applyChannelBlendModes(red, green, blue, level, channels, pixel) {
  let r = clamp(red, 0, 1);
  let g = clamp(green, 0, 1);
  let b = clamp(blue, 0, 1);
  const lum = clamp(level, 0, 1);
  const cR = channels[4];
  const cG = channels[5];
  const cB = channels[6];
  const cL = channels[7];
  if (cR && cR.mode && cR.mode !== "normal") {
    const a = visibility(cR, pixel);
    if (a > 0) r = clamp((1 - a) * r + a * blendChannel(lum, r, cR.mode), 0, 1);
  }
  if (cG && cG.mode && cG.mode !== "normal") {
    const a = visibility(cG, pixel);
    if (a > 0) g = clamp((1 - a) * g + a * blendChannel(lum, g, cG.mode), 0, 1);
  }
  if (cB && cB.mode && cB.mode !== "normal") {
    const a = visibility(cB, pixel);
    if (a > 0) b = clamp((1 - a) * b + a * blendChannel(lum, b, cB.mode), 0, 1);
  }
  if (cL && cL.mode && cL.mode !== "normal") {
    const a = visibility(cL, pixel);
    if (a > 0) {
      r = clamp((1 - a) * r + a * blendChannel(r, lum, cL.mode), 0, 1);
      g = clamp((1 - a) * g + a * blendChannel(g, lum, cL.mode), 0, 1);
      b = clamp((1 - a) * b + a * blendChannel(b, lum, cL.mode), 0, 1);
    }
  }
  return [r, g, b];
}

function addRadio(out, j, grade, layer, flux, table, pixel, radio) {
  if (!Number.isFinite(flux) || flux <= 0 || layer.opacity === 0) return;
  const measured = table[clamp(Math.round(flux), 0, 65536)];
  const index = Math.round(measured * 1024);
  const strength = grade.radioLevels?.[index] ?? measured;
  const alpha = strength * grade.glow * visibility(layer, pixel);
  if (alpha <= 0) return;
  const under = out[j + 3] / 255;
  const combined = alpha + under * (1 - alpha);
  const neutral = 0.38 * alpha * alpha;
  for (let c = 0; c < 3; c++) {
    const base = out[j + c] / 255;
    const source = grade.radioGradient?.[index * 3 + c] ?? (grade.hue[c] + neutral * (1 - grade.hue[c]));
    const blended = blendChannel(base, source, layer.mode);
    out[j + c] = 255 * (under * ((1 - alpha) * base + alpha * blended) +
      (1 - under) * alpha * source) / combined;
    if (radio) radio[c] += alpha * (blendChannel(radio[c], source, layer.mode) - radio[c]);
  }
  out[j + 3] = 255 * combined;
  return combined;
}

export const xrayHybridChannels = 9;
const copper = [1, .52, .24];
export const wavelengthDefaults = {
  wavelengthPalette: 1,
  radioGamma: 100,
  radioSpine: 12,
  xrayGamma: 100,
};

export const wavelengthPalettes = [
  {
    name: "Sapphire & Ember",
    radio: [[0,"17133b"],[.26,"263488"],[.53,"2661e6"],[.68,"3075ee"],[.81,"55b7ff"],[.91,"b5f2ff"],[1,"f5fdff"]],
    xray: [[0,"310717"],[.26,"751729"],[.52,"d34e21"],[.72,"ef8c32"],[.88,"ffc16f"],[1,"ffe2be"]],
  },
  {
    name: "Cobalt & Gold",
    radio: [[0,"0c183c"],[.28,"163b86"],[.55,"1d75e8"],[.74,"65cdff"],[1,"ecfdff"]],
    xray: [[0,"40150e"],[.29,"862710"],[.54,"c75d18"],[.77,"edaa3d"],[1,"fff1bf"]],
  },
  {
    name: "Indigo & Copper",
    radio: [[0,"1d1338"],[.28,"382e75"],[.53,"4b62cb"],[.75,"8ebeff"],[1,"e0f8ff"]],
    xray: [[0,"36091f"],[.28,"7e253f"],[.54,"bd5032"],[.77,"eb8959"],[1,"ffd7be"]],
  },
  {
    name: "Webb-inspired · Dust & Ice",
    radio: [[0,"14142d"],[.28,"23438a"],[.58,"3f8ad0"],[.8,"87d5ef"],[1,"eff7ff"]],
    xray: [[0,"300a20"],[.24,"72243a"],[.53,"ae4f35"],[.78,"e4a15e"],[1,"fce2bc"]],
  },
  {
    name: "Webb-inspired · Rose & Gold",
    radio: [[0,"221731"],[.27,"423477"],[.58,"686bcb"],[.81,"a3caff"],[1,"f1f0ff"]],
    xray: [[0,"380a21"],[.26,"812b43"],[.55,"cf6763"],[.8,"e9ab65"],[1,"ffecc8"]],
  },
];

function gradientLut(stops, hueShift = 0, saturation = 1, shape = (t) => t) {
  const ordered = editableStops(stops).sort((a,b)=>a[0]-b[0]);
  const colors = ordered.map(([, [h,s,v]]) => hsvToRgb([h+hueShift,clamp(s*saturation,0,100),v]));
  const lut = new Float32Array(1025 * 3);
  for (let i = 0; i <= 1024; i++) {
    const t = clamp(shape(i / 1024), ordered[0][0], ordered.at(-1)[0]);
    const found = ordered.findIndex(([position]) => position > t);
    const upper = found < 0 ? ordered.length-1 : Math.max(1,found);
    const start = ordered[upper-1][0];
    const span = ordered[upper][0]-start;
    const mix = span ? (t-start)/span : 1;
    for (let channel = 0; channel < 3; channel++) {
      lut[i * 3 + channel] = colors[upper - 1][channel] * (1 - mix) + colors[upper][channel] * mix;
    }
  }
  return lut;
}

export function makeWavelengthGrade(settings, layers = defaultLayers(), mode, order) {
  const grade = makeHybridGrade({ ...settings, radioGlow: mode === 0 ? 0 : settings.radioGlow }, layers, undefined, true);
  const layerOrder = normalizeLayerOrder(order, true);
  const optical = layerOrder.indexOf(0);
  const opticalHighlightStrength = clamp(settings.opticalHighlightStrength ?? 0, 0, 75) / 100;
  const knee = (1.1 + 4 * settings.xrayRolloff / 100) * 1e-6;
  const xrayOpacity = (settings.xrayOpacity ?? 100) / 100;
  const hue = settings.xrayHue ?? 0;
  const tint = hue === 0 ? copper : plasmaColor(hue + 60 * (.52 - .24) / (1 - .24))
    .map((channel) => .24 + .76 * (channel - .17) / .83);
  const saturation = (settings.xraySaturation ?? 100) / 100;
  const xrayColor = saturation === 1 ? tint : tint.map((channel) => clamp(1 - (1 - channel) * saturation, 0, 1));
  const palette = settings.paletteStops ?? wavelengthPalettes[settings.wavelengthPalette - 1];
  const radioLevels = palette && Float32Array.from({ length: 1025 },
    (_, i) => (i / 1024) ** (100 / (settings.radioGamma ?? 100)));
  const spine = 2 ** (-(settings.radioSpine ?? 0) / 45);
  const radioGradient = palette && gradientLut(palette.radio, 0, (settings.radioSaturation ?? 100) / 100, (t) => {
    const level = radioLevels[Math.round(t * 1024)];
    return level <= .52 ? level : .52 + .48 * ((level - .52) / .48) ** spine;
  });
  return { ...grade, xrayKnee: knee, xrayScale: xrayOpacity / Math.asinh(6e-6 / knee),
    xrayColor, xrayOpacity, xrayCutoff: 1.1e-6 * (1 + (settings.xrayCutoff ?? 0) / 100),
    xrayContrast: 2 ** ((settings.xrayContrast ?? 0) / 40) * (100 / (settings.xrayGamma ?? 100)),
    xrayGradient: palette && gradientLut(palette.xray, hue, saturation),
    radioGradient, radioLevels, opaqueBackground: true, mode, layerOrder,
    opticalHighlights: mode === 2 && opticalHighlightStrength > 0
      ? { strength: opticalHighlightStrength, threshold: clamp(settings.opticalHighlightThreshold ?? 70, 0, 95) / 100,
        alpha: 0, red: 0, green: 0, blue: 0 }
      : undefined,
    emission: mode === 2 && layers[3]?.mode === pigmentMode && optical !== 1
      ? { radio: new Float64Array(3), transmittance: new Float64Array(3), xray: new Float64Array(3),
        lab: new Float64Array(3), xrayLab: new Float64Array(3), first: optical === 0 ? 1 : 0 }
      : undefined };
}

function xrayLevel(data, i, grade) {
  const rate = data[i + 7];
  if (!Number.isFinite(rate) || grade.xrayOpacity === 0) return 0;
  const level = Math.min(
    grade.xrayScale * Math.asinh(Math.max(0, rate - grade.xrayCutoff) / grade.xrayKnee),
    grade.xrayOpacity,
  );
  const shaped = grade.xrayContrast === 1 ? level
    : grade.xrayOpacity * (level / grade.xrayOpacity) ** grade.xrayContrast;
  return shaped;
}

const defaultXrayLayer = { opacity: 100, maskOpacity: 100, mode: "screen" };

function paintXray(out, j, grade, level, alpha, mode, xray) {
  const index = Math.min(1024, Math.round(1024 * level / grade.xrayOpacity)) * 3;
  const under = out[j+3]/255;
  const combined = alpha + under * (1-alpha);
  for (let channel = 0; channel < 3; channel++) {
    const color = grade.xrayGradient?.[index + channel] ?? grade.xrayColor[channel];
    const base = out[j+channel]/255;
    const blended = blendChannel(base,color,mode);
    out[j+channel] = 255 * (under * ((1-alpha)*base + alpha*blended) + (1-under)*alpha*color)/combined;
    if (xray) xray[channel] = alpha * color;
  }
  out[j+3] = 255 * combined;
  return combined;
}

function paintStack(out, j, data, i, grade, lum, detail) {
  out[j + 3] = 0;
  let tone;
  let combined = 0;
  const pixel = j / 4;
  const layers = grade.layers;
  const xray = grade.mode === 2 ? layers[3] ?? defaultXrayLayer : null;
  const level = xray ? xrayLevel(data, i, grade) : 0;
  const xrayAlpha = level > 0 ? level * data[i + 8] * visibility(xray, pixel) : 0;
  const emission = xrayAlpha > 0 && grade.glow > 0 ? grade.emission : undefined;

  for (let position = 0; position < grade.layerOrder.length; position++) {
    const index = grade.layerOrder[position];
    if (index === 0) {
      tone = paintOptical(out, j, data, i, grade, -1, lum, detail, position > 0);
      continue;
    }
    if (emission && position === emission.first) {
      const opticalAlpha = out[j + 3] / 255;
      for (let c = 0; c < 3; c++) {
        emission.radio[c] = 0;
        emission.transmittance[c] = 1 - opticalAlpha * out[j + c] / 255;
      }
    }
    if (index === 3) {
      if (xrayAlpha > 0) combined = paintXray(out, j, grade, level, xrayAlpha, xray.mode, emission?.xray);
    } else if (grade.glow > 0) {
      // Wavelength observations expose both radio planes through the MeerKAT layer slot.
      if (index === 1 || grade.opaqueBackground) {
        combined = addRadio(out, j, grade, layers[1], data[i + 4], grade.extendedRadio, pixel, emission?.radio) ?? combined;
      }
      if (index === 2) {
        combined = addRadio(out, j, grade, layers[2], data[i + 5], grade.compactRadio, pixel, emission?.radio) ?? combined;
      }
    }
    if (emission && position === emission.first + 1) mixEmission(out, j, combined, emission);
  }
  const lift = grade.opticalHighlights;
  if (lift?.alpha > 0) compositeOptical(out, j, lift.red, lift.green, lift.blue, lift.alpha, true);
  return tone;
}

export function paintWavelength(out, j, data, i, grade, selected, lum, detail) {
  if (selected === 7) {
    const signal = 255 * xrayLevel(data, i, grade) * data[i + 8];
    out[j] = out[j + 1] = out[j + 2] = signal;
    out[j + 3] = 255;
    return signal;
  }
  return paintHybrid(out, j, data, i, grade, selected, lum, detail);
}

// Emit the additive light contribution on black for lossless screen compositing.
export function paintScreenOverlay(out, j, data, i, grade, layer) {
  if (layer === "xray") {
    const xray = grade.layers[3] ?? defaultXrayLayer;
    const level = xrayLevel(data, i, grade);
    const alpha = level * data[i + 8] * visibility(xray, j / 4);
    if (alpha > 0) {
      out[j] = out[j + 1] = out[j + 2] = 0;
      out[j + 3] = 255;
      paintXray(out, j, grade, level, alpha, xray.mode);
    }
  } else {
    out[j] = out[j + 1] = out[j + 2] = 0;
    out[j + 3] = 255;
    addRadio(out, j, grade, grade.layers[2], data[i + 5], grade.compactRadio, j / 4);
  }
  out[j + 3] = 255;
}
