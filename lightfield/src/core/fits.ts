import type { BandRole, FitsHeader, FitsMetadata, FitsPlane } from "./types";
import { extractTanWcs } from "./wcs";

const FITS_BLOCK = 2880;
const MAX_FILE_BYTES = 160 * 1024 * 1024;
const ASCII_DECODER = new TextDecoder("ascii");

interface ImageHdu {
  header: FitsHeader;
  dataOffset: number;
  bytesPerPixel: number;
  width: number;
  height: number;
}

function readHeaderBlock(buffer: ArrayBuffer, offset: number): [FitsHeader, number] {
  const header: FitsHeader = {};
  const bytes = new Uint8Array(buffer);
  for (let pos = offset; pos + 80 <= buffer.byteLength; pos += 80) {
    const card = ASCII_DECODER.decode(bytes.subarray(pos, pos + 80));
    const key = card.substring(0, 8).trim();
    if (key === "END") {
      const blocks = Math.ceil((pos - offset + 80) / FITS_BLOCK);
      return [header, offset + blocks * FITS_BLOCK];
    }
    if (card[8] !== "=" || !key) continue;
    const valueField = card.slice(10).trim();
    const quoted = valueField.match(/^'((?:[^']|'')*)'/);
    if (quoted) {
      header[key] = quoted[1].replaceAll("''", "'").trim();
      continue;
    }
    const raw = valueField.split("/")[0].trim();
    if (raw === "T") {
      header[key] = true;
    } else if (raw === "F") {
      header[key] = false;
    } else {
      const num = Number(raw.replace(/[Dd]/, "E"));
      if (Number.isFinite(num)) header[key] = num;
    }
  }
  throw new Error("Incomplete FITS header (missing END card).");
}

function findImageHdus(buffer: ArrayBuffer): ImageHdu[] {
  const magic = ASCII_DECODER.decode(new Uint8Array(buffer, 0, Math.min(6, buffer.byteLength)));
  if (magic !== "SIMPLE") {
    throw new Error("File does not start with a valid FITS SIMPLE header.");
  }
  const validBitpix = new Set([8, 16, 32, 64, -32, -64]);
  const hdus: ImageHdu[] = [];
  let offset = 0;

  while (offset + FITS_BLOCK <= buffer.byteLength) {
    const [header, dataOffset] = readHeaderBlock(buffer, offset);
    const bitpix = Number(header.BITPIX);
    const naxis = Number(header.NAXIS);
    if (!validBitpix.has(bitpix) || !Number.isInteger(naxis) || naxis < 0 || naxis > 16) {
      throw new Error(`Unsupported FITS layout (BITPIX=${bitpix}, NAXIS=${naxis}).`);
    }
    const bytesPerPixel = Math.abs(bitpix) / 8;
    const dims: number[] = [];
    for (let i = 1; i <= naxis; i++) {
      const d = Number(header[`NAXIS${i}`]);
      if (!Number.isInteger(d) || d < 0) throw new Error(`Invalid NAXIS${i} dimension.`);
      dims.push(d);
    }
    const pixelCount = dims.length ? dims.reduce((a, b) => a * b, 1) : 0;
    const pcount = Number(header.PCOUNT ?? 0);
    const gcount = Number(header.GCOUNT ?? 1);
    const byteSize = (pixelCount + pcount) * gcount * bytesPerPixel;
    if (!Number.isSafeInteger(byteSize) || byteSize < 0 || dataOffset + byteSize > buffer.byteLength) {
      throw new Error("FITS image payload is truncated.");
    }
    const ext = typeof header.XTENSION === "string" ? header.XTENSION.toUpperCase() : "";
    if (dims.length >= 2 && dims[0] > 0 && dims[1] > 0 && (!ext || ext === "IMAGE")) {
      hdus.push({
        header,
        dataOffset,
        bytesPerPixel,
        width: dims[0],
        height: dims[1],
      });
    }
    offset = dataOffset + Math.ceil(byteSize / FITS_BLOCK) * FITS_BLOCK;
  }
  return hdus;
}

function readSample(view: DataView, hdu: ImageHdu, index: number): number {
  const bitpix = Number(hdu.header.BITPIX);
  const byte = hdu.dataOffset + index * hdu.bytesPerPixel;
  let raw: number;
  switch (bitpix) {
    case 8: raw = view.getUint8(byte); break;
    case 16: raw = view.getInt16(byte, false); break;
    case 32: raw = view.getInt32(byte, false); break;
    case 64: raw = Number(view.getBigInt64(byte, false)); break;
    case -32: raw = view.getFloat32(byte, false); break;
    case -64: raw = view.getFloat64(byte, false); break;
    default: return NaN;
  }
  const blank = hdu.header.BLANK;
  if (bitpix > 0 && typeof blank === "number" && raw === blank) return NaN;
  const bscale = typeof hdu.header.BSCALE === "number" ? hdu.header.BSCALE : 1;
  const bzero = typeof hdu.header.BZERO === "number" ? hdu.header.BZERO : 0;
  return raw * bscale + bzero;
}

