import { reproject, tanWcs } from "./wcs.js";

const BLOCK = 2880;
const LIMIT = 120 * 1024 * 1024;
const colors = ["#ef9990", "#97c8a1", "#91b6ec"];
const channels = ["red", "green", "blue"];
const decoder = new TextDecoder("ascii");

export async function readFitsBytes(file, limit = LIMIT) {
  if (file.size > limit) throw new Error(file.name + " exceeds the " + Math.round(limit / (1024 * 1024)) + " MiB import limit.");
  if (!file.name.toLowerCase().endsWith(".gz")) return file.arrayBuffer();
  const reader = file.stream().pipeThrough(new DecompressionStream("gzip")).getReader();
  const chunks = [];
  let size = 0;
  try {
    while (true) {
      const { done, value } = await reader.read();
      if (done) break;
      size += value.length;
      if (size > limit) throw new Error(file.name + " expands beyond the " + Math.round(limit / (1024 * 1024)) + " MiB import limit.");
      chunks.push(value);
    }
  } finally {
    await reader.cancel();
  }
  return new Blob(chunks).arrayBuffer();
}

async function bytesOf(file) {
  return readFitsBytes(file, LIMIT);
}

function readHeader(buffer, offset) {
  const header = {};
  for (let pos = offset; pos + 80 <= buffer.byteLength; pos += 80) {
    const card = decoder.decode(new Uint8Array(buffer, pos, 80));
    const key = card.substring(0, 8).trim();
    if (key === "END") return [header, offset + Math.ceil((pos - offset + 80) / BLOCK) * BLOCK];
    if (card[8] !== "=" || !key) continue;
    const field = card.slice(10).trim();
    const quoted = field.match(/^'((?:[^']|'')*)'/);
    const raw = field.split("/")[0].trim();
    header[key] = quoted ? quoted[1].replaceAll("''", "'").trim() : Number(raw.replace(/[Dd]/, "E"));
  }
  throw new Error("FITS header is incomplete.");
}

function imageHdus(buffer) {
  if (decoder.decode(new Uint8Array(buffer, 0, Math.min(buffer.byteLength, 6))) !== "SIMPLE") {
    throw new Error("The file does not start with a FITS header.");
  }
  const images = [];
  const lengths = new Set([8, 16, 32, 64, -32, -64]);
  let offset = 0;
  while (offset + BLOCK <= buffer.byteLength) {
    const [header, start] = readHeader(buffer, offset);
    const length = Math.abs(header.BITPIX) / 8;
    if (!lengths.has(header.BITPIX) || !Number.isInteger(header.NAXIS) || header.NAXIS < 0 || header.NAXIS > 16) {
      throw new Error("Unsupported FITS layout.");
    }
    const dims = Array.from({ length: header.NAXIS }, (_, i) => header["NAXIS" + (i + 1)]);
    if (dims.some((n) => !Number.isInteger(n) || n < 0)) throw new Error("Invalid FITS dimensions.");
    const size = ((dims.length ? dims.reduce((a, b) => a * b, 1) : 0) + (header.PCOUNT ?? 0))
      * (header.GCOUNT ?? 1) * length;
    if (!Number.isSafeInteger(size) || size < 0 || start + size > buffer.byteLength) throw new Error("FITS data is incomplete.");
    if (dims.length === 2 && dims.every((n) => n > 0) && (!header.XTENSION || header.XTENSION === "IMAGE")) {
      images.push({ header, start, length, width: dims[0], height: dims[1] });
    }
    offset = start + Math.ceil(size / BLOCK) * BLOCK;
  }
  return images;
}

function sample(view, image, at) {
  const { header, length, start } = image;
  const byte = start + at * length;
  let value;
  switch (header.BITPIX) {
    case 8: value = view.getUint8(byte); break;
    case 16: value = view.getInt16(byte); break;
    case 32: value = view.getInt32(byte); break;
    case 64: value = Number(view.getBigInt64(byte)); break;
    case -32: value = view.getFloat32(byte); break;
    case -64: value = view.getFloat64(byte); break;
  }
  return header.BITPIX > 0 && value === header.BLANK ? NaN : value * (header.BSCALE ?? 1) + (header.BZERO ?? 0);
}

export function parseFitsPrimary(buffer) {
  const images = imageHdus(buffer);
  const image = images.find(({ header }) => header.EXTNAME === "SCI")
    ?? images.find(({ header }) => !header.XTENSION);
  if (!image) throw new Error("Choose a 2D primary FITS image or a file with a SCI image extension.");
  const view = new DataView(buffer);
  return { image, view, sampleAt: (at) => sample(view, image, at) };
}

