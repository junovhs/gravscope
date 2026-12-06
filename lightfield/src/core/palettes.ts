import type { BandRole, BlendMode, GradeParams, LayerState, PaletteId } from "./types";
import { stretchPixel } from "./stretch";

export interface PaletteMeta {
  id: PaletteId;
  name: string;
  description: string;
}

export const PALETTES: PaletteMeta[] = [
  { id: "natural", name: "Natural RGB", description: "True-order broadband & balanced multi-band color" },
  { id: "sho", name: "SHO (Hubble)", description: "SII → Red, Hα → Green, OIII → Blue" },
  { id: "hoo", name: "HOO (Bicolor)", description: "Hα → Red, OIII → Teal/Blue" },
  { id: "foraxx", name: "Foraxx Dynamic", description: "Non-linear dynamic Hα/OIII/SII palette" },
  { id: "observatory", name: "Observatory Multi-λ", description: "Warm optical base + cyan radio + crimson X-ray" },
];

const ROLE_DEFAULT_COLORS: Record<BandRole, [number, number, number]> = {
  red: [1.0, 0.28, 0.22],
  ir: [1.0, 0.48, 0.22],
  ha: [1.0, 0.26, 0.24],
  sii: [1.0, 0.42, 0.16],
  green: [0.28, 1.0, 0.36],
  oiii: [0.16, 0.78, 1.0],
  blue: [0.24, 0.56, 1.0],
  luminance: [0.96, 0.95, 0.92],
  radio: [0.22, 0.72, 1.0],
  xray: [0.92, 0.18, 0.28],
  unknown: [0.92, 0.94, 0.98],
};

const FALLBACK_CYCLE: Array<[number, number, number]> = [
  [1.0, 0.32, 0.26],
  [0.32, 1.0, 0.44],
  [0.26, 0.62, 1.0],
  [0.95, 0.72, 0.26],
  [0.74, 0.38, 1.0],
];

/**
 * Apply a named scientific or narrowband palette to the current layer stack.
 */
export function applyPaletteToLayers(layers: LayerState[], palette: PaletteId): void {
  const hasNarrowband = layers.some((l) => l.role === "ha" || l.role === "oiii" || l.role === "sii");

  layers.forEach((layer, idx) => {
    layer.blendMode = "screen";
    layer.opacity = 1;

    if (palette === "sho") {
      if (layer.role === "sii" || (!hasNarrowband && idx === 0)) {
        layer.color = [1.0, 0.28, 0.14];
      } else if (layer.role === "ha" || (!hasNarrowband && idx === 1)) {
        layer.color = [0.35, 0.96, 0.32];
      } else if (layer.role === "oiii" || (!hasNarrowband && idx === 2)) {
        layer.color = [0.16, 0.58, 1.0];
      } else {
        layer.color = ROLE_DEFAULT_COLORS[layer.role] ?? FALLBACK_CYCLE[idx % FALLBACK_CYCLE.length];
      }
      return;
    }

    if (palette === "hoo") {
      if (layer.role === "ha" || layer.role === "sii" || (!hasNarrowband && idx === 0)) {
        layer.color = [1.0, 0.22, 0.18];
      } else if (layer.role === "oiii" || (!hasNarrowband && idx >= 1)) {
        layer.color = [0.14, 0.86, 0.98];
      } else {
        layer.color = ROLE_DEFAULT_COLORS[layer.role];
      }
      return;
    }

    if (palette === "foraxx") {
      if (layer.role === "ha" || (!hasNarrowband && idx === 0)) {
        layer.color = [1.0, 0.52, 0.16];
      } else if (layer.role === "oiii" || (!hasNarrowband && idx === 1)) {
        layer.color = [0.14, 0.72, 1.0];
      } else if (layer.role === "sii" || (!hasNarrowband && idx === 2)) {
        layer.color = [0.95, 0.26, 0.18];
      } else {
        layer.color = ROLE_DEFAULT_COLORS[layer.role];
      }
      return;
    }

    if (palette === "observatory") {
      if (layer.role === "radio") {
        layer.color = [0.22, 0.76, 1.0];
        layer.blendMode = "screen";
        layer.opacity = 0.9;
      } else if (layer.role === "xray") {
        layer.color = [0.92, 0.14, 0.24];
        layer.blendMode = "screen";
        layer.opacity = 0.75;
      } else if (layer.role === "luminance" || layer.role === "unknown") {
        layer.color = [0.98, 0.93, 0.84];
      } else {
        layer.color = ROLE_DEFAULT_COLORS[layer.role] ?? FALLBACK_CYCLE[idx % FALLBACK_CYCLE.length];
      }
      return;
    }

    // Natural RGB
    if (layer.role !== "unknown") {
      layer.color = ROLE_DEFAULT_COLORS[layer.role];
    } else if (layers.length === 1) {
      layer.color = [0.96, 0.96, 0.98];
    } else {
      layer.color = FALLBACK_CYCLE[idx % FALLBACK_CYCLE.length];
    }
  });
}

