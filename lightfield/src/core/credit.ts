import type { CreditConfig, LayerState } from "./types";

export function buildAutoCredit(layers: LayerState[]): CreditConfig {
  const first = layers[0];
  const title = first?.plane.metadata.object || "Untitled Observation";
  const telescopes = [...new Set(layers.map((l) => l.plane.metadata.telescope || l.plane.metadata.instrument).filter(Boolean))];
  const filters = [...new Set(layers.map((l) => l.plane.metadata.filter).filter(Boolean))];
  const dataCredit =
    telescopes.length > 0
      ? `Data: ${telescopes.join(", ")}${filters.length ? ` (${filters.join(" · ")})` : ""}`
      : "Public FITS Archive Data";

  return {
    enabled: true,
    title,
    subtitle: first?.plane.wcs
      ? `TAN WCS · ${first.plane.wcs.pixelScaleArcsec.toFixed(2)}″/px`
      : `${first?.plane.width ?? 0} × ${first?.plane.height ?? 0} px`,
    dataCredit,
    processor: "Processed in Lightfield",
  };
}

export function buildAttributionText(credit: CreditConfig, layers: LayerState[]): string {
  const alignedCount = layers.filter((l) => l.alignment.status === "wcs-aligned").length;
  const parts = [
    credit.title,
    credit.subtitle,
    credit.dataCredit,
    alignedCount > 0 ? `WCS-aligned layers: ${alignedCount}` : "",
    credit.processor,
  ].filter(Boolean);
  return parts.join(" · ");
}

/**
 * Draw a clean observatory-style credit bar along the bottom edge of an exported canvas.
 */
export function drawCreditBar(
  ctx: CanvasRenderingContext2D,
  width: number,
  height: number,
  credit: CreditConfig
): void {
  if (!credit.enabled) return;
  const barH = Math.max(44, Math.round(height * 0.068));
  const padX = Math.max(18, Math.round(width * 0.024));

  const grad = ctx.createLinearGradient(0, height - barH * 1.4, 0, height);
  grad.addColorStop(0, "rgba(6, 9, 14, 0)");
  grad.addColorStop(0.45, "rgba(6, 9, 14, 0.72)");
  grad.addColorStop(1, "rgba(6, 9, 14, 0.92)");
  ctx.fillStyle = grad;
  ctx.fillRect(0, height - barH * 1.4, width, barH * 1.4);

  const titleSize = Math.max(13, Math.round(barH * 0.34));
  const metaSize = Math.max(10, Math.round(barH * 0.23));

  ctx.textBaseline = "bottom";
  ctx.textAlign = "left";
  ctx.fillStyle = "#f2f0eb";
  ctx.font = `600 ${titleSize}px -apple-system, BlinkMacSystemFont, "Segoe UI", sans-serif`;
  ctx.fillText(credit.title, padX, height - Math.round(barH * 0.42));

  ctx.fillStyle = "#9aa7b8";
  ctx.font = `400 ${metaSize}px ui-monospace, SFMono-Regular, Menlo, monospace`;
  ctx.fillText(credit.subtitle, padX, height - Math.round(barH * 0.14));

  ctx.textAlign = "right";
  ctx.fillStyle = "#cbd5e1";
  ctx.font = `500 ${metaSize}px -apple-system, BlinkMacSystemFont, "Segoe UI", sans-serif`;
  ctx.fillText(credit.dataCredit, width - padX, height - Math.round(barH * 0.42));

  ctx.fillStyle = "#8a98ab";
  ctx.font = `400 ${metaSize}px ui-monospace, SFMono-Regular, Menlo, monospace`;
  ctx.fillText(credit.processor, width - padX, height - Math.round(barH * 0.14));
}
