#!/usr/bin/env node
/**
 * Lightfield Agent Grading CLI — runs Lightfield's exact browser JS pixel engine
 * (hybrid.js / render.js / fits.js) headlessly on any local Lightfield project bundle
 * + .grade.json, and emits a compact 4-part Visual Diagnostic Pack:
 *   1. preview.jpg           (1:1 match to the Lightfield browser canvas)
 *   2. qc_crops_100pct.jpg   (3 native-res 1:1 crops: Brightest Core, Darkest Shadow, Sharpest Edge)
 *   3. palette_16.png        (16-color sorted swatch strip, stacked with optional --ref)
 *   4. color_regions_map.png (Spatial Color-Region Poster + Chroma-Gradient Edge Map)
 *   5. diagnostics.json      (clipping, luma quantiles, warm/cool shares, region cohesion & edge metrics)
 */
import fs from "node:fs";
import path from "node:path";
import { spawnSync } from "node:child_process";
import { fileURLToPath } from "node:url";

import { parseFitsPrimary } from "../sidequest/studio/fits.js";
import {
  defaultLayers,
  makeWavelengthGrade,
  paintWavelength,
  wavelengthDefaults,
} from "../sidequest/studio/hybrid.js";

const __dirname = path.dirname(fileURLToPath(import.meta.url));

function parseArgs(argv) {
  const out = { width: 1200, cropSize: 320 };
  for (let i = 2; i < argv.length; i++) {
    const k = argv[i];
    if (k === "--bundle") out.bundle = argv[++i];
    else if (k === "--grade") out.grade = argv[++i];
    else if (k === "--ref") out.ref = argv[++i];
    else if (k === "--out") out.out = argv[++i];
    else if (k === "--width") out.width = Number(argv[++i]);
    else if (k === "--crop-size") out.cropSize = Number(argv[++i]);
  }
  if (!out.bundle || !out.out) {
    console.error("Usage: node scripts/lightfield_grade_cli.mjs --bundle <dir> --out <dir> [--grade <file.grade.json>] [--ref <ref.jpg>]");
    process.exit(1);
  }
  return out;
}

// Exact tone helpers matching sidequest/studio/folder-import.js
function toLuminanceTone(light) {
  const k = Math.asinh(4.1 / 0.105);
  return 0.105 * Math.sinh(Math.max(0, (light - 0.008) / 0.985) * k);
}
function toRadioMicroJy(v) {
  return v > 0 ? 35 + 105 * Math.sinh(v * Math.asinh((26000 - 35) / 105)) : 0;
}
function toXrayFlux(v) {
  return v > 0 ? Math.min(1, v) : 0;
}

function readFitsFile(filePath) {
  const buf = fs.readFileSync(filePath);
  const ab = buf.buffer.slice(buf.byteOffset, buf.byteOffset + buf.byteLength);
  return parseFitsPrimary(ab);
}

function boxDownsampleFits(parsed, outW, outH) {
  const { image, sampleAt } = parsed;
  const inW = image.width, inH = image.height;
  const out = new Float32Array(outW * outH);
  const sx = inW / outW, sy = inH / outH;
  for (let y = 0; y < outH; y++) {
    const y0 = Math.floor(y * sy);
    const y1 = Math.max(y0 + 1, Math.min(inH, Math.ceil((y + 1) * sy)));
    for (let x = 0; x < outW; x++) {
      const x0 = Math.floor(x * sx);
      const x1 = Math.max(x0 + 1, Math.min(inW, Math.ceil((x + 1) * sx)));
      let sum = 0, count = 0;
      for (let iy = y0; iy < y1; iy++) {
        const rowOff = (inH - 1 - iy) * inW;
        for (let ix = x0; ix < x1; ix++) {
          const v = sampleAt(rowOff + ix);
          if (Number.isFinite(v)) { sum += v; count++; }
        }
      }
      out[y * outW + x] = count ? sum / count : 0;
    }
  }
  return out;
}

