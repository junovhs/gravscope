export function stamp(mask, before, coverage, width, height, x, y, radius, hardness, opacity, restore) {
  const left = Math.max(0, Math.ceil(x - radius));
  const right = Math.min(width - 1, Math.floor(x + radius));
  const top = Math.max(0, Math.ceil(y - radius));
  const bottom = Math.min(height - 1, Math.floor(y + radius));
  const core = radius * hardness;
  for (let row = top; row <= bottom; row++) {
    for (let col = left; col <= right; col++) {
      const distance = Math.hypot(col - x, row - y);
      if (distance > radius) continue;
      const fade = distance <= core ? 1 : (radius - distance) / (radius - core);
      const weight = Math.round(255 * opacity * fade * fade * (3 - 2 * fade));
      const index = row * width + col;
      if (weight <= coverage[index]) continue;
      coverage[index] = weight;
      const goal = restore ? 0 : 255;
      mask[index] = Math.round(before[index] + (goal - before[index]) * weight / 255);
    }
  }
}

// Align preview-mask pixel centers with the full-size export grid.
export function exportMasks(layers, previewW, previewH, width, height, row, count) {
  const scaleX = previewW / width;
  const scaleY = previewH / height;
  return layers.map((layer) => {
    if (!layer.pixels) return layer;
    const pixels = new Uint8Array(width * count);
    const source = layer.pixels;
    for (let y = 0; y < count; y++) {
      const sy = Math.max(0, Math.min(previewH - 1, (row + y + 0.5) * scaleY - 0.5));
      const y0 = Math.floor(sy);
      const y1 = Math.min(y0 + 1, previewH - 1);
      const fy = sy - y0;
      for (let x = 0; x < width; x++) {
        const sx = Math.max(0, Math.min(previewW - 1, (x + 0.5) * scaleX - 0.5));
        const x0 = Math.floor(sx);
        const x1 = Math.min(x0 + 1, previewW - 1);
        const fx = sx - x0;
        const top = source[y0 * previewW + x0] * (1 - fx) + source[y0 * previewW + x1] * fx;
        const bottom = source[y1 * previewW + x0] * (1 - fx) + source[y1 * previewW + x1] * fx;
        pixels[y * width + x] = Math.round(top * (1 - fy) + bottom * fy);
      }
    }
    return { ...layer, pixels };
  });
}

let database;
async function layerStore(mode, apply) {
  database ??= new Promise((resolve, reject) => {
    const open = indexedDB.open("lightfield-layer-masks", 1);
    open.onupgradeneeded = () => open.result.createObjectStore("layers");
    open.onerror = () => reject(open.error);
    open.onsuccess = () => resolve(open.result);
  });
  const db = await database;
  return new Promise((resolve, reject) => {
    const transaction = db.transaction("layers", mode);
    const request = apply(transaction.objectStore("layers"));
    transaction.oncomplete = () => resolve(request.result);
    transaction.onabort = () => reject(transaction.error);
    transaction.onerror = () => reject(transaction.error);
  });
}

export const loadLayers = (key) => layerStore("readonly", (store) => store.get(key));
export const saveLayers = (key, layers) => layerStore("readwrite", (store) => store.put(layers, key));

// The former mask-only records keep their original keys for migration.
export const loadEditHistory = (key) => loadLayers("history-v1:" + key);
export const saveEditHistory = (key, history) => saveLayers("history-v1:" + key, history);
