const encode = new TextEncoder();
const decoder = new TextDecoder();
const utf8 = text => encode.encode(text);
const textAt = (bytes, offset, length) => decoder.decode(bytes.subarray(offset, offset + length));
const viewOf = bytes => new DataView(bytes.buffer, bytes.byteOffset, bytes.byteLength);
const exifPrefix = utf8("Exif\0\0");

function crc32(bytes) {
  let crc = 0xffffffff;
  for (const byte of bytes) {
    crc ^= byte;
    for (let bit = 0; bit < 8; bit++) crc = crc >>> 1 ^ (crc & 1 ? 0xedb88320 : 0);
  }
  return crc ^ 0xffffffff;
}

function pngCredit(bytes, text) {
  if (textAt(bytes, 1, 3) !== "PNG") throw new Error("Invalid PNG.");
  const data = utf8("Credit\0\0\0\0\0" + text);
  const chunk = new Uint8Array(12 + data.length);
  const view = viewOf(chunk);
  view.setUint32(0, data.length);
  chunk.set(utf8("iTXt"), 4);
  chunk.set(data, 8);
  view.setUint32(chunk.length - 4, crc32(chunk.subarray(4, -4)));
  const original = viewOf(bytes);
  const parts = [bytes.subarray(0, 8)];
  for (let start = 8; start + 12 <= bytes.length;) {
    const length = original.getUint32(start);
    const end = start + length + 12;
    if (end > bytes.length) break;
    const type = textAt(bytes, start + 4, 4);
    if (type === "IEND") return [...parts, chunk, bytes.subarray(start)];
    const credit = ["tEXt", "zTXt", "iTXt"].includes(type) &&
      length >= 7 && textAt(bytes, start + 8, 7) === "Credit\0";
    if (!credit) parts.push(bytes.subarray(start, end));
    start = end;
  }
  throw new Error("PNG is missing its end chunk.");
}

function exifCredit(existing, text) {
  // Append a replacement first TIFF directory so existing offsets, orientation,
  // profiles and camera tags remain valid in metadata-only imports.
  const original = existing ?? Uint8Array.from([73,73,42,0,8,0,0,0,0,0,0,0,0,0]);
  if (original.length < 14) throw new Error("Existing EXIF data is incomplete.");
  const old = viewOf(original);
  const order = textAt(original, 0, 2);
  const little = order === "II";
  if ((!little && order !== "MM") || old.getUint16(2, little) !== 42) throw new Error("Unsupported EXIF byte order.");
  const start = old.getUint32(4, little);
  if (start < 8 || start + 2 > original.length) throw new Error("Invalid EXIF directory offset.");
  const length = old.getUint16(start, little);
  const nextOffset = start + 2 + length * 12;
  if (nextOffset + 4 > original.length) throw new Error("Invalid EXIF directory length.");
  const entries = new Map();
  for (let offset = start + 2; offset < nextOffset; offset += 12) {
    entries.set(old.getUint16(offset, little), original.subarray(offset, offset + 12));
  }
  const description = utf8(text.replaceAll("′", "'").replaceAll("×", "x").replace(/[^\x0a\x20-\x7e]/gu, "?") + "\0");
  const unicode = new Uint8Array((text.length + 1) * 2);
  const utf16 = viewOf(unicode);
  for (let i = 0; i < text.length; i++) utf16.setUint16(i * 2, text.charCodeAt(i), true);
  const values = [[270, 2, description], [40092, 1, unicode]];
  for (const [tag] of values) entries.delete(tag);
  const directory = original.length + original.length % 2;
  const count = entries.size + values.length;
  const dataStart = directory + 2 + count * 12 + 4;
  const output = new Uint8Array(dataStart + description.length + description.length % 2 + unicode.length);
  output.set(original);
  const view = viewOf(output);
  view.setUint32(4, directory, little);
  view.setUint16(directory, count, little);
  let offset = dataStart;
  for (const [tag, type, content] of values) {
    const entry = new Uint8Array(12);
    const field = viewOf(entry);
    field.setUint16(0, tag, little);
    field.setUint16(2, type, little);
    field.setUint32(4, content.length, little);
    if (content.length <= 4) entry.set(content, 8);
    else {
      field.setUint32(8, offset, little);
      output.set(content, offset);
      offset += content.length + content.length % 2;
    }
    entries.set(tag, entry);
  }
  [...entries.keys()].sort((a,b) => a - b).forEach((tag,i) => output.set(entries.get(tag), directory + 2 + i * 12));
  view.setUint32(dataStart - 4, old.getUint32(nextOffset, little), little);
  return output;
}