function fastUnsharp(plane, w, h) {
  const out = new Float32Array(w * h);
  for (let y = 0; y < h; y++) {
    const ym = Math.max(0, y - 1) * w, y0 = y * w, yp = Math.min(h - 1, y + 1) * w;
    for (let x = 0; x < w; x++) {
      const xm = Math.max(0, x - 1), xp = Math.min(w - 1, x + 1);
      const blur = (
        plane[ym + xm] + 2 * plane[ym + x] + plane[ym + xp] +
        2 * plane[y0 + xm] + 4 * plane[y0 + x] + 2 * plane[y0 + xp] +
        plane[yp + xm] + 2 * plane[yp + x] + plane[yp + xp]
      ) / 16;
      out[y0 + x] = plane[y0 + x] - blur;
    }
  }
  return out;
}

function defaultSettings(manifest) {
  return {
    exposure: 0, sky: 0, detail: 68, midtones: 0, contrast: 0, highlights: 58,
    starCrispness: 50, opticalHighlightStrength: 0, opticalHighlightThreshold: 70,
    color: 105, warmth: 0, tint: 0, red: 0, green: 0, blue: 0,
    radioGlow: 48, radioFloor: 36, relicBoost: 50, jetCompression: 50,
    plasmaHue: 193, radioSaturation: 100,
    xrayRolloff: 73, xraySaturation: 100, xrayCutoff: 0, xrayContrast: 0,
    ...wavelengthDefaults,
    ...(manifest.defaultGrade ?? {}),
  };
}

function buildLayersFromManifest(manifest) {
  const radio = (manifest.overlays ?? []).find((o) => o.kind === "radio");
  const xray = (manifest.overlays ?? []).find((o) => o.kind === "xray");
  const base = defaultLayers();
  const normalCh = () => ({ opacity: 100, mode: "normal", inverted: false, maskOpacity: 100, pixels: null, visible: true });
  return [
    { ...base[0], visible: true },
    { ...base[1], opacity: 0, visible: false },
    { ...base[2], opacity: radio ? Math.round((radio.opacity ?? 0.85) * 100) : 0, mode: radio?.blend ?? "screen", visible: Boolean(radio && radio.enabled !== false) },
    { opacity: xray ? Math.round((xray.opacity ?? 0.6) * 100) : 0, mode: xray?.blend ?? "screen", inverted: false, maskOpacity: 100, pixels: null, visible: Boolean(xray && xray.enabled !== false) },
    normalCh(), normalCh(), normalCh(), normalCh(),
  ];
}

function renderNativeCrop(cx, cy, cropSize, nativeW, nativeH, rParsed, gParsed, bParsed, radioParsed, xrayParsed, grade) {
  const half = Math.floor(cropSize / 2);
  const x0 = Math.max(0, Math.min(nativeW - cropSize, cx - half));
  const y0 = Math.max(0, Math.min(nativeH - cropSize, cy - half));
  const planes = new Float32Array(cropSize * cropSize * 9);
  const rgba = new Uint8ClampedArray(cropSize * cropSize * 4);
  for (let dy = 0; dy < cropSize; dy++) {
    const fy = nativeH - 1 - (y0 + dy);
    const srcRow = fy * nativeW;
    const dstRow = dy * cropSize;
    for (let dx = 0; dx < cropSize; dx++) {
      const si = srcRow + (x0 + dx);
      const o = (dstRow + dx) * 9;
      const r = Math.max(0, rParsed.sampleAt(si) || 0);
      const g = Math.max(0, gParsed.sampleAt(si) || 0);
      const b = Math.max(0, bParsed.sampleAt(si) || 0);
      const lum = toLuminanceTone(0.2126 * r + 0.7152 * g + 0.0722 * b);
      planes[o] = r; planes[o + 1] = g; planes[o + 2] = b; planes[o + 3] = lum;
      if (radioParsed) planes[o + 5] = toRadioMicroJy(Math.max(0, radioParsed.sampleAt(si) || 0));
      if (xrayParsed) {
        const xv = Math.max(0, xrayParsed.sampleAt(si) || 0);
        planes[o + 7] = toXrayFlux(xv);
        planes[o + 8] = xv > 0 ? 1 : 0;
      }
    }
  }
  for (let p = 0; p < cropSize * cropSize; p++) {
    paintWavelength(rgba, p * 4, planes, p * 9, grade, -1);
  }
  return { x0, y0, rgba };
}

