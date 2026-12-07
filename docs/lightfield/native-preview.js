import { nativeStripDrawer } from "./native-render.js?v=native-view-2";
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

export function mountNativePreview(stage, canvas, status) {
  let current;
  let cropView;
  let scheduled;
  const wrap = canvas.parentElement;

  function visibleRows(frame) {
    const viewport = stage.getBoundingClientRect();
    const image = canvas.getBoundingClientRect();
    const x0 = (viewport.left + stage.clientLeft - image.left) * canvas.width / image.width;
    const y0 = (viewport.top + stage.clientTop - image.top) * canvas.height / image.height;
    const x1 = x0 + stage.clientWidth * canvas.width / image.width;
    const y1 = y0 + stage.clientHeight * canvas.height / image.height;
    const [start, stop] = [[y0, y1], [frame.height - x1, frame.height - x0],
      [frame.height - y1, frame.height - y0], [x0, x1]][frame.turns];
    const rows = [];
    for (let row = Math.max(0, Math.floor(start / frame.stripRows) * frame.stripRows);
      row < Math.min(frame.height, stop); row += frame.stripRows) rows.push(row);
    return rows;
  }

  function paintCrop() {
    if (!cropView) return;
    const { width, height, turns, mirrored, raster, magnetic, settings, selected } = cropView;
    const dpr = Math.min(window.devicePixelRatio || 1, 2);
    const odd = turns % 2 === 1;
    const fullW = odd ? height : width;
    const fullH = odd ? width : height;

    // Virtual full native scroll space in CSS px (1 native pixel = 1 device pixel)
    const cssFullW = Math.max(stage.clientWidth, Math.round(fullW / dpr));
    const cssFullH = Math.max(stage.clientHeight, Math.round(fullH / dpr));
    wrap.style.width = cssFullW + "px";
    wrap.style.height = cssFullH + "px";

    const viewCssW = Math.max(1, stage.clientWidth);
    const viewCssH = Math.max(1, stage.clientHeight);
    const viewPxW = Math.max(1, Math.round(viewCssW * dpr));
    const viewPxH = Math.max(1, Math.round(viewCssH * dpr));

    if (canvas.width !== viewPxW || canvas.height !== viewPxH) {
      canvas.width = viewPxW;
      canvas.height = viewPxH;
    }
    canvas.style.width = viewCssW + "px";
    canvas.style.height = viewCssH + "px";

    // Current viewport top-left in native pixel coordinates
    const maxScrollX = Math.max(0, cssFullW - viewCssW);
    const maxScrollY = Math.max(0, cssFullH - viewCssH);
    const sx = Math.min(stage.scrollLeft, maxScrollX);
    const sy = Math.min(stage.scrollTop, maxScrollY);
    const cropX = sx * dpr;
    const cropY = sy * dpr;

    const ctx = canvas.getContext("2d");
    ctx.setTransform(1, 0, 0, 1, 0, 0);
    ctx.clearRect(0, 0, viewPxW, viewPxH);
    ctx.imageSmoothingEnabled = true;
    ctx.imageSmoothingQuality = "high";

    // Transform so native full-image coordinates map 1:1 to viewport pixels at (-cropX, -cropY)
    ctx.save();
    ctx.translate(fullW / 2 - cropX, fullH / 2 - cropY);
    ctx.rotate(turns * Math.PI / 2);
    if (mirrored) ctx.scale(-1, 1);
    ctx.translate(-width / 2, -height / 2);

    // 1. Draw the graded raster layer scaled smoothly into the 1:1 native frame
    ctx.drawImage(raster, 0, 0, width, height);

    // 2. Render vector magnetism directly at true 1:1 native resolution (razor-sharp 8K filaments!)
    if (magnetic && selected < 0) {
      drawMagnetism(ctx, magnetic, settings, width, height);
    }
    ctx.restore();

    const cx = Math.round(cropX + viewPxW / 2);
    const cy = Math.round(cropY + viewPxH / 2);
    const label = magnetic
      ? `100% native crop (${fullW.toLocaleString()} × ${fullH.toLocaleString()} · vectors 1:1 native · center ${cx}, ${cy}) · Drag to pan`
      : `100% detail crop (${fullW.toLocaleString()} × ${fullH.toLocaleString()} · center ${cx}, ${cy}) · Drag to pan`;
    status.textContent = label;
  }

  async function paintVisible(view) {
    if (!view || view.painting || view.failed) return;
    view.painting = true;
    try {
      while (current === view) {
        const frame = view.frame;
        const rows = visibleRows(frame).filter(row => !view.drawn.has(row)).slice(0, 3);
        if (!rows.length) {
          if (frame.magnetic && frame.selected < 0 && !view.magneticDrawn) {
            const ctx = canvas.getContext("2d");
            ctx.save();
            ctx.translate(canvas.width / 2, canvas.height / 2);
            ctx.rotate(frame.turns * Math.PI / 2);
            if (frame.mirrored) ctx.scale(-1, 1);
            ctx.translate(-frame.width / 2, -frame.height / 2);
            drawMagnetism(ctx, frame.magnetic, frame.settings, frame.width, frame.height);
            ctx.restore();
            view.magneticDrawn = true;
          }
          status.textContent = "Native export pixels · 100%";
          break;
        }
        status.textContent = "Loading native pixels…";
        const strips = await Promise.all(rows.map(async row => {
          const count = Math.min(frame.stripRows, frame.height - row);
          return { row, count, out: await frame.render(row, count) };
        }));
        if (current !== view) return;
        for (const { row, count, out } of strips) {
          view.draw(row, count, out);
          view.drawn.add(row);
        }
        view.magneticDrawn = false;
        await new Promise(resolve => requestAnimationFrame(resolve));
      }
    } catch (error) {
      if (current === view) {
        view.failed = true;
        status.textContent = "Native view failed. " + error.message + " Select 100% to retry.";
      }
    } finally {
      view.painting = false;
    }
  }

  function schedule() {
    if ((!current && !cropView) || scheduled) return;
    scheduled = requestAnimationFrame(() => {
      scheduled = undefined;
      if (cropView) paintCrop();
      else if (current) paintVisible(current);
    });
  }

  stage.addEventListener("scroll", schedule, { passive: true });
  new ResizeObserver(schedule).observe(stage);

  return {
    show(frame) {
      cropView = undefined;
      stage.classList.remove("crop-view");
      wrap.style.width = wrap.style.height = "";
      const center = !current || current.frame.turns % 2 !== frame.turns % 2;
      current = { frame, draw: nativeStripDrawer(canvas, frame), drawn: new Set(), magneticDrawn: false };
      canvas.style.width = canvas.width / window.devicePixelRatio + "px";
      canvas.style.height = canvas.height / window.devicePixelRatio + "px";
      stage.classList.add("native-view");
      status.hidden = false;
      status.textContent = "Loading native pixels…";
      if (center) stage.scrollTo(Math.max(0, (canvas.clientWidth - stage.clientWidth) / 2),
        Math.max(0, (canvas.clientHeight - stage.clientHeight) / 2));
      schedule();
    },
    showCrop(spec) {
      current = undefined;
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
        const cssFullW = Math.round((odd ? spec.height : spec.width) / dpr);
        const cssFullH = Math.round((odd ? spec.width : spec.height) / dpr);
        stage.scrollTo(
          Math.max(0, (cssFullW - stage.clientWidth) / 2),
          Math.max(0, (cssFullH - stage.clientHeight) / 2)
        );
        paintCrop();
      }
    },
    hide() {
      if (!current && !cropView) return;
      current = undefined;
      cropView = undefined;
      stage.classList.remove("native-view", "crop-view");
      wrap.style.width = wrap.style.height = "";
      status.hidden = true;
      canvas.width = canvas.height = 1;
    },
  };
}
