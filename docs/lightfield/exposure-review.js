import { makeGrade } from "./render.js?v=native-view-2";

const filters = ["F850LP", "F606W", "F435W"];
const defaults = () => ({ ev: 0, sky: 0, weight: 100, repair: true, approved: false, marks: [] });
const baseGrade = makeGrade({
  exposure: 10, sky: 0, detail: 0, midtones: -16, contrast: 0, highlights: 0,
  color: 140, warmth: 0, tint: 0, red: 0, green: 0, blue: 0,
}, .0004);
const toneInverse = Float32Array.from({ length: 8193 }, (_, x) => {
  const value = x / 8192 * 255;
  let lo = 0, hi = baseGrade.table.length - 1;
  while (lo < hi) {
    const mid = (lo + hi) >> 1;
    if (baseGrade.table[mid] < value) lo = mid + 1;
    else hi = mid;
  }
  return lo / 16384;
});

function element(tag, text, properties = {}) {
  const node = document.createElement(tag);
  if (text) node.textContent = text;
  Object.assign(node, properties);
  return node;
}

function clamp(value, min, max, fallback) {
  return Number.isFinite(value) ? Math.max(min, Math.min(max, value)) : fallback;
}

function normalize(value) {
  return {
    ev: clamp(value?.ev, -3, 3, 0), sky: clamp(value?.sky, -5, 5, 0),
    weight: clamp(value?.weight, 0, 200, 100), repair: value?.repair !== false,
    approved: value?.approved === true,
    marks: Array.isArray(value?.marks) ? value.marks.filter(point => Array.isArray(point) &&
      point.length === 2 && point.every(Number.isInteger)).slice(0, 256) : [],
  };
}