export function detectBandRole(header: FitsHeader, fileName: string): BandRole {
  const haystack = [
    header.FILTER,
    header.FILTER1,
    header.FILTER2,
    header.INSTRUME,
    header.TELESCOP,
    header.BAND,
    fileName,
  ]
    .filter((v): v is string => typeof v === "string")
    .join(" ")
    .toLowerCase();

  if (/\b(meerkat|vla|lofar|radio|1\.28|ghz|mhz)\b/.test(haystack)) return "radio";
  if (/\b(chandra|acis|xmm|xray|x-ray|kev|suzaku)\b/.test(haystack)) return "xray";
  if (/\b(ha|h-alpha|halpha|h_alpha|f656n|656nm)\b/.test(haystack)) return "ha";
  if (/\b(oiii|o3|o_iii|f502n|500nm)\b/.test(haystack)) return "oiii";
  if (/\b(sii|s2|s_ii|f673n|672nm)\b/.test(haystack)) return "sii";
  if (/\b(f444w|f356w|f277w|f200w|nisp|nir|y-band|j-band|h-band|k-band|irac)\b/.test(haystack)) return "ir";
  if (/\b(f150w|f115w|f814w|r-band|i-band|_r\.|_i\.|red)\b/.test(haystack)) return "red";
  if (/\b(f090w|f606w|f555w|g-band|v-band|_g\.|_v\.|green)\b/.test(haystack)) return "green";
  if (/\b(f435w|f475w|b-band|u-band|_b\.|_u\.|blue)\b/.test(haystack)) return "blue";
  if (/\b(vis|lum|luminance|clear|pan)\b/.test(haystack)) return "luminance";
  return "unknown";
}

function extractMetadata(header: FitsHeader, fileName: string): FitsMetadata {
  const str = (k: string): string => (typeof header[k] === "string" ? String(header[k]).trim() : "");
  const filter = str("FILTER") || str("FILTER1") || str("FILTER2") || str("BAND");
  return {
    object: str("OBJECT") || fileName.replace(/\.(fits?|fts)(\.gz)?$/i, ""),
    telescope: str("TELESCOP"),
    instrument: str("INSTRUME"),
    filter,
    dateObs: str("DATE-OBS"),
    exptime: typeof header.EXPTIME === "number" ? header.EXPTIME : null,
  };
}

export function parseFitsBuffer(buffer: ArrayBuffer, fileName: string, maxDim = 1800): FitsPlane {
  const hdus = findImageHdus(buffer);
  const sci =
    hdus.find((h) => String(h.header.EXTNAME ?? "").toUpperCase() === "SCI") ??
    hdus.find((h) => !h.header.XTENSION) ??
    hdus[0];
  if (!sci) {
    throw new Error("No 2D image HDU found in FITS file.");
  }

  const wht = hdus.find(
    (h) =>
      String(h.header.EXTNAME ?? "").toUpperCase() === "WHT" &&
      h.width === sci.width &&
      h.height === sci.height
  );

  const downsample = Math.max(1, Math.ceil(Math.max(sci.width, sci.height) / maxDim));
  const width = Math.floor(sci.width / downsample);
  const height = Math.floor(sci.height / downsample);
  if (width < 2 || height < 2) {
    throw new Error("FITS image is too small to render.");
  }

  const view = new DataView(buffer);
  const values = new Float32Array(width * height);

  // Store in FITS native orientation (row 0 = bottom / FITS Y=1) so WCS pixel coordinates
  // match directly; renderer flips Y once on canvas output.
  for (let y = 0; y < height; y++) {
    for (let x = 0; x < width; x++) {
      let sum = 0;
      let count = 0;
      const baseY = y * downsample;
      const baseX = x * downsample;
      for (let dy = 0; dy < downsample; dy++) {
        const rowStart = (baseY + dy) * sci.width + baseX;
        for (let dx = 0; dx < downsample; dx++) {
          const idx = rowStart + dx;
          if (wht) {
            const w = readSample(view, wht, idx);
            if (!Number.isFinite(w) || w <= 0) continue;
          }
          const v = readSample(view, sci, idx);
          if (Number.isFinite(v)) {
            sum += v;
            count++;
          }
        }
      }
      values[y * width + x] = count > 0 ? sum / count : NaN;
    }
  }

  const mergedHeader: FitsHeader = { ...hdus[0].header, ...sci.header };
  const metadata = extractMetadata(mergedHeader, fileName);
  const role = detectBandRole(mergedHeader, fileName);
  const wcs = extractTanWcs(mergedHeader, downsample);
  const label = metadata.filter
    ? `${metadata.instrument || metadata.telescope || "FITS"} · ${metadata.filter}`.trim()
    : fileName.replace(/\.(fits?|fts)(\.gz)?$/i, "");

  return {
    id: `${fileName}-${Date.now()}-${Math.random().toString(36).slice(2, 7)}`,
    fileName,
    label,
    width,
    height,
    nativeWidth: sci.width,
    nativeHeight: sci.height,
    downsample,
    values,
    header: mergedHeader,
    metadata,
    wcs,
    role,
  };
}