export const BLEND_MODE_CHOICES: Array<{ id: BlendMode; label: string }> = [
  { id: "screen", label: "Screen" },
  { id: "add", label: "Add" },
  { id: "lighten", label: "Lighten" },
  { id: "normal-key", label: "Normal (key black)" },
  { id: "color", label: "Color (tint)" },
  { id: "overlay", label: "Overlay (key black)" },
  { id: "normal", label: "Normal (opaque)" },
];

function blendChannel(base: number, src: number, mode: BlendMode, alpha: number): number {
  let blended: number;
  switch (mode) {
    case "add":
      blended = Math.min(1, base + src);
      break;
    case "lighten":
      blended = Math.max(base, src);
      break;
    case "overlay":
      blended = base < 0.5 ? 2 * base * src : 1 - 2 * (1 - base) * (1 - src);
      break;
    case "normal":
    case "normal-key":
      blended = src;
      break;
    case "screen":
    default:
      blended = 1 - (1 - base) * (1 - src);
      break;
  }
  return base * (1 - alpha) + blended * alpha;
}

function blendRgb(
  r: number,
  g: number,
  b: number,
  lr: number,
  lg: number,
  lb: number,
  signal: number,
  mode: BlendMode,
  opacity: number
): [number, number, number] {
  if (mode === "normal-key") {
    // Key out black smoothly using signal intensity so dark background is 100% transparent
    // while bright lava/emission paints cleanly over sunlit terrain.
    const keyAlpha = opacity * Math.min(1, Math.pow(Math.max(0, signal), 0.75));
    return [
      r * (1 - keyAlpha) + lr * keyAlpha,
      g * (1 - keyAlpha) + lg * keyAlpha,
      b * (1 - keyAlpha) + lb * keyAlpha,
    ];
  }

  if (mode === "color") {
    // Luminance-preserving tint keyed by overlay signal: keeps crisp underlying surface detail
    // while shifting its color toward the overlay's hue/saturation.
    const keyAlpha = opacity * Math.min(1, signal);
    const baseLuma = 0.2126 * r + 0.7152 * g + 0.0722 * b;
    const srcLuma = Math.max(0.001, 0.2126 * lr + 0.7152 * lg + 0.0722 * lb);
    // Keep underlying texture while gently lifting very dark pits so lava remains visible
    const targetLuma = Math.max(baseLuma, signal * 0.45);
    const scale = targetLuma / srcLuma;
    const cr = Math.min(1, lr * scale);
    const cg = Math.min(1, lg * scale);
    const cb = Math.min(1, lb * scale);
    return [
      r * (1 - keyAlpha) + cr * keyAlpha,
      g * (1 - keyAlpha) + cg * keyAlpha,
      b * (1 - keyAlpha) + cb * keyAlpha,
    ];
  }

  if (mode === "overlay") {
    const keyAlpha = opacity * Math.min(1, signal);
    return [
      blendChannel(r, lr, "overlay", keyAlpha),
      blendChannel(g, lg, "overlay", keyAlpha),
      blendChannel(b, lb, "overlay", keyAlpha),
    ];
  }

  return [
    blendChannel(r, lr, mode, opacity),
    blendChannel(g, lg, mode, opacity),
    blendChannel(b, lb, mode, opacity),
  ];
}

function applySat(r: number, g: number, b: number, satPct: number): [number, number, number] {
  if (satPct === 100) return [r, g, b];
  const m = satPct / 100;
  const luma = 0.2126 * r + 0.7152 * g + 0.0722 * b;
  return [
    Math.max(0, Math.min(1, luma + (r - luma) * m)),
    Math.max(0, Math.min(1, luma + (g - luma) * m)),
    Math.max(0, Math.min(1, luma + (b - luma) * m)),
  ];
}