export function mountExposureReview({ host, project, sources, width, height, onFrame, onCommit }) {
  const size = width * height;
  const cache = new Map();
  const byFilter = filters.map(filter => sources.map((source, i) => source.filter === filter ? i : -1).filter(i => i >= 0));
  let edits = sources.map(defaults);
  let index = 0, mode = "polished", version = 0, alive = true, marking = false;
  const root = element("details", "", { className: "exposure-review" });
  root.append(element("summary", "Review individual exposures"));
  const info = element("p", "");
  info.setAttribute("role", "status");
  const selector = element("select");
  selector.setAttribute("aria-label", "Hubble exposure");
  for (const ids of byFilter) {
    const group = element("optgroup", "", { label: sources[ids[0]].filter });
    for (const i of ids) {
      const s = sources[i];
      group.append(element("option", `${s.id} · ${s.seconds} s${s.short ? " · core" : ""}`, { value: i }));
    }
    selector.append(group);
  }
  const modes = element("div", "", { className: "exposure-actions" });
  const modeButtons = new Map();
  for (const [name, label] of [["polished", "Polished grade"], ["frame", "Single exposure"], ["stack", "Edited RGB stack"]]) {
    const button = element("button", label, { type: "button" });
    modeButtons.set(name, button);
    modes.append(button);
    button.onclick = () => selectMode(name);
  }
  const scope = element("select");
  scope.setAttribute("aria-label", "Apply exposure edit to");
  for (const [value, text] of [["frame", "This exposure"], ["filter", "All exposures in this filter"], ["rgb", "All RGB exposures"]]) {
    scope.append(element("option", text, { value }));
  }
  const fields = element("div", "", { className: "sliders exposure-fields" });
  const control = {};
  const output = {};
  function field(key, label, input) {
    input.setAttribute("aria-label", label);
    const item = element("label");
    const header = element("span", label);
    if (input.type !== "checkbox") {
      output[key] = element("output");
      header.append(output[key]);
    }
    item.append(header, input);
    fields.append(item);
    control[key] = input;
    input.onchange = () => {
      const targets = scope.value === "rgb" ? sources.map((_, i) => i)
        : scope.value === "filter" ? byFilter[filters.indexOf(sources[index].filter)] : [index];
      const value = input.type === "checkbox" ? input.checked : Number(input.value);
      for (const i of targets) edits[i] = { ...edits[i], [key]: value, approved: false };
      if (mode === "polished") mode = "frame";
      change();
    };
  }
  field("ev", "Exposure (EV)", element("input", "", { type: "range", min: -3, max: 3, step: .1 }));
  field("sky", "Sky subtraction (× noise)", element("input", "", { type: "range", min: -5, max: 5, step: .25 }));
  field("weight", "Stack weight (%)", element("input", "", { type: "range", min: 0, max: 200, step: 5 }));
  field("repair", "Mask isolated detector hits", element("input", "", { type: "checkbox" }));
  const actions = element("div", "", { className: "exposure-actions" });
  const back = element("button", "Previous", { type: "button" });
  const next = element("button", "Next exposure", { type: "button" });
  const approve = element("button", "Approve and next", { type: "button", className: "primary" });
  const skip = element("button", "Exclude exposure", { type: "button" });
  const mark = element("button", "Mask a spot", { type: "button" });
  const undoMark = element("button", "Undo spot mask", { type: "button" });
  actions.append(back, next, approve, skip, mark, undoMark);
  const status = element("p");
  status.setAttribute("role", "status");
  const zoomHint = element("p", "Scroll to zoom at the pointer. Drag to pan. Previous and Next keep the same spot.");
  root.append(modes, info, selector, scope, fields, actions, zoomHint, status);
  host.replaceChildren(root);

  function updateControls() {
    const approved = edits.filter(item => item.approved).length;
    const frame = sources[index];
    selector.value = index;
    info.textContent = `${index + 1} of ${sources.length} · ${frame.filter} · ${frame.date} · ${approved} reviewed`;
    for (const [key, input] of Object.entries(control)) {
      if (input.type === "checkbox") input.checked = edits[index][key];
      else {
        input.value = edits[index][key]; output[key].value = input.value;
      }
    }
    mark.setAttribute("aria-pressed", marking);
    mark.textContent = marking ? "Click a spot in the image" : "Mask a spot";
    undoMark.disabled = !edits[index].marks.length;
    back.disabled = index === 0;
    next.disabled = index === sources.length - 1;
    approve.textContent = index < sources.length - 1 ? "Approve and next" : "Approve and view stack";
    skip.textContent = edits[index].weight ? "Exclude exposure" : "Restore exposure";
    for (const [name, button] of modeButtons) button.setAttribute("aria-pressed", mode === name);
  }

  async function load(i) {
    if (!cache.has(i)) {
      const { pixelsFile, maskFile } = sources[i];
      const pending = Promise.all([pixelsFile.arrayBuffer(), maskFile?.arrayBuffer()]).then(([bytes, mask]) => {
        if (bytes.byteLength !== size * 4 || (mask && mask.byteLength !== size)) {
          throw new Error(`Invalid dimensions for exposure ${sources[i].id}.`);
        }
        return { pixels: new Float32Array(bytes), mask: mask && new Uint8Array(mask) };
      }).catch(error => { cache.delete(i); throw error; });
      cache.set(i, pending);
    }
    return cache.get(i);
  }

  function studioFrame(red, green, blue, solo = false) {
    const pixels = new Float32Array(size * 4), vis = new Float32Array(size);
    const shoulder = Math.asinh(28 / .0034);
    const stretch = Math.asinh;
    for (let i = 0, j = 0; i < size; i++, j += 4) {
      const ri = solo ? red[i] : Math.max(0, red[i]) * .90;
      const gi = solo ? ri : Math.max(0, green[i]) * 1.26;
      const bi = solo ? ri : Math.max(0, blue[i]) * 1.47;
      const rw = Number.isFinite(ri) ? .24 : 0;
      const gw = Number.isFinite(gi) ? .66 : 0;
      const bw = Number.isFinite(bi) ? .10 : 0;
      const flux = Math.max(0, (rw * (ri || 0) + gw * (gi || 0) + bw * (bi || 0)) / (rw + gw + bw || 1));
      const r = rw ? ri : flux, g = gw ? gi : flux, b = bw ? bi : flux;
      const tone = .055 + .929 * Math.tanh(1.72 * (stretch(flux / .0034) / shoulder) ** 1.11);
      const lum = toneInverse[Math.min(8192, Math.round(8192 * tone))];
      const mean = Math.max(.023, lum);
      const chromaScale = mean * .47 / (flux + .0022);
      pixels[j] = Math.max(0, mean + (r - flux) * chromaScale);
      pixels[j + 1] = Math.max(0, mean + (g - flux) * chromaScale);
      pixels[j + 2] = Math.max(0, mean + (b - flux) * chromaScale);
      pixels[j + 3] = vis[i] = lum;
    }
    return { pixels, vis };
  }

  function calibrated(i, { pixels, mask }, single = false) {
    const source = sources[i], edit = edits[i];
    const gain = 2 ** edit.ev, offset = source.sky + edit.sky * source.noise;
    const out = new Float32Array(size);
    for (let p = 0; p < size; p++) {
      const v = pixels[p];
      out[p] = !Number.isFinite(v) || (edit.repair && mask?.[p])
        ? (single ? 0 : NaN) : (v - offset) * gain;
    }
    for (const [cx, cy] of edit.marks) {
      const radius = 4;
      for (let y = Math.max(0, cy-radius); y <= Math.min(height-1, cy+radius); y++) {
        for (let x = Math.max(0, cx-radius); x <= Math.min(width-1, cx+radius); x++) {
          if ((x-cx)**2 + (y-cy)**2 <= radius**2) out[y*width+x] = single ? 0 : NaN;
        }
      }
    }
    return out;
  }

  async function stackFilter(ids) {
    const active = ids.filter(i => edits[i].weight > 0);
    const data = await Promise.all(active.map(load));
    const sums = new Float32Array(size), weights = new Float32Array(size);
    const shortSums = new Float32Array(size), shortWeights = new Float32Array(size);
    for (let j = 0; j < active.length; j++) {
      const i = active[j], source = sources[i];
      const corrected = calibrated(i, data[j]);
      const weight = edits[i].weight * source.seconds;
      const sum = source.short ? shortSums : sums, norm = source.short ? shortWeights : weights;
      for (let p = 0; p < size; p++) {
        if (!Number.isFinite(corrected[p])) continue;
        sum[p] += corrected[p] * weight;
        norm[p] += weight;
      }
    }
    for (let p = 0; p < size; p++) {
      const deep = weights[p] ? sums[p] / weights[p] : 0;
      const short = shortWeights[p] ? shortSums[p] / shortWeights[p] : 0;
      // Use the short frames only where meaningful core signal is present.
      sums[p] = weights[p] ? deep : short > .18 ? short : NaN;
    }
    return sums;
  }

  async function display() {
    const token = ++version;
    if (mode === "polished") {
      status.textContent = "Finished grade";
      onFrame(null);
      return;
    }
    status.textContent = mode === "frame" ? "Loading exposure…" : "Combining the edited exposures…";
    try {
      let view;
      if (mode === "frame") {
        const data = await load(index);
        if (!alive || token !== version) return;
        view = studioFrame(calibrated(index, data, true), null, null, true);
      } else {
        const channels = await Promise.all(byFilter.map(stackFilter));
        if (!alive || token !== version) return;
        view = studioFrame(...channels);
      }
      onFrame(view);
      status.textContent = mode === "frame" ? "Calibrated exposure · grayscale" : "Edited RGB stack · exposure-weighted";
    } catch (error) {
      if (alive && token === version) status.textContent = error.message;
    }
  }

  function change() { updateControls(); display(); onCommit(); }
  function selectMode(name) { marking = false; mode = name; change(); }
  selector.onchange = () => { index = Number(selector.value); selectMode("frame"); };
  back.onclick = () => { index--; selectMode("frame"); };
  next.onclick = () => { index++; selectMode("frame"); };
  approve.onclick = () => {
    edits[index] = { ...edits[index], approved: true };
    if (index < sources.length - 1) { index++; selectMode("frame"); }
    else selectMode("stack");
  };
  skip.onclick = () => {
    edits[index] = { ...edits[index], weight: edits[index].weight ? 0 : 100, approved: false };
    change();
  };
  mark.onclick = () => {
    marking = !marking;
    if (marking && mode !== "frame") { mode = "frame"; change(); }
    else updateControls();
  };
  undoMark.onclick = () => {
    edits[index] = { ...edits[index], marks: edits[index].marks.slice(0, -1), approved: false };
    change();
  };
  root.addEventListener("toggle", () => {
    if (root.open && mode === "polished") selectMode("frame");
  });
  updateControls();
  return {
    snapshot: () => ({ project, index, mode, edits: edits.map(edit => ({ ...edit })) }),
    isMarking: () => marking,
    addSpot(point) {
      if (!marking) return;
      edits[index] = { ...edits[index], marks: [...edits[index].marks, [Math.round(point.x), Math.round(point.y)]].slice(-256), approved: false };
      marking = false;
      change();
    },
    restore(state) {
      marking = false;
      const view = state?.project === project ? state : null;
      index = clamp(view?.index, 0, sources.length - 1, 0) | 0;
      mode = modeButtons.has(view?.mode) ? view.mode : "polished";
      edits = sources.map((_, i) => normalize(view?.edits?.[i]));
      updateControls();
      display();
    },
    destroy() { alive = false; root.remove(); },
  };
}
