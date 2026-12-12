import { drawMagnetism } from "./magnetism.js";

// Keep a bounded set of recently viewed strips for panning and grade changes.
export function cacheNativeBytes(load, limit = 16) {
  const cache = new Map();
  return path => {
    const existing = cache.get(path);
    cache.delete(path);
    const result = existing ?? load(path).catch(error => {
      if (cache.get(path) === result) cache.delete(path);
      throw error;
    });
    cache.set(path, result);
    if (cache.size > limit) cache.delete(cache.keys().next().value);
    return result;
  };
}

function viewportToSourceBounds(cropX, cropY, viewW, viewH, width, height, turns, mirrored) {
  const odd = turns % 2 === 1;
  const fullW = odd ? height : width;
  const fullH = odd ? width : height;
  const corners = [
    [cropX, cropY],
    [cropX + viewW, cropY],
    [cropX, cropY + viewH],
    [cropX + viewW, cropY + viewH],
  ];
  const rad = -turns * Math.PI / 2;
  const cos = Math.round(Math.cos(rad));
  const sin = Math.round(Math.sin(rad));
  let minX = Infinity, maxX = -Infinity, minY = Infinity, maxY = -Infinity;
  for (const [px, py] of corners) {
    const dx = px - fullW / 2;
    const dy = py - fullH / 2;
    let sx = dx * cos - dy * sin;
    let sy = dx * sin + dy * cos;
    if (mirrored) sx = -sx;
    sx += width / 2;
    sy += height / 2;
    if (sx < minX) minX = sx;
    if (sx > maxX) maxX = sx;
    if (sy < minY) minY = sy;
    if (sy > maxY) maxY = sy;
  }
  return {
    x0: Math.max(0, Math.floor(minX)),
    x1: Math.min(width, Math.ceil(maxX)),
    y0: Math.max(0, Math.floor(minY)),
    y1: Math.min(height, Math.ceil(maxY)),
  };
}

