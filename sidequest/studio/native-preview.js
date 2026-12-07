import { nativeStripDrawer } from "./native-render.js?v=native-view-2";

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
  let scheduled;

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

  async function paintVisible(view) {
    if (!view || view.painting || view.failed) return;
    view.painting = true;
    try {
      while (current === view) {
        const frame = view.frame;
        const rows = visibleRows(frame).filter(row => !view.drawn.has(row)).slice(0, 3);
        if (!rows.length) {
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
    if (!current || scheduled) return;
    scheduled = requestAnimationFrame(() => {
      scheduled = undefined;
      paintVisible(current);
    });
  }

  stage.addEventListener("scroll", schedule, { passive: true });
  new ResizeObserver(schedule).observe(stage);

  return {
    show(frame) {
      const center = !current || current.frame.turns % 2 !== frame.turns % 2;
      current = { frame, draw: nativeStripDrawer(canvas, frame), drawn: new Set() };
      canvas.style.width = canvas.width / window.devicePixelRatio + "px";
      canvas.style.height = canvas.height / window.devicePixelRatio + "px";
      stage.classList.add("native-view");
      status.hidden = false;
      status.textContent = "Loading native pixels…";
      if (center) stage.scrollTo(Math.max(0, (canvas.clientWidth - stage.clientWidth) / 2),
        Math.max(0, (canvas.clientHeight - stage.clientHeight) / 2));
      schedule();
    },
    hide() {
      if (!current) return;
      current = undefined;
      stage.classList.remove("native-view");
      status.hidden = true;
      canvas.width = canvas.height = 1;
    },
  };
}
