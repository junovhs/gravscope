import { importFits, parseFitsPrimary, readFitsBytes } from "./fits.js";

const FITS_EXT = /\.(fits|fit|fts)(\.gz)?$/i;
const NATIVE_FITS_LIMIT = 260 * 1024 * 1024;

function readAllEntries(reader) {
  return new Promise((resolve, reject) => {
    const out = [];
    const step = () => reader.readEntries((batch) => {
      if (!batch.length) resolve(out);
      else { out.push(...batch); step(); }
    }, reject);
    step();
  });
}

function entryFile(entry) {
  return new Promise((resolve, reject) => entry.file(resolve, reject));
}

async function walkEntry(entry, prefix, files) {
  const rel = prefix ? prefix + "/" + entry.name : entry.name;
  if (entry.isFile) {
    files.set(rel, await entryFile(entry));
  } else if (entry.isDirectory) {
    const children = await readAllEntries(entry.createReader());
    for (const child of children) await walkEntry(child, rel, files);
  }
}

function stripCommonRoot(rawMap) {
  const keys = [...rawMap.keys()];
  if (!keys.length) return { rootName: "", files: rawMap };
  const firstParts = keys.map((k) => k.split("/"));
  if (firstParts.every((p) => p.length > 1 && p[0] === firstParts[0][0])) {
    const rootName = firstParts[0][0];
    const stripped = new Map();
    for (const [k, v] of rawMap) stripped.set(k.slice(rootName.length + 1), v);
    return { rootName, files: stripped };
  }
  return { rootName: "", files: rawMap };
}

export async function collectDroppedFiles(dataTransfer) {
  const raw = new Map();
  const items = [...(dataTransfer.items ?? [])];
  const entries = items.map((item) => item.webkitGetAsEntry?.()).filter(Boolean);
  if (entries.length) {
    for (const entry of entries) await walkEntry(entry, "", raw);
  } else {
    for (const file of dataTransfer.files ?? []) raw.set(file.name, file);
  }
  return stripCommonRoot(raw);
}

export function collectPickedFiles(fileList) {
  const raw = new Map();
  for (const file of fileList ?? []) {
    const rel = file.webkitRelativePath || file.name;
    raw.set(rel, file);
  }
  return stripCommonRoot(raw);
}

function lookupFile(files, wanted) {
  const clean = wanted.replace(/^\/+/, "");
  if (files.has(clean)) return files.get(clean);
  const lower = clean.toLowerCase();
  for (const [k, v] of files) if (k.toLowerCase() === lower) return v;
  return null;
}

function relativeSuffix(path) {
  const parts = path.replace(/\\/g, "/").split("/");
  const stripIdx = parts.lastIndexOf("strips");
  if (stripIdx >= 0) return parts.slice(stripIdx).join("/");
  return parts[parts.length - 1];
}

