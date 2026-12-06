import type { StudioRecipe } from "./types";

const PNG_SIG = new Uint8Array([137, 80, 78, 71, 13, 10, 26, 10]);
const RECIPE_KEYWORD = "lightfield:recipe";
const UTF8_ENC = new TextEncoder();
const UTF8_DEC = new TextDecoder("utf-8");

// Standard IEEE 802.3 CRC-32 lookup table used by the PNG specification
const CRC_TABLE = new Uint32Array(256);
for (let n = 0; n < 256; n++) {
  let c = n;
  for (let k = 0; k < 8; k++) {
    c = (c & 1) !== 0 ? 0xedb88320 ^ (c >>> 1) : c >>> 1;
  }
  CRC_TABLE[n] = c >>> 0;
}

export function crc32(bytes: Uint8Array, start = 0, length = bytes.length - start): number {
  let c = 0xffffffff;
  const end = start + length;
  for (let i = start; i < end; i++) {
    c = CRC_TABLE[(c ^ bytes[i]) & 0xff] ^ (c >>> 8);
  }
  return (c ^ 0xffffffff) >>> 0;
}

export function isPng(bytes: Uint8Array): boolean {
  if (bytes.length < 8) return false;
  for (let i = 0; i < 8; i++) {
    if (bytes[i] !== PNG_SIG[i]) return false;
  }
  return true;
}

function makeITxtChunk(keyword: string, text: string): Uint8Array {
  const keyBytes = UTF8_ENC.encode(keyword);
  const textBytes = UTF8_ENC.encode(text);
  // keyword + NUL + compressionFlag(0) + compressionMethod(0) + langTag("") + NUL + translatedKey("") + NUL + text
  const dataLen = keyBytes.length + 5 + textBytes.length;
  const chunk = new Uint8Array(12 + dataLen);
  const view = new DataView(chunk.buffer);

  view.setUint32(0, dataLen, false);
  chunk[4] = 0x69; // 'i'
  chunk[5] = 0x54; // 'T'
  chunk[6] = 0x58; // 'X'
  chunk[7] = 0x74; // 't'

  let pos = 8;
  chunk.set(keyBytes, pos);
  pos += keyBytes.length;
  chunk[pos++] = 0; // NUL after keyword
  chunk[pos++] = 0; // compression flag = 0 (uncompressed)
  chunk[pos++] = 0; // compression method = 0
  chunk[pos++] = 0; // NUL after empty language tag
  chunk[pos++] = 0; // NUL after empty translated keyword
  chunk.set(textBytes, pos);

  const checksum = crc32(chunk, 4, 4 + dataLen);
  view.setUint32(8 + dataLen, checksum, false);
  return chunk;
}

function readChunkType(bytes: Uint8Array, offset: number): string {
  return String.fromCharCode(bytes[offset], bytes[offset + 1], bytes[offset + 2], bytes[offset + 3]);
}

function parseITxtPayload(data: Uint8Array): { keyword: string; text: string } | null {
  const nul1 = data.indexOf(0);
  if (nul1 <= 0 || nul1 + 4 >= data.length) return null;
  const keyword = UTF8_DEC.decode(data.subarray(0, nul1));
  const compFlag = data[nul1 + 1];
  if (compFlag !== 0) return null; // Only uncompressed UTF-8 iTXt is written/read here
  const nul2 = data.indexOf(0, nul1 + 3);
  if (nul2 < 0) return null;
  const nul3 = data.indexOf(0, nul2 + 1);
  if (nul3 < 0) return null;
  const text = UTF8_DEC.decode(data.subarray(nul3 + 1));
  return { keyword, text };
}

/**
 * Inject a Lightfield StudioRecipe into a valid PNG byte array as an iTXt chunk
 * immediately before the IEND chunk. Replaces any existing lightfield:recipe chunk.
 */
export function embedRecipeInPng(pngBytes: Uint8Array, recipe: StudioRecipe): Uint8Array {
  if (!isPng(pngBytes)) {
    throw new Error("Input is not a valid PNG file.");
  }

  const view = new DataView(pngBytes.buffer, pngBytes.byteOffset, pngBytes.byteLength);
  const parts: Uint8Array[] = [PNG_SIG];
  const recipeChunk = makeITxtChunk(RECIPE_KEYWORD, JSON.stringify(recipe));
  let inserted = false;
  let offset = 8;

  while (offset + 12 <= pngBytes.length) {
    const length = view.getUint32(offset, false);
    const totalChunkBytes = 12 + length;
    if (offset + totalChunkBytes > pngBytes.length) {
      throw new Error("Truncated PNG chunk encountered.");
    }
    const type = readChunkType(pngBytes, offset + 4);
    const chunkSlice = pngBytes.subarray(offset, offset + totalChunkBytes);

    if (type === "iTXt") {
      const parsed = parseITxtPayload(pngBytes.subarray(offset + 8, offset + 8 + length));
      if (parsed?.keyword === RECIPE_KEYWORD) {
        offset += totalChunkBytes;
        continue; // Drop old recipe chunk before writing fresh one
      }
    }

    if (type === "IEND") {
      parts.push(recipeChunk);
      inserted = true;
    }

    parts.push(chunkSlice);
    offset += totalChunkBytes;
    if (type === "IEND") break;
  }

  if (!inserted) {
    throw new Error("PNG file is missing an IEND chunk.");
  }

  const totalLen = parts.reduce((sum, p) => sum + p.length, 0);
  const out = new Uint8Array(totalLen);
  let cursor = 0;
  for (const part of parts) {
    out.set(part, cursor);
    cursor += part.length;
  }
  return out;
}

/**
 * Extract and validate a Lightfield StudioRecipe embedded in a PNG file's iTXt chunk.
 * Returns null if the PNG has no Lightfield recipe.
 */
export function extractRecipeFromPng(pngBytes: Uint8Array): StudioRecipe | null {
  if (!isPng(pngBytes)) return null;
  const view = new DataView(pngBytes.buffer, pngBytes.byteOffset, pngBytes.byteLength);
  let offset = 8;

  while (offset + 12 <= pngBytes.length) {
    const length = view.getUint32(offset, false);
    const totalChunkBytes = 12 + length;
    if (offset + totalChunkBytes > pngBytes.length) return null;

    const type = readChunkType(pngBytes, offset + 4);
    if (type === "iTXt") {
      const expectedCrc = view.getUint32(offset + 8 + length, false);
      const actualCrc = crc32(pngBytes, offset + 4, 4 + length);
      if (expectedCrc === actualCrc) {
        const parsed = parseITxtPayload(pngBytes.subarray(offset + 8, offset + 8 + length));
        if (parsed?.keyword === RECIPE_KEYWORD) {
          return parseRecipeJson(parsed.text);
        }
      }
    }

    offset += totalChunkBytes;
    if (type === "IEND") break;
  }

  return null;
}

export function parseRecipeJson(jsonText: string): StudioRecipe | null {
  try {
    const raw = JSON.parse(jsonText) as Partial<StudioRecipe>;
    const validVersion = raw && (raw.version === 1 || raw.schema === "lightfield.grade.v1");
    if (!validVersion || !raw.grade || !Array.isArray(raw.layers)) {
      return null;
    }
    return {
      ...raw,
      version: 1,
      savedAt: raw.savedAt ?? new Date().toISOString(),
      credit: raw.credit ?? { enabled: true, title: "", subtitle: "", dataCredit: "", processor: "Processed in Lightfield" },
    } as StudioRecipe;
  } catch {
    return null;
  }
}