function jpegCredit(bytes, text) {
  if (bytes[0] !== 0xff || bytes[1] !== 0xd8) throw new Error("Invalid JPEG.");
  const original = viewOf(bytes);
  let existing;
  let insert = 2;
  let replaceUntil = 2;
  for (let start = 2; start + 4 < bytes.length;) {
    if (bytes[start] !== 0xff) break;
    let marker = start + 1;
    while (bytes[marker] === 0xff) marker++;
    const type = bytes[marker];
    if (type === 0xda || type === 0xd9 || marker + 3 > bytes.length) break;
    const length = original.getUint16(marker + 1);
    const end = marker + 1 + length;
    if (length < 2 || end > bytes.length) throw new Error("Invalid JPEG metadata segment.");
    if (type === 0xe0 && insert === start) insert = replaceUntil = end;
    if (type === 0xe1 && textAt(bytes, marker + 3, 6) === "Exif\0\0") {
      existing = bytes.subarray(marker + 9, end);
      insert = start;
      replaceUntil = end;
      break;
    }
    start = end;
  }
  const exif = exifCredit(existing, text);
  const length = 2 + exifPrefix.length + exif.length;
  if (length > 65535) throw new Error("JPEG EXIF is too large to add this credit.");
  const header = new Uint8Array([0xff, 0xe1, length >>> 8, length & 255]);
  return [bytes.subarray(0, insert), header, exifPrefix, exif, bytes.subarray(replaceUntil)];
}

function riffChunk(type, data) {
  const chunk = new Uint8Array(8 + data.length + data.length % 2);
  chunk.set(utf8(type));
  viewOf(chunk).setUint32(4, data.length, true);
  chunk.set(data, 8);
  return chunk;
}

function webpCredit(bytes, text) {
  if (textAt(bytes, 0, 4) !== "RIFF" || textAt(bytes, 8, 4) !== "WEBP") throw new Error("Invalid WebP.");
  const original = viewOf(bytes);
  const chunks = [];
  let extended, existing, width, height, alpha;
  for (let start = 12; start + 8 <= bytes.length;) {
    const size = original.getUint32(start + 4, true);
    const end = start + 8 + size + size % 2;
    if (end > bytes.length) throw new Error("Invalid WebP metadata chunk.");
    const type = textAt(bytes, start, 4);
    const data = bytes.subarray(start + 8, start + 8 + size);
    if (type === "VP8X") {
      if (size !== 10) throw new Error("Invalid extended WebP header.");
      extended = data.slice();
    } else if (type === "EXIF") {
      existing = textAt(data, 0, 6) === "Exif\0\0" ? data.subarray(6) : data;
    } else {
      if (type === "VP8 " && size >= 10) {
        width = viewOf(data).getUint16(6, true) & 0x3fff;
        height = viewOf(data).getUint16(8, true) & 0x3fff;
      }
      if (type === "VP8L" && size >= 5) {
        const flags = viewOf(data).getUint32(1, true);
        width = (flags & 0x3fff) + 1;
        height = ((flags >>> 14) & 0x3fff) + 1;
        alpha = Boolean(flags & 0x10000000);
      }
      chunks.push({ type, bytes: bytes.subarray(start, end) });
    }
    start = end;
  }
  if (!extended) {
    if (!width || !height) throw new Error("Could not read the WebP dimensions.");
    extended = new Uint8Array(10);
    extended[0] = (alpha || chunks.some(chunk => chunk.type === "ALPH") ? 0x10 : 0) |
      (chunks.some(chunk => chunk.type === "ICCP") ? 0x20 : 0) |
      (chunks.some(chunk => chunk.type === "XMP ") ? 0x04 : 0);
    // WebP stores each canvas dimension minus one in three little-endian bytes.
    viewOf(extended).setUint32(4, width - 1, true);
    extended[7] = (height - 1) & 255;
    extended[8] = ((height - 1) >>> 8) & 255;
    extended[9] = (height - 1) >>> 16;
  }
  extended[0] |= 0x08;
  const image = [riffChunk("VP8X", extended), ...chunks.map(chunk => chunk.bytes)];
  const xmp = chunks.findIndex(chunk => chunk.type === "XMP ");
  image.splice(xmp < 0 ? image.length : xmp + 1, 0, riffChunk("EXIF", exifCredit(existing, text)));
  const header = bytes.slice(0, 12);
  viewOf(header).setUint32(4, 4 + image.reduce((sum, chunk) => sum + chunk.length, 0), true);
  return [header, ...image];
}

export async function embedCredit(blob, credit) {
  if (!credit) return blob;
  const bytes = new Uint8Array(await blob.arrayBuffer());
  const insert = { "image/png": pngCredit, "image/jpeg": jpegCredit, "image/webp": webpCredit }[blob.type];
  if (!insert) throw new Error("Credit metadata is supported for PNG, JPEG and WebP.");
  return new Blob(insert(bytes, credit), { type: blob.type });
}