function makeLocalByteReader(files) {
  return async (path) => {
    const rel = relativeSuffix(path);
    const file = lookupFile(files, rel);
    if (!file) throw new Error("Local file not found in folder: " + rel);
    return file.arrayBuffer();
  };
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
        // Flip vertically to top-down display coordinates matching prepare_galactic_center.py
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

function toLuminanceTone(light) {
  const k = Math.asinh(4.1 / 0.105);
  return 0.105 * Math.sinh(Math.max(0, (light - 0.008) / 0.985) * k);
}

function toRadioMicroJy(v) {
  return v > 0 ? 35 + 105 * Math.sinh(v * Math.asinh((26000 - 35) / 105)) : 0;
}

function toXrayFlux(v) {
  return v > 0 ? 1.1e-6 * (1 + Math.sinh(v * Math.asinh(6 / 1.1))) : 0;
}

async function readExposureSources(files, metadata) {
  const manifest = lookupFile(files, "exposure-review.json");
  if (!manifest) return undefined;
  const doc = JSON.parse(await manifest.text());
  const supported = ["F850LP", "F606W", "F435W"];
  if (doc.schema !== "lightfield.exposure-review.v1" || doc.width !== metadata.width ||
      doc.height !== metadata.height || metadata.hybrid || metadata.luminanceLayer !== 3 ||
      !Array.isArray(doc.exposures) || doc.exposures.length > 64 ||
      !supported.every(filter => doc.exposures.some(source => source.filter === filter))) {
    throw new Error("The exposure review manifest is incompatible with this image.");
  }
  const ids = new Set();
  const pixels = metadata.width * metadata.height;
  return doc.exposures.map(source => {
    const pixelsFile = typeof source.file === "string" && lookupFile(files, source.file);
    const maskFile = typeof source.mask === "string" ? lookupFile(files, source.mask) : null;
    if (typeof source.id !== "string" || !source.id || ids.has(source.id) ||
        !supported.includes(source.filter) || !Number.isFinite(source.seconds) || source.seconds <= 0 ||
        !Number.isFinite(source.sky) || !Number.isFinite(source.noise) || source.noise <= 0 ||
        !pixelsFile || pixelsFile.size !== pixels * 4 || (source.mask && maskFile?.size !== pixels)) {
      throw new Error("Missing or invalid exposure " + source.id + ".");
    }
    ids.add(source.id);
    return { ...source, pixelsFile, maskFile };
  });
}

async function loadStudioFolder(files, rootName, readRepairs, onProgress) {
  onProgress?.("Loading local studio folder…");
  const metaFile = lookupFile(files, "observation.json");
  const dataFile = lookupFile(files, "observation.f32");
  if (!metaFile || !dataFile) throw new Error("Studio folder is missing observation.json or observation.f32.");

  const [metadata, bytes] = await Promise.all([
    metaFile.text().then(JSON.parse),
    dataFile.arrayBuffer(),
  ]);

  // Auto-detect local full-resolution native strips or native VIS file
  const stripRowsAvailable = [...files.keys()]
    .map((k) => k.match(/^strips\/(\d+)\.f32$/i))
    .filter(Boolean)
    .map((m) => Number(m[1]))
    .sort((a, b) => a - b);
  const hasNativeVis = Boolean(lookupFile(files, "native-vis.f32"));
  const hasNative = stripRowsAvailable.length > 0 || hasNativeVis;

  if (hasNative) {
    metadata.previewOnly = false;
    if (stripRowsAvailable.length > 1 && !metadata.stripRows) {
      metadata.stripRows = stripRowsAvailable[1] - stripRowsAvailable[0];
    }
  } else {
    metadata.previewOnly = true;
  }

  const startFile = lookupFile(files, "starting-grade.json");
  const pubFile = lookupFile(files, "published.grade.json");
  const repairFile = lookupFile(files, metadata.hybrid ? "optical-repair-preview.bin" : "display-repair.bin");

  const [startingGrade, publishedGrade, repairBytes, exposureSources] = await Promise.all([
    startFile ? startFile.text().then(JSON.parse).catch(() => null) : null,
    pubFile ? pubFile.text().then(JSON.parse).catch(() => null) : null,
    repairFile ? repairFile.arrayBuffer() : null,
    readExposureSources(files, metadata),
  ]);

  const patch = repairBytes && readRepairs
    ? readRepairs(repairBytes, metadata.width * metadata.height, metadata.hybrid ? 2 : 5)
    : undefined;
  const savedComposite = startingGrade?.layers?.map(({ mask, ...layer }) => ({
    ...layer,
    pixels: mask ? Uint8Array.from(atob(mask), (b) => b.charCodeAt(0)) : null,
  }));

  const label = metadata.target || rootName || "Local folder";
  metadata.note = (metadata.note ? metadata.note + " · " : "") +
    (hasNative ? "local folder (" + stripRowsAvailable.length + " native strips)" : "local folder preview");

  return {
    kind: "observation",
    label,
    observation: {
      metadata,
      pixels: new Float32Array(bytes),
      patch,
      savedComposite,
      exposureSources,
      startingGrade,
      publishedGrade,
      readBytes: hasNative ? makeLocalByteReader(files) : null,
    },
  };
}

async function loadProjectBundle(files, rootName, onProgress) {
  onProgress?.("Reading lightfield-project.json…");
  const manifestFile = lookupFile(files, "lightfield-project.json");
  const manifest = JSON.parse(await manifestFile.text());
  if (manifest.schema !== "lightfield.project.v1") {
    throw new Error("Unsupported project manifest schema: " + manifest.schema);
  }
  const rFile = lookupFile(files, manifest.base?.r ?? "");
  const gFile = lookupFile(files, manifest.base?.g ?? "");
  const bFile = lookupFile(files, manifest.base?.b ?? "");
  if (!rFile || !gFile || !bFile) {
    throw new Error("Bundle is missing one or more base RGB FITS files.");
  }

  const overlays = manifest.overlays ?? [];
  const radioEntry = overlays.find((o) => o.kind === "radio");
  const xrayEntries = overlays.filter((o) => o.kind === "xray");
  const bfieldEntry = overlays.find((o) => o.streamlines);

  const radioFile = radioEntry ? lookupFile(files, radioEntry.file) : null;
  const xrayFiles = xrayEntries.map((o) => ({ entry: o, file: lookupFile(files, o.file) })).filter((x) => x.file);

  onProgress?.("Decoding local FITS planes…");
  const [rBuf, gBuf, bBuf] = await Promise.all([
    readFitsBytes(rFile, NATIVE_FITS_LIMIT),
    readFitsBytes(gFile, NATIVE_FITS_LIMIT),
    readFitsBytes(bFile, NATIVE_FITS_LIMIT),
  ]);
  const rParsed = parseFitsPrimary(rBuf);
  const gParsed = parseFitsPrimary(gBuf);
  const bParsed = parseFitsPrimary(bBuf);
  const nativeW = rParsed.image.width;
  const nativeH = rParsed.image.height;

  const radioParsed = radioFile ? parseFitsPrimary(await readFitsBytes(radioFile, NATIVE_FITS_LIMIT)) : null;
  const xrayParsed = [];
  for (const { entry, file } of xrayFiles) {
    xrayParsed.push({ entry, parsed: parseFitsPrimary(await readFitsBytes(file, NATIVE_FITS_LIMIT)) });
  }

  onProgress?.("Building interactive preview…");
  const prevW = Math.min(1200, nativeW);
  const prevH = Math.max(1, Math.round(prevW * nativeH / nativeW));
  const rPrev = boxDownsampleFits(rParsed, prevW, prevH);
  const gPrev = boxDownsampleFits(gParsed, prevW, prevH);
  const bPrev = boxDownsampleFits(bParsed, prevW, prevH);
  const radioPrev = radioParsed ? boxDownsampleFits(radioParsed, prevW, prevH) : null;
  const xrayPrev = xrayParsed.length ? new Float32Array(prevW * prevH) : null;
  if (xrayPrev) {
    const weights = xrayParsed.length === 3 ? [0.23, 0.35, 0.42] : xrayParsed.map(() => 1 / xrayParsed.length);
    xrayParsed.forEach(({ parsed }, idx) => {
      const plane = boxDownsampleFits(parsed, prevW, prevH);
      const w = weights[idx];
      for (let i = 0; i < plane.length; i++) xrayPrev[i] += w * plane[i];
    });
  }

  const lumPrev = new Float32Array(prevW * prevH);
  for (let i = 0; i < prevW * prevH; i++) {
    const light = 0.2126 * rPrev[i] + 0.7152 * gPrev[i] + 0.0722 * bPrev[i];
    lumPrev[i] = toLuminanceTone(light);
  }
  const detailPrev = fastUnsharp(lumPrev, prevW, prevH);

  const pixels = new Float32Array(prevW * prevH * 9);
  for (let i = 0; i < prevW * prevH; i++) {
    const o = i * 9;
    pixels[o] = rPrev[i];
    pixels[o + 1] = gPrev[i];
    pixels[o + 2] = bPrev[i];
    pixels[o + 3] = lumPrev[i];
    pixels[o + 5] = radioPrev ? toRadioMicroJy(radioPrev[i]) : 0;
    pixels[o + 6] = detailPrev[i];
    pixels[o + 7] = xrayPrev ? toXrayFlux(xrayPrev[i]) : 0;
    pixels[o + 8] = xrayPrev && xrayPrev[i] > 0 ? 1 : 0;
  }

  const stripRows = 96;
  // Synthesize native full-res strips on demand directly from the local FITS buffers!
  const readBytes = async (path) => {
    const m = relativeSuffix(path).match(/^strips\/(\d+)\.f32$/i);
    if (!m) throw new Error("Unsupported local bundle path: " + path);
    const row = Number(m[1]);
    const count = Math.min(stripRows, nativeH - row);
    const strip = new Float32Array(count * nativeW * 9);
    const xWeights = xrayParsed.length === 3 ? [0.23, 0.35, 0.42] : xrayParsed.map(() => 1 / Math.max(1, xrayParsed.length));
    for (let dy = 0; dy < count; dy++) {
      const fy = nativeH - 1 - (row + dy);
      const srcRow = fy * nativeW;
      const dstRow = dy * nativeW;
      for (let x = 0; x < nativeW; x++) {
        const si = srcRow + x;
        const o = (dstRow + x) * 9;
        const r = Math.max(0, rParsed.sampleAt(si) || 0);
        const g = Math.max(0, gParsed.sampleAt(si) || 0);
        const b = Math.max(0, bParsed.sampleAt(si) || 0);
        const lum = toLuminanceTone(0.2126 * r + 0.7152 * g + 0.0722 * b);
        strip[o] = r;
        strip[o + 1] = g;
        strip[o + 2] = b;
        strip[o + 3] = lum;
        if (radioParsed) strip[o + 5] = toRadioMicroJy(Math.max(0, radioParsed.sampleAt(si) || 0));
        if (xrayParsed.length) {
          let xv = 0;
          for (let k = 0; k < xrayParsed.length; k++) xv += xWeights[k] * Math.max(0, xrayParsed[k].parsed.sampleAt(si) || 0);
          strip[o + 7] = toXrayFlux(xv);
          strip[o + 8] = xv > 0 ? 1 : 0;
        }
      }
    }
    return strip.buffer;
  };

  const metadata = {
    slug: manifest.id || rootName || "local-project",
    target: manifest.name || rootName || "Local FITS Project",
    subtitle: manifest.subtitle || `${nativeW.toLocaleString()} × ${nativeH.toLocaleString()} local bundle`,
    width: prevW,
    height: prevH,
    parent_pixels: [nativeW, nativeH],
    stripRows,
    hybrid: true,
    xray: true,
    luminanceLayer: 3,
    previewOnly: false,
    magnetic: bfieldEntry?.streamlines ?? undefined,
    note: `local FITS bundle (${nativeW.toLocaleString()} × ${nativeH.toLocaleString()} native ready)`,
    layers: [
      { filter: "Red", label: manifest.base.r, color: "#f38667", channel: 0 },
      { filter: "Green", label: manifest.base.g, color: "#bdd79a", channel: 1 },
      { filter: "Blue", label: manifest.base.b, color: "#92b6ff", channel: 2 },
      { filter: "Luminance", label: "Composite luminance", color: "#f5edcb", channel: 3 },
      ...(radioEntry ? [{ filter: "Radio", label: radioEntry.label || "Radio", color: "#77a8ff", channel: 5 }] : []),
      ...(xrayEntries.length ? [{ filter: "X-ray", label: xrayEntries[0].label || "X-ray", color: "#ff8f4f", channel: 7 }] : []),
    ],
  };

  const startingGrade = {
    settings: manifest.defaultGrade ?? {},
    layers: [
      { mode: "normal", opacity: 100, maskOpacity: 100, inverted: false },
      { mode: "screen", opacity: 0, maskOpacity: 100, inverted: false },
      { mode: "screen", opacity: Math.round((radioEntry?.opacity ?? 0.85) * 100), maskOpacity: 100, inverted: false },
      { mode: "screen", opacity: xrayEntries.length ? 60 : 0, maskOpacity: 100, inverted: false },
    ],
    layerOrder: [0, 3, 2],
    credit: manifest.credit ?? undefined,
  };

  return {
    kind: "observation",
    label: metadata.target,
    observation: { metadata, pixels, startingGrade, readBytes },
  };
}

export async function importLocalFolder(files, rootName, { readRepairs, onProgress } = {}) {
  if (!files.size) throw new Error("No files found in the dropped folder.");

  // Single .grade.json file drop
  if (files.size === 1) {
    const [name, file] = [...files.entries()][0];
    if (name.toLowerCase().endsWith(".json")) {
      const doc = JSON.parse(await file.text());
      if (doc.format === "lightfield-grade" || doc.state?.settings) {
        return { kind: "grade", file, doc };
      }
    }
  }

  // Case 1: Local studio folder (observation.json + observation.f32 + optional strips/*.f32)
  if (lookupFile(files, "observation.json") && lookupFile(files, "observation.f32")) {
    return loadStudioFolder(files, rootName, readRepairs, onProgress);
  }

  // Case 2: lightfield.project.v1 FITS bundle
  if (lookupFile(files, "lightfield-project.json")) {
    return loadProjectBundle(files, rootName, onProgress);
  }

  // Case 3: Loose folder of FITS files
  const fitsFiles = [...files.entries()]
    .filter(([k]) => FITS_EXT.test(k) && !k.split("/").some((p) => p.startsWith(".")))
    .map(([, f]) => f);
  if (fitsFiles.length) {
    onProgress?.(`Importing ${fitsFiles.length} local FITS file(s)…`);
    const pick = fitsFiles.length >= 3 ? fitsFiles.slice(0, 3) : [fitsFiles[0]];
    const observation = await importFits(pick);
    return { kind: "observation", label: observation.metadata.target, observation };
  }

  throw new Error("Folder must contain observation.json + observation.f32, lightfield-project.json, or FITS files.");
}