export async function parseStoredFits(buffer: ArrayBuffer, fileName: string, maxDim = 1800): Promise<FitsPlane> {
  if (fileName.toLowerCase().endsWith(".gz") && typeof DecompressionStream !== "undefined") {
    const stream = new Blob([buffer]).stream().pipeThrough(new DecompressionStream("gzip"));
    const decompressed = await new Response(stream).arrayBuffer();
    return parseFitsBuffer(decompressed, fileName, maxDim);
  }
  return parseFitsBuffer(buffer, fileName, maxDim);
}

export async function parseFitsFile(file: File, maxDim = 1800): Promise<FitsPlane> {
  if (file.size > MAX_FILE_BYTES) {
    throw new Error(`${file.name} exceeds the 160 MiB browser limit.`);
  }
  let buffer: ArrayBuffer;
  if (file.name.toLowerCase().endsWith(".gz")) {
    const reader = file.stream().pipeThrough(new DecompressionStream("gzip")).getReader();
    const chunks: Uint8Array[] = [];
    let total = 0;
    try {
      while (true) {
        const { done, value } = await reader.read();
        if (done) break;
        total += value.byteLength;
        if (total > MAX_FILE_BYTES) throw new Error(`${file.name} expands beyond 160 MiB.`);
        chunks.push(value);
      }
    } finally {
      await reader.cancel();
    }
    const merged = new Uint8Array(total);
    let offset = 0;
    for (const c of chunks) {
      merged.set(c, offset);
      offset += c.byteLength;
    }
    buffer = merged.buffer;
  } else {
    buffer = await file.arrayBuffer();
  }
  return parseFitsBuffer(buffer, file.name, maxDim);
}

/**
 * Encode a 2D Float32Array into a standards-compliant BITPIX=-32 FITS ArrayBuffer.
 * Useful for synthetic test fixtures and demo FITS exports.
 */
export function encodeFits2D(
  width: number,
  height: number,
  data: Float32Array,
  extraHeaders: FitsHeader = {}
): ArrayBuffer {
  const formatCard = (key: string, value: string | number | boolean): string => {
    const k = key.toUpperCase().slice(0, 8).padEnd(8, " ");
    let valStr: string;
    if (typeof value === "boolean") {
      valStr = (value ? "T" : "F").padStart(20, " ");
    } else if (typeof value === "number") {
      valStr = String(value).padStart(20, " ");
    } else {
      const escaped = value.replaceAll("'", "''");
      valStr = `'${escaped.padEnd(8, " ")}'`;
    }
    return `${k}= ${valStr}`.padEnd(80, " ").slice(0, 80);
  };

  const baseCards: Array<[string, string | number | boolean]> = [
    ["SIMPLE", true],
    ["BITPIX", -32],
    ["NAXIS", 2],
    ["NAXIS1", width],
    ["NAXIS2", height],
  ];
  for (const [k, v] of Object.entries(extraHeaders)) {
    if (["SIMPLE", "BITPIX", "NAXIS", "NAXIS1", "NAXIS2", "END"].includes(k.toUpperCase())) continue;
    baseCards.push([k, v]);
  }

  const cardStrings = baseCards.map(([k, v]) => formatCard(k, v));
  cardStrings.push("END".padEnd(80, " "));
  const headerBytes = Math.ceil((cardStrings.length * 80) / FITS_BLOCK) * FITS_BLOCK;
  const dataBytes = width * height * 4;
  const paddedDataBytes = Math.ceil(dataBytes / FITS_BLOCK) * FITS_BLOCK;

  const out = new ArrayBuffer(headerBytes + paddedDataBytes);
  const bytes = new Uint8Array(out);
  bytes.fill(32, 0, headerBytes); // ASCII space padding
  const enc = new TextEncoder();
  cardStrings.forEach((card, i) => {
    bytes.set(enc.encode(card), i * 80);
  });

  const view = new DataView(out, headerBytes);
  for (let i = 0; i < width * height; i++) {
    view.setFloat32(i * 4, data[i], false);
  }
  return out;
}