function sampleMask(layer: LayerState, x: number, fy: number, w: number, h: number): number {
  if (!layer.mask) return 1;
  const mx = w === layer.previewWidth ? x : Math.min(layer.previewWidth - 1, Math.floor((x / w) * layer.previewWidth));
  const my = h === layer.previewHeight ? fy : Math.min(layer.previewHeight - 1, Math.floor((fy / h) * layer.previewHeight));
  const v = layer.mask[my * layer.previewWidth + mx];
  return layer.maskInverted ? 1 - v : v;
}

/**
 * Composite all active layers into a top-down RGBA canvas buffer and 256-bin luma histogram.
 * Index 0 in `layers` is the TOP layer (composited LAST over everything below it).
 * When `usePreview` is true, renders from the fast working-resolution preview buffers.
 */
export function renderComposite(
  layers: LayerState[],
  width: number,
  height: number,
  grade: GradeParams,
  compareLinear = false,
  usePreview = false
): { rgba: Uint8ClampedArray; histogram: Uint32Array } {
  const rgba = new Uint8ClampedArray(width * height * 4);
  const histogram = new Uint32Array(256);

  const hasSolo = layers.some((l) => l.solo);
  const active = layers.filter((l) => (hasSolo ? l.solo : l.visible));

  // Check if we can run the true non-linear Foraxx dynamic blend
  const haLayer = active.find((l) => l.role === "ha");
  const oiiiLayer = active.find((l) => l.role === "oiii");
  const siiLayer = active.find((l) => l.role === "sii");
  const useForaxxMath = grade.palette === "foraxx" && !compareLinear && Boolean(haLayer && oiiiLayer);

  const satMul = grade.saturation / 100;
  const warmthShift = grade.warmth / 220;
  const tintShift = grade.tint / 220;
  const scnr = grade.scnrGreen / 100;

  for (let cy = 0; cy < height; cy++) {
    // Flip Y so FITS row 0 (bottom) renders at the bottom of the canvas
    const fy = height - 1 - cy;
    const fitsRow = fy * width;
    const canvasRow = cy * width * 4;

    for (let x = 0; x < width; x++) {
      const idx = fitsRow + x;
      let r = 0;
      let g = 0;
      let b = 0;

      if (useForaxxMath && haLayer && oiiiLayer) {
        const haBuf = usePreview ? haLayer.previewValues : haLayer.alignedValues;
        const o3Buf = usePreview ? oiiiLayer.previewValues : oiiiLayer.alignedValues;
        const s2Buf = siiLayer ? (usePreview ? siiLayer.previewValues : siiLayer.alignedValues) : null;
        const ha = stretchPixel(haBuf[idx], haLayer.stats, haLayer.blackOffset, haLayer.gain, grade, false) * haLayer.opacity;
        const o3 = stretchPixel(o3Buf[idx], oiiiLayer.stats, oiiiLayer.blackOffset, oiiiLayer.gain, grade, false) * oiiiLayer.opacity;
        const s2 = siiLayer && s2Buf
          ? stretchPixel(s2Buf[idx], siiLayer.stats, siiLayer.blackOffset, siiLayer.gain, grade, false) * siiLayer.opacity
          : ha * 0.65;
        const t = Math.pow(Math.max(0, Math.min(1, o3)), 1 - Math.max(0, Math.min(1, o3)));
        r = Math.min(1, t * s2 + (1 - t) * ha);
        g = Math.min(1, (ha * o3) ** 0.5 * 0.85 + o3 * 0.35);
        b = Math.min(1, o3 * 1.05);
      } else {
        // Composite BOTTOM-TO-TOP so index 0 in the layer list is the TOP layer!
        for (let li = active.length - 1; li >= 0; li--) {
          const layer = active[li];
          const buf = usePreview ? layer.previewValues : layer.alignedValues;
          const rawVal = buf[idx];

          const isThermal = layer.overlayKind === "thermal" || layer.colormap === "thermal-fire";
          const isRadio = layer.overlayKind === "radio" || layer.role === "radio";
          const isXray = layer.overlayKind === "xray" || layer.role === "xray";

          let extraFloor = 0;
          if (isThermal) extraFloor = grade.thermalFloor;
          else if (isRadio) extraFloor = grade.radioFloor;
          else if (isXray) extraFloor = grade.xrayFloor;

          let s = stretchPixel(
            rawVal,
            layer.stats,
            layer.blackOffset + extraFloor,
            layer.gain,
            grade,
            compareLinear
          );
          if (s <= 0) continue;

          // Apply dedicated per-kind gamma/contrast independently of base Tone controls
          if (!compareLinear) {
            if (isThermal && grade.thermalGamma !== 100) {
              s = Math.pow(s, 100 / grade.thermalGamma);
            } else if (isRadio && grade.radioGamma !== 100) {
              s = Math.pow(s, 100 / grade.radioGamma);
            } else if (isXray) {
              if (grade.xrayGamma !== 100) s = Math.pow(s, 100 / grade.xrayGamma);
              if (grade.xrayContrast !== 0) {
                s = Math.max(0, Math.min(1, 0.5 + (s - 0.5) * (1 + grade.xrayContrast / 70)));
              }
            }
          }

          let lr = s * layer.color[0];
          let lg = s * layer.color[1];
          let lb = s * layer.color[2];

          // Dedicated multi-wavelength ramps (Thermal blackbody lava, Radio plasma spine, X-ray hot gas)
          if (!compareLinear) {
            if (isThermal) {
              const coreBoost = grade.thermalCore / 100;
              const s2 = s * s;
              const s3 = s2 * s;
              lr = Math.min(1, s * 1.15 + s2 * 0.25);
              lg = Math.min(1, s2 * (0.45 + 0.55 * coreBoost) + s3 * 0.25);
              lb = Math.min(1, s3 * (0.25 + 0.65 * coreBoost));
              [lr, lg, lb] = applySat(lr, lg, lb, grade.thermalSaturation);
            } else if (isRadio && (grade.palette === "observatory" || layer.colormap === "cyan-ice")) {
              const spine = Math.max(0, (grade.radioSpine + 45) / 115);
              const core = s * s * spine;
              lr = Math.min(1, s * 0.16 + core * 0.84);
              lg = Math.min(1, s * 0.68 + core * 0.32);
              lb = Math.min(1, s * 1.0 + core * 0.1);
              [lr, lg, lb] = applySat(lr, lg, lb, grade.radioSaturation);
            } else if (isXray && (grade.palette === "observatory" || layer.colormap === "crimson-xray")) {
              const core = s * s;
              lr = Math.min(1, s * 0.95 + core * 0.1);
              lg = Math.min(1, s * 0.12 + core * 0.52);
              lb = Math.min(1, s * 0.22 + core * 0.18);
              [lr, lg, lb] = applySat(lr, lg, lb, grade.xraySaturation);
            }
          }

          const maskMul = sampleMask(layer, x, fy, width, height);
          const effOpacity = layer.opacity * maskMul;
          if (effOpacity <= 0) continue;

          [r, g, b] = blendRgb(r, g, b, lr, lg, lb, s, layer.blendMode, effOpacity);
        }
      }

      if (!compareLinear) {
        if (scnr > 0) {
          const avgRB = 0.5 * (r + b);
          if (g > avgRB) {
            g = g * (1 - scnr) + avgRB * scnr;
          }
        }

        r = Math.max(0, Math.min(1, r * (1 + warmthShift) * (1 + tintShift * 0.35)));
        g = Math.max(0, Math.min(1, g * (1 - tintShift * 0.5)));
        b = Math.max(0, Math.min(1, b * (1 - warmthShift) * (1 + tintShift * 0.35)));

        if (satMul !== 1) {
          const luma = 0.2126 * r + 0.7152 * g + 0.0722 * b;
          r = Math.max(0, Math.min(1, luma + (r - luma) * satMul));
          g = Math.max(0, Math.min(1, luma + (g - luma) * satMul));
          b = Math.max(0, Math.min(1, luma + (b - luma) * satMul));
        }
      }

      const R = Math.round(Math.max(0, Math.min(1, r)) * 255);
      const G = Math.round(Math.max(0, Math.min(1, g)) * 255);
      const B = Math.round(Math.max(0, Math.min(1, b)) * 255);

      const outIdx = canvasRow + x * 4;
      rgba[outIdx] = R;
      rgba[outIdx + 1] = G;
      rgba[outIdx + 2] = B;
      rgba[outIdx + 3] = 255;

      const lumaBin = Math.min(255, Math.round(0.2126 * R + 0.7152 * G + 0.0722 * B));
      histogram[lumaBin]++;
    }
  }

  return { rgba, histogram };
}
