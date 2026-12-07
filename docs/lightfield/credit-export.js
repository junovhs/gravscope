import { creditLines, signatureGeometry, signatureSVG } from "./credit.js?v=credit-1";
import { embedCredit } from "./credit-metadata.js?v=credit-1";

export const rasterFormats = {
  "image/png": { label: "PNG", extension: "png" },
  "image/jpeg": { label: "JPEG", extension: "jpg" },
  "image/webp": { label: "WebP", extension: "webp" },
};

export function signatureSource(svg) {
  return "data:image/svg+xml;charset=utf-8," + encodeURIComponent(svg);
}

export async function drawSignature(context, frame, scale = 1) {
  const picture = new Image();
  picture.src = signatureSource(signatureSVG(frame, { strip: true }));
  await picture.decode();
  context.drawImage(picture, 0, 0, frame.width * scale, frame.height * scale);
}

export async function creditRaster(source, { credit, includeCredit, rasterFormat }, original) {
  const creditText = credit ? creditLines(credit, true).join("\n") : "";
  const sign = includeCredit && credit;
  if (!sign && original?.type === rasterFormat) return embedCredit(original, creditText);

  let canvas = source;
  if (sign || !(source instanceof HTMLCanvasElement)) {
    const frame = sign ? signatureGeometry(credit, source.width, source.height) : null;
    canvas = document.createElement("canvas");
    canvas.width = source.width;
    canvas.height = frame?.height ?? source.height;
    const context = canvas.getContext("2d");
    if (!context) throw new Error("Could not allocate the image canvas.");
    context.drawImage(source, 0, 0);
    if (frame) await drawSignature(context, frame);
  }
  const blob = await new Promise(resolve => canvas.toBlob(resolve, rasterFormat, .95));
  if (!blob || blob.type !== rasterFormat) throw new Error("The browser could not encode " + rasterFormats[rasterFormat].label + ".");
  return embedCredit(blob, creditText);
}