async function readPlane(file) {
  const buffer = await bytesOf(file);
  const images = imageHdus(buffer);
  const image = images.find(({ header }) => header.EXTNAME === "SCI")
    ?? images.find(({ header }) => !header.XTENSION);
  if (!image) throw new Error("Choose a 2D primary FITS image or a file with a SCI image extension.");
  const weight = images.find(({ header, width, height }) => header.EXTNAME === "WHT" && width === image.width && height === image.height);
  const block = Math.ceil(Math.max(image.width, image.height) / 2200);
  const width = Math.floor(image.width / block);
  const height = Math.floor(image.height / block);
  if (width < 2 || height < 2) throw new Error("The FITS image is too narrow for this preview.");
  const view = new DataView(buffer);
  const values = new Float32Array(width * height);
  for (let y = 0; y < height; y++) {
    for (let x = 0; x < width; x++) {
      let sum = 0, count = 0;
      for (let dy = 0; dy < block; dy++) {
        for (let dx = 0; dx < block; dx++) {
          const i = ((height - 1 - y) * block + dy) * image.width + x * block + dx;
          const value = sample(view, image, i);
          if (Number.isFinite(value) && (!weight || sample(view, weight, i) > 0)) {
            sum += value;
            count++;
          }
        }
      }
      values[y * width + x] = count >= block * block * 0.8 ? sum / count : NaN;
    }
  }
  const grid = Object.fromEntries(Object.entries(image.header).filter(([key]) =>
    /^(CTYPE[12]|CUNIT[12]|CR(VaL|PIX)[12]|CDELT[12]|CROTA[12]|(CD|PC)[12]_[12]|PV[12]_\d+|[AB](_ORDER|_\d+_\d+)|RADESYS|EQUINOX|LONPOLE|LATPOLE)$/i.test(key)));
  return {
    values, width, height, grid, native: [image.width, image.height], wcs: tanWcs(image.header, block),
    filter: image.header.FILTER ?? image.header.FILTER1,
  };
}

function equalGrid(a, b) {
  if (!a.native.every((value, i) => value === b.native[i])) return false;
  const keys = new Set([...Object.keys(a.grid), ...Object.keys(b.grid)]);
  return [...keys].every((key) => {
    const x = a.grid[key], y = b.grid[key];
    return typeof x === "number" && typeof y === "number"
      ? Math.abs(x - y) <= 1e-10 * Math.max(1, Math.abs(x), Math.abs(y))
      : x === y;
  });
}

function displayStats(values) {
  const samples = [];
  const step = Math.max(1, Math.floor(values.length / 30000));
  for (let i = 0; i < values.length; i += step) if (Number.isFinite(values[i])) samples.push(values[i]);
  if (!samples.length) throw new Error("The FITS image has no usable pixels.");
  samples.sort((a, b) => a - b);
  const at = (p) => samples[Math.floor((samples.length - 1) * p)];
  const black = at(0.15);
  const white = at(0.998) > black ? at(0.998) : at(1);
  if (white <= black) throw new Error("The FITS image has no measurable display contrast.");
  return { black, scale: (white - black) * 4 };
}

export async function importFits(files) {
  const mono = files.length === 1;
  const images = [];
  for (const file of files) images.push(await readPlane(file));
  let aligned = false;
  if (images.some((image) => !equalGrid(images[0], image))) {
    // Different telescopes or pointings: resample every band onto the first band's sky grid.
    if (images.some((image) => !image.wcs)) {
      throw new Error("These bands use different pixel grids and at least one has no TAN WCS, so they cannot be aligned automatically.");
    }
    for (const image of images.slice(1)) {
      image.values = reproject(images[0], image);
      image.width = images[0].width;
      image.height = images[0].height;
    }
    aligned = true;
  }
  const rgb = mono ? [images[0], images[0], images[0]] : images;
  const stats = rgb.map(({ values }) => displayStats(values));
  const { width, height } = rgb[0];
  const pixels = new Float32Array(width * height * 3);
  let valid = 0;
  for (let i = 0; i < width * height; i++) {
    const covered = rgb.every(({ values }) => Number.isFinite(values[i]));
    if (covered) valid++;
    for (let c = 0; c < 3; c++) {
      pixels[3 * i + c] = covered ? (rgb[c].values[i] - stats[c].black) / stats[c].scale : NaN;
    }
  }
  if (!valid) throw new Error("The bands have no shared valid pixels.");
  const title = files[0].name.replace(/\.(fits|fit|fts)(\.gz)?$/i, "");
  const metadata = {
    slug: title, target: title, subtitle: mono ? "Local FITS · Monochrome" : "Local FITS · Three-band composite",
    note: aligned ? "local FITS · bands aligned to " + files[0].name + " by TAN WCS"
      : Object.keys(images[0].grid).length ? "local FITS preview" : "local FITS · alignment supplied by user",
    width, height, skyStep: 0.00005, balancedDetail: 44,
    layers: images.map((image, i) => ({
      filter: image.filter || (mono ? "Monochrome" : channels[i]),
      color: mono ? "#e8e2dc" : colors[i],
      label: mono ? "grayscale" : channels[i],
    })),
  };
  return { metadata, pixels };
}
