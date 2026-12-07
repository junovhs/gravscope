// Use the same compositing and mask alignment as Lightfield's browser export.
import fs from "node:fs";
import path from "node:path";

import { hybridChannels, makeHybridGrade, paintHybrid } from "./hybrid.js";
import { exportMasks } from "./masks.js";
const [configPath, target, w, h, rows] = process.argv.slice(2);
const config = JSON.parse(fs.readFileSync(configPath, "utf8"));
const width = Number(w), height = Number(h), chunkSize = Number(rows);
const [maskW, maskH] = config.maskSize;
const layers = config.layers.map(({ mask, ...layer }) => {
  const pixels = mask ? Buffer.from(mask, "base64") : null;
  if (pixels && pixels.length !== maskW * maskH) throw new Error("Unexpected layer mask size.");
  return { ...layer, pixels };
});
const grade = makeHybridGrade(config.settings, layers, config.layerOrder);
const fd = fs.openSync(path.resolve(target), "w");
try {
  for (let y = 0; y < height; y += chunkSize) {
    const count = Math.min(chunkSize, height - y);
    const input = Buffer.alloc(count * width * hybridChannels * 4);
    for (let bytes = 0; bytes < input.length;) {
      const n = fs.readSync(0, input, bytes, input.length - bytes);
      if (!n) throw new Error("Native image stream ended early.");
      bytes += n;
    }
    const data = new Float32Array(input.buffer, input.byteOffset, input.length / 4);
    const output = new Uint8ClampedArray(width * count * 4);
    const stripGrade = { ...grade, layers: exportMasks(layers, maskW, maskH, width, height, y, count) };
    for (let i = 0, j = 0; j < output.length; i += hybridChannels, j += 4) {
      paintHybrid(output, j, data, i, stripGrade, -1);
    }
    fs.writeFileSync(fd, output);
    if (y % (chunkSize * 16) === 0) process.stderr.write(`Rendered ${y + count}/${height} native rows\n`);
  }
} finally {
  fs.closeSync(fd);
}