function main() {
  const args = parseArgs(process.argv);
  fs.mkdirSync(args.out, { recursive: true });
  const manifest = JSON.parse(fs.readFileSync(path.join(args.bundle, "lightfield-project.json"), "utf8"));

  console.log(`Loading Lightfield bundle: ${manifest.name} (${args.bundle})...`);
  const rParsed = readFitsFile(path.join(args.bundle, manifest.base.r));
  const gParsed = readFitsFile(path.join(args.bundle, manifest.base.g));
  const bParsed = readFitsFile(path.join(args.bundle, manifest.base.b));
  const radioEntry = (manifest.overlays ?? []).find((o) => o.kind === "radio");
  const xrayEntry = (manifest.overlays ?? []).find((o) => o.kind === "xray");
  const radioParsed = radioEntry ? readFitsFile(path.join(args.bundle, radioEntry.file)) : null;
  const xrayParsed = xrayEntry ? readFitsFile(path.join(args.bundle, xrayEntry.file)) : null;

  const nativeW = rParsed.image.width;
  const nativeH = rParsed.image.height;
  const prevW = Math.min(args.width, nativeW);
  const prevH = Math.max(1, Math.round(prevW * nativeH / nativeW));

  let settings = defaultSettings(manifest);
  let layers = buildLayersFromManifest(manifest);
  let layerOrder = [0, 3, 2];

  if (args.grade) {
    const doc = JSON.parse(fs.readFileSync(args.grade, "utf8"));
    if (doc.state?.settings) settings = { ...settings, ...doc.state.settings };
    if (Array.isArray(doc.state?.layers)) {
      layers = layers.map((baseL, i) => ({ ...baseL, ...(doc.state.layers[i] ?? {}), pixels: null }));
    }
    if (Array.isArray(doc.state?.layerOrder)) layerOrder = doc.state.layerOrder;
    console.log(`Loaded grade: ${args.grade}`);
  }

  console.log(`Rendering ${prevW}x${prevH} preview via Lightfield hybrid.js (native ${nativeW}x${nativeH})...`);
  const rPrev = boxDownsampleFits(rParsed, prevW, prevH);
  const gPrev = boxDownsampleFits(gParsed, prevW, prevH);
  const bPrev = boxDownsampleFits(bParsed, prevW, prevH);
  const radioPrev = radioParsed ? boxDownsampleFits(radioParsed, prevW, prevH) : null;
  const xrayPrev = xrayParsed ? boxDownsampleFits(xrayParsed, prevW, prevH) : null;

  const lumPrev = new Float32Array(prevW * prevH);
  for (let i = 0; i < prevW * prevH; i++) {
    lumPrev[i] = toLuminanceTone(0.2126 * rPrev[i] + 0.7152 * gPrev[i] + 0.0722 * bPrev[i]);
  }
  const detailPrev = fastUnsharp(lumPrev, prevW, prevH);
  const pixels = new Float32Array(prevW * prevH * 9);
  for (let i = 0; i < prevW * prevH; i++) {
    const o = i * 9;
    pixels[o] = rPrev[i]; pixels[o + 1] = gPrev[i]; pixels[o + 2] = bPrev[i];
    pixels[o + 3] = lumPrev[i];
    pixels[o + 5] = radioPrev ? toRadioMicroJy(radioPrev[i]) : 0;
    pixels[o + 6] = detailPrev[i];
    pixels[o + 7] = xrayPrev ? toXrayFlux(xrayPrev[i]) : 0;
    pixels[o + 8] = xrayPrev && xrayPrev[i] > 0 ? 1 : 0;
  }

  const grade = makeWavelengthGrade(settings, layers, 2, layerOrder);
  const previewRgba = new Uint8ClampedArray(prevW * prevH * 4);
  for (let p = 0; p < prevW * prevH; p++) {
    paintWavelength(previewRgba, p * 4, pixels, p * 9, grade, -1);
  }

  // Pick 3 automatic 1:1 100% QC crop centers (Brightest Core, Darkest Shadow, Highest-Gradient Edge)
  let bestBright = -1, bx = Math.floor(prevW / 2), by = Math.floor(prevH / 2);
  let bestDark = 1e9, dx = Math.floor(prevW / 4), dy = Math.floor(prevH / 4);
  let bestGrad = -1, gx = Math.floor(prevW * 0.6), gy = Math.floor(prevH * 0.6);
  const margin = Math.max(20, Math.floor(prevW * 0.06));
  for (let y = margin; y < prevH - margin; y += 4) {
    for (let x = margin; x < prevW - margin; x += 4) {
      const o = (y * prevW + x) * 4;
      const yL = 0.2126 * previewRgba[o] + 0.7152 * previewRgba[o + 1] + 0.0722 * previewRgba[o + 2];
      if (yL > bestBright) { bestBright = yL; bx = x; by = y; }
      if (yL > 2 && yL < bestDark) { bestDark = yL; dx = x; dy = y; }
      const oR = (y * prevW + x + 3) * 4;
      const oD = ((y + 3) * prevW + x) * 4;
      const yR = 0.2126 * previewRgba[oR] + 0.7152 * previewRgba[oR + 1] + 0.0722 * previewRgba[oR + 2];
      const yD = 0.2126 * previewRgba[oD] + 0.7152 * previewRgba[oD + 1] + 0.0722 * previewRgba[oD + 2];
      const gr = Math.hypot(yR - yL, yD - yL);
      if (gr > bestGrad && yL < 220) { bestGrad = gr; gx = x; gy = y; }
    }
  }

  const cropSize = args.cropSize;
  const scaleX = nativeW / prevW, scaleY = nativeH / prevH;
  const crops = [
    { label: "1:1 Brightest Core", ...renderNativeCrop(Math.round(bx * scaleX), Math.round(by * scaleY), cropSize, nativeW, nativeH, rParsed, gParsed, bParsed, radioParsed, xrayParsed, grade) },
    { label: "1:1 Darkest Dust Lane", ...renderNativeCrop(Math.round(dx * scaleX), Math.round(dy * scaleY), cropSize, nativeW, nativeH, rParsed, gParsed, bParsed, radioParsed, xrayParsed, grade) },
    { label: "1:1 Sharpest Filament", ...renderNativeCrop(Math.round(gx * scaleX), Math.round(gy * scaleY), cropSize, nativeW, nativeH, rParsed, gParsed, bParsed, radioParsed, xrayParsed, grade) },
  ];

  // Write raw buffers and invoke Python visual diagnostic pack builder
  const prevRaw = path.join(args.out, "_preview.rgba");
  fs.writeFileSync(prevRaw, Buffer.from(previewRgba.buffer));
  const cropMeta = crops.map((c, idx) => {
    const p = path.join(args.out, `_crop_${idx}.rgba`);
    fs.writeFileSync(p, Buffer.from(c.rgba.buffer));
    return { label: c.label, x0: c.x0, y0: c.y0, size: cropSize, path: p };
  });
  const metaPath = path.join(args.out, "_diag_input.json");
  fs.writeFileSync(metaPath, JSON.stringify({
    name: manifest.name,
    prevW, prevH, nativeW, nativeH,
    previewRaw: prevRaw,
    crops: cropMeta,
    ref: args.ref || null,
    outDir: args.out,
  }, null, 2));

  const pyScript = path.join(__dirname, "lightfield_diagnostics.py");
  const py = spawnSync("python", [pyScript, metaPath], { stdio: "inherit" });
  // Clean raw temp buffers
  try { fs.unlinkSync(prevRaw); } catch {}
  try { fs.unlinkSync(metaPath); } catch {}
  for (const c of cropMeta) { try { fs.unlinkSync(c.path); } catch {} }

  if (py.status !== 0) process.exit(py.status ?? 1);
}

main();