export function mountNativePreview(stage, canvas, status) {
  let cropView;
  let scheduled;
  let refineTimer;
  let generation = 0;
  const wrap = canvas.parentElement;
  const stripCanvas = document.createElement("canvas");
  const stripCtx = stripCanvas.getContext("2d");

  function viewportMetrics(spec) {
    const dpr = Math.min(window.devicePixelRatio || 1, 2);
    const odd = spec.turns % 2 === 1;
    const fullW = odd ? spec.height : spec.width;
    const fullH = odd ? spec.width : spec.height;
    const zoom = spec.zoom ?? 1;
    const cssFullW = Math.max(stage.clientWidth, Math.round(fullW * zoom / dpr));
    const cssFullH = Math.max(stage.clientHeight, Math.round(fullH * zoom / dpr));
    const viewCssW = Math.max(1, stage.clientWidth);
    const viewCssH = Math.max(1, stage.clientHeight);
    const viewPxW = Math.max(1, Math.round(viewCssW * dpr));
    const viewPxH = Math.max(1, Math.round(viewCssH * dpr));
    const maxScrollX = Math.max(0, cssFullW - viewCssW);
    const maxScrollY = Math.max(0, cssFullH - viewCssH);
    const cropX = Math.min(stage.scrollLeft, maxScrollX) * dpr / zoom;
    const cropY = Math.min(stage.scrollTop, maxScrollY) * dpr / zoom;
    return { dpr, zoom, fullW, fullH, cssFullW, cssFullH, viewCssW, viewCssH, viewPxW, viewPxH, cropX, cropY };
  }

  function paintCrop() {
    if (!cropView) return;
    const spec = cropView;
    const { width, height, turns, mirrored, raster, magnetic, settings, selected, nativeFrame } = spec;
    const m = viewportMetrics(spec);

    wrap.style.width = m.cssFullW + "px";
    wrap.style.height = m.cssFullH + "px";
    if (canvas.width !== m.viewPxW || canvas.height !== m.viewPxH) {
      canvas.width = m.viewPxW;
      canvas.height = m.viewPxH;
    }
    canvas.style.width = m.viewCssW + "px";
    canvas.style.height = m.viewCssH + "px";

    const ctx = canvas.getContext("2d");
    ctx.setTransform(1, 0, 0, 1, 0, 0);
    ctx.clearRect(0, 0, m.viewPxW, m.viewPxH);
    ctx.imageSmoothingEnabled = true;
    ctx.imageSmoothingQuality = "high";

    ctx.save();
    ctx.scale(m.zoom, m.zoom);
    ctx.translate(m.fullW / 2 - m.cropX, m.fullH / 2 - m.cropY);
    ctx.rotate(turns * Math.PI / 2);
    if (mirrored) ctx.scale(-1, 1);
    ctx.translate(-width / 2, -height / 2);
    ctx.drawImage(raster, 0, 0, width, height);
    if (magnetic && selected < 0) {
      drawMagnetism(ctx, magnetic, settings, width, height);
    }
    ctx.restore();
    spec.afterPaint?.();

    const cx = Math.round(m.cropX + m.viewPxW / m.zoom / 2);
    const cy = Math.round(m.cropY + m.viewPxH / m.zoom / 2);
    status.textContent = nativeFrame
      ? `${Math.round(m.zoom * 100)}% view (${m.fullW.toLocaleString()} × ${m.fullH.toLocaleString()} · refining native pixels…)`
      : magnetic
        ? `${Math.round(m.zoom * 100)}% crop (${m.fullW.toLocaleString()} × ${m.fullH.toLocaleString()} · vectors 1:1 · center ${cx}, ${cy}) · Drag to pan`
        : `${Math.round(m.zoom * 100)}% crop (${m.fullW.toLocaleString()} × ${m.fullH.toLocaleString()} · center ${cx}, ${cy}) · Drag to pan`;

    clearTimeout(refineTimer);
    if (nativeFrame) {
      const token = ++generation;
      refineTimer = setTimeout(() => refineNative(spec, token), 90);
    }
  }

  async function refineNative(spec, token) {
    if (!cropView || cropView !== spec || token !== generation) return;
    const { width, height, turns, mirrored, magnetic, settings, selected, nativeFrame } = spec;
    const m = viewportMetrics(spec);
    const bounds = viewportToSourceBounds(m.cropX, m.cropY, m.viewPxW / m.zoom, m.viewPxH / m.zoom, width, height, turns, mirrored);
    const span = bounds.x1 - bounds.x0;
    if (span <= 0 || bounds.y1 <= bounds.y0) return;

    const firstRow = Math.floor(bounds.y0 / nativeFrame.stripRows) * nativeFrame.stripRows;
    const rows = [];
    for (let row = firstRow; row < bounds.y1; row += nativeFrame.stripRows) rows.push(row);

    try {
      const rendered = [];
      for (const row of rows) {
        const count = Math.min(nativeFrame.stripRows, height - row);
        const out = await nativeFrame.render(row, count, bounds.x0, bounds.x1);
        if (token !== generation || cropView !== spec) return;
        rendered.push({ row, count, out });
      }
      if (token !== generation || cropView !== spec) return;

      const ctx = canvas.getContext("2d");
      ctx.setTransform(1, 0, 0, 1, 0, 0);
      ctx.save();
      ctx.scale(m.zoom, m.zoom);
      ctx.translate(m.fullW / 2 - m.cropX, m.fullH / 2 - m.cropY);
      ctx.rotate(turns * Math.PI / 2);
      if (mirrored) ctx.scale(-1, 1);
      ctx.translate(-width / 2, -height / 2);
      ctx.imageSmoothingEnabled = false;

      if (stripCanvas.width !== span) stripCanvas.width = span;
      for (const { row, count, out } of rendered) {
        if (stripCanvas.height !== count) stripCanvas.height = count;
        stripCtx.putImageData(new ImageData(out, span, count), 0, 0);
        ctx.drawImage(stripCanvas, bounds.x0, row);
      }
      if (magnetic && selected < 0) {
        drawMagnetism(ctx, magnetic, settings, width, height);
      }
      ctx.restore();
      spec.afterPaint?.();

      const cx = Math.round(m.cropX + m.viewPxW / m.zoom / 2);
      const cy = Math.round(m.cropY + m.viewPxH / m.zoom / 2);
      status.textContent = `Native pixels · ${Math.round(m.zoom * 100)}% (${m.fullW.toLocaleString()} × ${m.fullH.toLocaleString()} · center ${cx}, ${cy}) · Drag to pan`;
    } catch (error) {
      if (token === generation && cropView === spec) {
        status.textContent = "Native 1:1 refinement failed: " + error.message;
      }
    }
  }

  function schedule() {
    if (!cropView || scheduled) return;
    scheduled = requestAnimationFrame(() => {
      scheduled = undefined;
      paintCrop();
    });
  }

  stage.addEventListener("scroll", schedule, { passive: true });
  new ResizeObserver(schedule).observe(stage);

  return {
    showCrop(spec) {
      const shouldCenter = !cropView
        || cropView.width !== spec.width
        || cropView.height !== spec.height
        || cropView.turns % 2 !== spec.turns % 2;
      cropView = spec;
      stage.classList.add("native-view", "crop-view");
      status.hidden = false;
      paintCrop();
      if (shouldCenter) {
        const dpr = Math.min(window.devicePixelRatio || 1, 2);
        const odd = spec.turns % 2 === 1;
        const cssFullW = Math.round((odd ? spec.height : spec.width) * (spec.zoom ?? 1) / dpr);
        const cssFullH = Math.round((odd ? spec.width : spec.height) * (spec.zoom ?? 1) / dpr);
        stage.scrollTo(
          Math.max(0, (cssFullW - stage.clientWidth) / 2),
          Math.max(0, (cssFullH - stage.clientHeight) / 2)
        );
        paintCrop();
      }
    },
    hide() {
      if (!cropView) return;
      generation++;
      clearTimeout(refineTimer);
      cropView = undefined;
      stage.classList.remove("native-view", "crop-view");
      wrap.style.width = wrap.style.height = "";
      status.hidden = true;
      canvas.width = canvas.height = 1;
    },
  };
}
