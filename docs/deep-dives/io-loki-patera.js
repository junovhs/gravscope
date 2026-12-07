/* Io · Loki Patera: zoomable layered viewer (JunoCam visible, JIRAM heat, final render, swath, callouts). */
(() => {
  "use strict";
  const root = document.getElementById("iov");
  if (!root) return;
  const N = 1600;                       // grid pixels (2.5 km each)
  const KM = 2.5;
  const GRID = { lat0: 9.86770402011411, lonw0: 334.67902107105135, R: 1821.5, sunLat: 3.0661433026887024, sunLonW: 239.42744418254276 };
  const A = "assets/io-loki-patera/";
  const $ = (s) => root.querySelector(s);
  const stage = $(".iov-stage"), world = $(".iov-world");
  const L = { base: $(".iov-base"), heat: $(".iov-heat"), swath: $(".iov-swath"), swipe: $(".iov-swipe-top"), swipeImg: $(".iov-swipe-top img") };
  const marks = $(".iov-marks"), readout = $(".iov-readout"), scaleEl = $(".iov-scale");
  const ctl = {
    base: $("#iov-base"), baseOp: $("#iov-base-op"), heat: $("#iov-heat"), heatOp: $("#iov-heat-op"),
    swath: $("#iov-swath"), labels: $("#iov-labels"),
  };
  const legend = $(".iov-legend"), card = $(".iov-card");
  const handle = $(".iov-handle"), swipeLabels = $(".iov-swipe-labels");

  const SRC = { final: A + "fused.webp", visible: A + "visible.webp", none: "" };
  const HEAT = { magma: A + "thermal.webp", linear: A + "thermal-linear.webp", off: "" };
  const PRESETS = {
    fused: { base: "final", baseOp: 100, heat: "off", heatOp: 100, swath: false, note: "Final render: JunoCam colour with JIRAM's heat glowing through." },
    visible: { base: "visible", baseOp: 100, heat: "off", heatOp: 100, swath: false, note: "JunoCam alone: sunlight on the right, Jupiter-shine on the left." },
    heat: { base: "visible", baseOp: 14, heat: "magma", heatOp: 100, swath: true, note: "JIRAM alone at 4.78 µm, with the surface ghosted for context." },
    raw: { base: "none", baseOp: 100, heat: "linear", heatOp: 100, swath: true, note: "Raw JIRAM radiance on a linear scale: only the hottest lava shows." },
    swipe: { base: "visible", baseOp: 100, heat: "off", heatOp: 100, swath: false, swipe: true, note: "Drag the handle to compare JunoCam alone with the fused render." },
  };

  // ---------- state ----------
  let s = 1, tx = 0, ty = 0, W = stage.clientWidth;
  let syncZoom = null;
  let swipeX = 0.5, mode = "fused";

  function apply() {
    world.style.transform = `translate(${tx}px, ${ty}px) scale(${s})`;
    marks.style.setProperty("--u", (N / (W * s)).toFixed(4));
    marks.classList.toggle("compact", W * s < 700);
    const km = niceKm(140 * N * KM / (W * s));
    scaleEl.querySelector("span").textContent = km >= 1000 ? (km / 1000) + ",000 km" : km + " km";
    scaleEl.querySelector("i").style.width = (km / KM * W * s / N).toFixed(1) + "px";
    if (L.swipe.hidden === false) placeHandle();
    if (syncZoom) syncZoom();
  }
  function niceKm(v) { const p = Math.pow(10, Math.floor(Math.log10(v))); const m = v / p; return (m >= 5 ? 5 : m >= 2 ? 2 : 1) * p; }
  function clamp() {
    s = Math.min(16, Math.max(1, s));
    tx = Math.min(0, Math.max(W - W * s, tx));
    ty = Math.min(0, Math.max(W - W * s, ty));
  }
  function zoomAt(f, cx, cy) {
    const ns = Math.min(16, Math.max(1, s * f));
    tx = cx - (cx - tx) * ns / s; ty = cy - (cy - ty) * ns / s; s = ns; clamp(); apply();
  }
  function flyTo(gx, gy, zoom) {
    world.classList.add("fly");
    s = zoom; tx = W / 2 - gx / N * W * s; ty = W / 2 - gy / N * W * s; clamp(); apply();
    clearTimeout(flyTo.t); flyTo.t = setTimeout(() => world.classList.remove("fly"), 900);
  }

  // ---------- layers ----------
  function setSrc(img, src) { if (!src) { img.hidden = true; return; } img.hidden = false; if (img.getAttribute("src") !== src) img.src = src; }
  function render() {
    setSrc(L.base, SRC[ctl.base.value]);
    L.base.style.opacity = ctl.baseOp.value / 100;
    setSrc(L.heat, HEAT[ctl.heat.value]);
    L.heat.style.opacity = ctl.heatOp.value / 100;
    L.heat.style.mixBlendMode = ctl.base.value === "none" ? "normal" : "screen";
    L.swath.hidden = !ctl.swath.checked;
    marks.style.display = ctl.labels.checked ? "" : "none";
    root.querySelector("#iov-base-op-out").textContent = ctl.baseOp.value + "%";
    root.querySelector("#iov-heat-op-out").textContent = ctl.heatOp.value + "%";
    legend.hidden = ctl.heat.value === "off";
    legend.querySelector(".bar").classList.toggle("linear", ctl.heat.value === "linear");
    legend.querySelector(".lo").textContent = ctl.heat.value === "linear" ? "0" : "0.015";
    legend.querySelector(".hi").textContent = ctl.heat.value === "linear" ? "≥1 W m⁻² sr⁻¹" : "≥1 W m⁻² sr⁻¹ (log scale)";
  }
  function setMode(m) {
    mode = m; const p = PRESETS[m];
    ctl.base.value = p.base; ctl.baseOp.value = p.baseOp; ctl.heat.value = p.heat; ctl.heatOp.value = p.heatOp; ctl.swath.checked = p.swath;
    root.querySelectorAll("[data-mode]").forEach((b) => b.setAttribute("aria-pressed", String(b.dataset.mode === m)));
    const sw = !!p.swipe;
    L.swipe.hidden = !sw; handle.hidden = !sw; swipeLabels.hidden = !sw;
    if (sw) L.swipeImg.src = SRC.final;
    $(".iov-mode-note").textContent = p.note;
    render(); apply();
  }
  function custom() {
    root.querySelectorAll("[data-mode]").forEach((b) => b.setAttribute("aria-pressed", "false"));
    $(".iov-mode-note").textContent = "Custom mix.";
    render();
  }

  // ---------- swipe ----------
  function placeHandle() {
    const x = swipeX * W;                               // handle in stage px
    handle.style.left = x + "px";
    // clip the top layer in world coordinates so it stays fixed to the screen split while zoomed
    const wx = (x - tx) / s;
    L.swipe.style.clipPath = `inset(0 0 0 ${Math.max(0, Math.min(W, wx))}px)`;
    handle.setAttribute("aria-valuenow", Math.round(swipeX * 100));
  }
  function dragHandle(e) {
    const r = stage.getBoundingClientRect();
    swipeX = Math.min(1, Math.max(0, (e.clientX - r.left) / r.width)); placeHandle();
  }
  handle.addEventListener("pointerdown", (e) => {
    e.stopPropagation(); handle.setPointerCapture(e.pointerId);
    const mv = (ev) => dragHandle(ev);
    const up = () => { handle.removeEventListener("pointermove", mv); handle.removeEventListener("pointerup", up); };
    handle.addEventListener("pointermove", mv); handle.addEventListener("pointerup", up);
  });
  handle.addEventListener("keydown", (e) => {
    if (e.key === "ArrowLeft" || e.key === "ArrowRight") { swipeX = Math.min(1, Math.max(0, swipeX + (e.key === "ArrowLeft" ? -0.04 : 0.04))); placeHandle(); e.preventDefault(); e.stopPropagation(); }
  });

  // ---------- pan / zoom ----------
  const ptrs = new Map(); let pinch = null, moved = false, down = null;
  stage.addEventListener("pointerdown", (e) => {
    if (e.target.closest("button, .iov-handle")) return;
    stage.setPointerCapture(e.pointerId); ptrs.set(e.pointerId, { x: e.clientX, y: e.clientY });
    moved = false; down = { x: e.clientX, y: e.clientY };
    if (ptrs.size === 2) { const [a, b] = [...ptrs.values()]; pinch = { d: Math.hypot(a.x - b.x, a.y - b.y), s }; }
    stage.classList.add("dragging");
  });
  stage.addEventListener("pointermove", (e) => {
    hover(e);
    if (!ptrs.has(e.pointerId)) return;
    const prev = ptrs.get(e.pointerId); ptrs.set(e.pointerId, { x: e.clientX, y: e.clientY });
    if (Math.hypot(e.clientX - down.x, e.clientY - down.y) > 4) moved = true;
    const r = stage.getBoundingClientRect();
    if (ptrs.size === 2 && pinch) {
      const [a, b] = [...ptrs.values()]; const d = Math.hypot(a.x - b.x, a.y - b.y);
      zoomAt((pinch.s * d / pinch.d) / s, (a.x + b.x) / 2 - r.left, (a.y + b.y) / 2 - r.top);
    } else if (ptrs.size === 1) { tx += e.clientX - prev.x; ty += e.clientY - prev.y; clamp(); apply(); }
  });
  const end = (e) => { ptrs.delete(e.pointerId); if (ptrs.size < 2) pinch = null; if (!ptrs.size) stage.classList.remove("dragging"); };
  stage.addEventListener("pointerup", (e) => {
    end(e);
    if (!moved) { const m = e.target.closest && e.target.closest(".iov-mark"); if (m) select(+m.dataset.i, true); }
  });
  stage.addEventListener("pointercancel", end);
  stage.addEventListener("pointerleave", () => { readout.innerHTML = readout.dataset.idle; });
  // No wheel handler: the mouse wheel scrolls the page. Zoom with the buttons, pinch or double-click.
  stage.addEventListener("dblclick", (e) => { const r = stage.getBoundingClientRect(); world.classList.add("fly"); zoomAt(2.2, e.clientX - r.left, e.clientY - r.top); setTimeout(() => world.classList.remove("fly"), 900); });
  stage.addEventListener("keydown", (e) => {
    const k = e.key, st = 60;
    if (k === "+" || k === "=") zoomAt(1.4, W / 2, W / 2);
    else if (k === "-" || k === "_") zoomAt(1 / 1.4, W / 2, W / 2);
    else if (k === "0") flyTo(N / 2, N / 2, 1);
    else if (k === "ArrowLeft") { tx += st; clamp(); apply(); }
    else if (k === "ArrowRight") { tx -= st; clamp(); apply(); }
    else if (k === "ArrowUp") { ty += st; clamp(); apply(); }
    else if (k === "ArrowDown") { ty -= st; clamp(); apply(); }
    else return;
    e.preventDefault();
  });
  root.querySelectorAll("[data-zoom]").forEach((b) => b.addEventListener("click", () => {
    world.classList.add("fly"); setTimeout(() => world.classList.remove("fly"), 900);
    if (b.dataset.zoom === "home") { s = 1; tx = ty = 0; apply(); select(-1); } else zoomAt(b.dataset.zoom === "in" ? 1.6 : 1 / 1.6, W / 2, W / 2);
  }));

  // ---------- on-image zoom bar: badge, slider, readout (same look as the deep-zoom stories) ----------
  const badge = document.createElement("div");
  badge.className = "vz-badge";
  badge.innerHTML = "<b>Zoomable globe</b><span>2.5 km per pixel · up to 16×</span><em>Drag to pan · use + / − or the slider to zoom in</em>";
  const bar = document.createElement("div");
  bar.className = "vz";
  bar.setAttribute("role", "group"); bar.setAttribute("aria-label", "Zoom");
  bar.innerHTML = '<button type="button" class="vz-btn" data-zoom="out" aria-label="Zoom out">−</button><input class="vz-range" type="range" min="0" max="1000" value="0" aria-label="Zoom level"><button type="button" class="vz-btn" data-zoom="in" aria-label="Zoom in">+</button><output class="vz-read">1×</output><button type="button" class="vz-btn vz-fit" data-zoom="home" aria-label="Show the whole disc">⤢</button>';
  stage.append(badge, bar);
  const zr = bar.querySelector(".vz-range"), zread = bar.querySelector(".vz-read");
  let zDrag = false;
  zr.addEventListener("pointerdown", (e) => e.stopPropagation());
  bar.addEventListener("pointerdown", (e) => e.stopPropagation());
  zr.addEventListener("input", () => { zDrag = true; zoomAt(Math.pow(16, zr.value / 1000) / s, W / 2, W / 2); });
  zr.addEventListener("change", () => { zDrag = false; });
  syncZoom = () => {
    if (!zDrag) zr.value = String(Math.round(1000 * Math.log(s) / Math.log(16)));
    zr.style.setProperty("--p", (zr.value / 10) + "%");
    zread.textContent = (s < 10 ? s.toFixed(1) : Math.round(s)) + "× · " + (KM * N / (W * s)).toFixed(1) + " km/px";
    if (s > 1.05) root.classList.add("vz-engaged");
  };
  syncZoom();
  bar.querySelectorAll("[data-zoom]").forEach((b) => b.addEventListener("click", () => {
    world.classList.add("fly"); setTimeout(() => world.classList.remove("fly"), 900);
    if (b.dataset.zoom === "home") { s = 1; tx = ty = 0; apply(); select(-1); } else zoomAt(b.dataset.zoom === "in" ? 1.6 : 1 / 1.6, W / 2, W / 2);
  }));

  // ---------- hover readout: latitude/longitude, lighting, JIRAM radiance ----------
  let rad = null;
  const radImg = new Image();
  radImg.onload = () => {
    const c = document.createElement("canvas"); c.width = c.height = N;
    const g = c.getContext("2d", { willReadFrequently: true }); g.drawImage(radImg, 0, 0);
    try { rad = g.getImageData(0, 0, N, N).data; } catch (_) { rad = null; }
  };
  radImg.src = A + "radiance.png";
  const d2r = Math.PI / 180;
  function lonlat(gx, gy) {
    const X = (gx - 800) * KM, Y = (800 - gy) * KM, rho = Math.hypot(X, Y);
    if (rho >= GRID.R) return null;
    const c = Math.asin(rho / GRID.R), p0 = GRID.lat0 * d2r;
    const lat = rho ? Math.asin(Math.cos(c) * Math.sin(p0) + Y * Math.sin(c) * Math.cos(p0) / rho) : p0;
    const lonE = Math.atan2(X * Math.sin(c), rho * Math.cos(c) * Math.cos(p0) - Y * Math.sin(c) * Math.sin(p0));
    let lonw = (GRID.lonw0 - lonE / d2r) % 360; if (lonw < 0) lonw += 360;
    return { lat: lat / d2r, lonw };
  }
  function hover(e) {
    const r = stage.getBoundingClientRect();
    const gx = ((e.clientX - r.left - tx) / s) * N / r.width, gy = ((e.clientY - r.top - ty) / s) * N / r.height;
    const p = lonlat(gx, gy);
    if (!p) { readout.innerHTML = "Off the disc · space"; return; }
    const la = p.lat * d2r, lw = p.lonw * d2r, sl = GRID.sunLat * d2r, sw = GRID.sunLonW * d2r;
    const mu = Math.sin(la) * Math.sin(sl) + Math.cos(la) * Math.cos(sl) * Math.cos(lw - sw);
    const sunAlt = Math.asin(Math.max(-1, Math.min(1, mu))) / d2r;
    const light = sunAlt > 0 ? `Sun ${sunAlt.toFixed(0)}° up` : `Night (Sun ${(-sunAlt).toFixed(0)}° below)`;
    let heat = "No JIRAM data here";
    if (rad) {
      const i = (Math.floor(gy) * N + Math.floor(gx)) * 4;
      if (rad[i + 2] > 128) {
        const v = ((rad[i] << 8) | rad[i + 1]) / 65535 * 3.1 - 2.5, w = Math.pow(10, v);
        heat = w < 0.004 ? "JIRAM: cool (&lt;0.004 W m⁻² sr⁻¹)" : `JIRAM: <b>${w < 0.1 ? w.toFixed(3) : w.toFixed(2)}</b> W m⁻² sr⁻¹`;
      }
    }
    const ns = p.lat >= 0 ? "N" : "S";
    readout.innerHTML = `${Math.abs(p.lat).toFixed(1)}°${ns} ${p.lonw.toFixed(1)}°W · ${light}<br>${heat}`;
  }

  // ---------- callouts ----------
  const tour = JSON.parse(document.getElementById("iov-tour-data").textContent);
  const tourList = $(".iov-tour");
  const NS = "http://www.w3.org/2000/svg";
  tour.forEach((t, i) => {
    if (!t.nomark) {
    const g = document.createElementNS(NS, "g"); g.setAttribute("class", "iov-mark"); g.dataset.i = i;
    g.setAttribute("role", "button"); g.setAttribute("aria-label", t.title);
    const r = t.r || 18;
    for (const cls of ["halo", ""]) { const c = document.createElementNS(NS, "circle"); c.setAttribute("cx", t.x); c.setAttribute("cy", t.y); c.setAttribute("r", r); if (cls) c.setAttribute("class", cls); g.appendChild(c); }
    const tx1 = document.createElementNS(NS, "text"); tx1.setAttribute("x", t.left ? t.x - r - 6 : t.x + r + 6); if (t.left) tx1.setAttribute("text-anchor", "end"); tx1.setAttribute("y", t.y - 2); const n1 = document.createElementNS(NS, "tspan"); n1.textContent = String(i + 1); const n2 = document.createElementNS(NS, "tspan"); n2.setAttribute("class", "name"); n2.textContent = " · " + t.short; tx1.append(n1, n2); g.appendChild(tx1);
    marks.appendChild(g);
    }
    const li = document.createElement("li"), b = document.createElement("button");
    b.type = "button"; b.setAttribute("aria-pressed", "false");
    b.innerHTML = `<b>${i + 1}</b><span>${t.short}</span><small>${t.kind}</small>`;
    b.addEventListener("click", () => select(i, true)); li.appendChild(b); tourList.appendChild(li);
  });
  let cur = -1;
  function select(i, fly) {
    cur = i;
    tourList.querySelectorAll("button").forEach((b, k) => b.setAttribute("aria-pressed", String(k === i)));
    marks.querySelectorAll(".iov-mark").forEach((m) => m.classList.toggle("active", +m.dataset.i === i));
    if (i < 0) { card.hidden = true; return; }
    const t = tour[i];
    card.hidden = false;
    card.querySelector("h3").textContent = (i + 1) + ". " + t.title;
    card.querySelector(".where").textContent = t.where;
    card.querySelector("p").textContent = t.text;
    if (t.mode && t.mode !== mode) setMode(t.mode);
    if (fly) flyTo(t.x, t.y, t.zoom);
  }
  $("[data-tour=prev]").addEventListener("click", () => select((cur - 1 + tour.length) % tour.length, true));
  $("[data-tour=next]").addEventListener("click", () => select((cur + 1) % tour.length, true));

  // ---------- wiring ----------
  root.querySelectorAll("[data-mode]").forEach((b) => b.addEventListener("click", () => setMode(b.dataset.mode)));
  [ctl.base, ctl.baseOp, ctl.heat, ctl.heatOp].forEach((c) => c.addEventListener("input", custom));
  [ctl.swath, ctl.labels].forEach((c) => c.addEventListener("change", render));
  new ResizeObserver(() => { const nw = stage.clientWidth; if (nw && nw !== W) { tx *= nw / W; ty *= nw / W; W = nw; clamp(); apply(); } }).observe(stage);
  readout.dataset.idle = readout.innerHTML;
  root.classList.add("is-live");
  root.querySelectorAll("[data-live]").forEach((el) => { el.hidden = false; });
  setMode("fused");
  // deep link: #view=heat or #spot=3
  const h = new URLSearchParams(location.hash.slice(1));
  if (PRESETS[h.get("view")]) setMode(h.get("view"));
  if (h.get("spot")) { const k = +h.get("spot") - 1; if (tour[k]) setTimeout(() => select(k, true), 300); }
  document.querySelectorAll("[data-goto]").forEach((a) => a.addEventListener("click", (e) => {
    const [m, k] = a.dataset.goto.split(":"); e.preventDefault();
    stage.scrollIntoView({ behavior: "smooth", block: "center" });
    if (m && PRESETS[m]) setMode(m);
    if (k) setTimeout(() => select(+k - 1, true), 350); else flyTo(N / 2, N / 2, 1);
  }));
})();
