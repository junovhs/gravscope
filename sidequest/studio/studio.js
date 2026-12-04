import { makeGrade, paintPixel, nativeRows } from "./render.js";
import { importFits } from "./fits.js";

const byId = (id) => document.getElementById(id);
const canvas = byId("image");
const stage = byId("stage");
const imageWrap = byId("image-wrap");
const histogram = byId("histogram");
const context = canvas.getContext("2d");
const scratch = document.createElement("canvas");
const scratchContext = scratch.getContext("2d");
const presetButtons = [...document.querySelectorAll("[data-preset]")];
const tabs = [...document.querySelectorAll("[data-panel]")];
const controls = {};
const definitions = {
  tone: [
    ["exposure", "Exposure", -20, 20, 0, "Brighten or darken the whole image."],
    ["sky", "Sky", -100, 100, 0, "Set the depth of the background."],
    ["detail", "Faint detail", 0, 100, 68, "Lift the halo and outer structure."],
    ["midtones", "Midtones", -50, 50, 0, "Lighten or darken the body of the object."],
    ["contrast", "Contrast", -50, 50, 0, "Separate dark dust from surrounding light."],
    ["highlights", "Highlights", 0, 100, 58, "Soften the brightest parts of the image."],
  ],
  palette: [
    ["color", "Color strength", 0, 160, 105, "Blend from grayscale to stronger color."],
    ["warmth", "Warmth", -50, 50, 0, "Shift between blue and amber."],
    ["tint", "Tint", -50, 50, 0, "Shift between green and magenta."],
    ["red", "Red gain", -50, 50, 0, "Adjust the red observation layer."],
    ["green", "Green gain", -50, 50, 0, "Adjust the green observation layer."],
    ["blue", "Blue gain", -50, 50, 0, "Adjust the blue observation layer."],
  ],
};
const defaults = Object.fromEntries(Object.values(definitions).flat().map(([id, , , , value]) => [id, value]));
const grades = new Map();
let dataset, planes, frame, base, baselines, localObservation;
let repairs;
let cleanup = true;
let exportingNative = false;
let key = "sombrero";
let selected = -1;
let comparing = false;
let pending = false;
let pan = null;
let turns = 0;
let mirrored = false;
let grid = false;
let zoomed = false;
let request = 0;

function buildControls() {
  for (const [panel, sliders] of Object.entries(definitions)) {
    for (const [id, name, min, max, value, description] of sliders) {
      const label = document.createElement("label");
      const header = document.createElement("span");
      const title = document.createElement("span");
      const output = document.createElement("output");
      const input = document.createElement("input");
      const hint = document.createElement("small");
      title.id = id + "-title";
      title.textContent = name;
      output.id = id + "-value";
      output.htmlFor = id;
      input.setAttribute("aria-labelledby", title.id);
      input.setAttribute("aria-describedby", id + "-hint");
      Object.assign(input, { id, type: "range", min, max, value, disabled: true });
      input.dataset.needsImage = "";
      hint.id = id + "-hint";
      hint.textContent = description;
      header.append(title, output);
      label.append(header, input, hint);
      byId(panel).append(label);
      input.addEventListener("input", () => {
        comparing = false;
        schedule();
      });
      controls[id] = input;
    }
  }
}
buildControls();

function values() {
  return Object.fromEntries(Object.entries(controls).map(([id, input]) => [id, Number(input.value)]));
}

function assign(settings) {
  for (const [id, input] of Object.entries(controls)) input.value = settings[id];
}

function syncControls(settings) {
  for (const [id, value] of Object.entries(settings)) {
    byId(id + "-value").value = id === "exposure" ? (value / 10).toFixed(1) + " EV" : value;
  }
  const active = Object.keys(baselines).find((name) => Object.keys(settings).every((id) => baselines[name][id] === settings[id]));
  presetButtons.forEach((button) => button.setAttribute("aria-pressed", button.dataset.preset === active));
  byId("rgb").setAttribute("aria-pressed", selected === -1);
  [...byId("layers").children].forEach((button, i) => button.setAttribute("aria-pressed", selected === i));
  byId("compare").setAttribute("aria-pressed", comparing);
  byId("mode").hidden = !comparing;
  const nativeAvailable = dataset.parent_pixels && (selected < 0 || selected === dataset.luminanceLayer);
  byId("export-native").hidden = !nativeAvailable;
  byId("export-native").disabled = exportingNative;
  byId("export").classList.toggle("primary", !nativeAvailable);
}

function selectPreset(name) {
  assign(baselines[name]);
  comparing = false;
  schedule();
}

function updateHistogram(bins) {
  const brush = histogram.getContext("2d");
  const { width, height } = histogram;
  brush.clearRect(0, 0, width, height);
  brush.strokeStyle = "#303136";
  brush.beginPath();
  for (const x of [0.25, 0.5, 0.75]) {
    brush.moveTo(x * width, 0);
    brush.lineTo(x * width, height);
  }
  brush.stroke();
  const ceiling = Math.max(1, ...bins);
  brush.fillStyle = "#d7ac81";
  for (let i = 0; i < bins.length; i++) {
    const bar = Math.log1p(bins[i]) / Math.log1p(ceiling) * (height - 4);
    brush.fillRect(i * width / bins.length, height - bar, width / bins.length - 1, bar);
  }
}

function drawOrientation() {
  const odd = turns % 2 === 1;
  const width = odd ? dataset.height : dataset.width;
  const height = odd ? dataset.width : dataset.height;
  if (canvas.width !== width || canvas.height !== height) {
    canvas.width = width;
    canvas.height = height;
  }
  context.setTransform(1, 0, 0, 1, 0, 0);
  context.clearRect(0, 0, width, height);
  context.translate(width / 2, height / 2);
  context.rotate(turns * Math.PI / 2);
  if (mirrored) context.scale(-1, 1);
  context.drawImage(scratch, -dataset.width / 2, -dataset.height / 2);
  byId("orientation").textContent = turns * 90 + "°" + (mirrored ? " · mirrored" : "");
  byId("flip").setAttribute("aria-pressed", mirrored);
  byId("grid").setAttribute("aria-pressed", grid);
  updateGuides();
}

function updateGuides() {
  const overlay = byId("guides");
  overlay.hidden = !grid;
  if (!grid || !dataset) return;
  const scale = zoomed ? 1 : Math.min(imageWrap.clientWidth / canvas.width, imageWrap.clientHeight / canvas.height);
  overlay.style.width = canvas.width * scale + "px";
  overlay.style.height = canvas.height * scale + "px";
}

function render() {
  pending = false;
  if (!planes) return;
  const current = values();
  syncControls(current);
  const settings = comparing ? base : current;
  const grade = makeGrade(settings, dataset.skyStep);
  const out = frame.data;
  const bins = new Uint32Array(64);
  const mono = dataset.layers.length === 1;
  const independentLuminance = dataset.luminanceLayer !== undefined;
  const stride = independentLuminance ? 4 : 3;
  const patch = cleanup && selected < 0 ? repairs : undefined;
  let record = 0;
  for (let i = 0, j = 0; i < planes.length; i += stride, j += 4) {
    const repaired = patch && patch.indices[record] === j / 4;
    const source = repaired ? patch.values : planes;
    const offset = repaired ? record++ * 5 : i;
    const rgbLight = independentLuminance ? source[offset + dataset.luminanceLayer] : undefined;
    const light = selected >= 0 ? planes[i + selected] : rgbLight;
    const chroma = repaired ? 1 - source[offset + 4] : 1;
    const tone = paintPixel(
      out, j, grade, source[offset], source[offset + 1], source[offset + 2],
      light, independentLuminance ? 0.022 : 0.0001, !mono && selected < 0 ? chroma : 0
    );
    if (!Number.isFinite(tone)) continue;
    if (j % 68 === 0) bins[Math.min(63, Math.floor(tone / 4))]++;
  }
  scratchContext.putImageData(frame, 0, 0);
  drawOrientation();
  updateHistogram(bins);
}

function schedule() {
  if (!pending) {
    pending = true;
    requestAnimationFrame(render);
  }
}

function setZoom(actual) {
  zoomed = actual;
  stage.classList.toggle("zoomed", actual);
  byId("fit").setAttribute("aria-pressed", !actual);
  byId("actual").setAttribute("aria-pressed", actual);
  if (actual) stage.scrollTo(Math.max(0, (canvas.width - stage.clientWidth) / 2), Math.max(0, (canvas.height - stage.clientHeight) / 2));
  updateGuides();
}

function resetFrame() {
  turns = 0;
  mirrored = false;
  grid = false;
  setZoom(false);
  schedule();
}

for (const button of tabs) {
  button.addEventListener("click", () => {
    for (const option of tabs) {
      option.setAttribute("aria-pressed", option === button);
      byId(option.dataset.panel).hidden = option !== button;
    }
  });
}

stage.addEventListener("pointerdown", (event) => {
  if (!zoomed || event.target !== canvas || event.button !== 0) return;
  pan = { x: event.clientX, y: event.clientY, left: stage.scrollLeft, top: stage.scrollTop };
  stage.setPointerCapture(event.pointerId);
  stage.classList.add("panning");
});
stage.addEventListener("pointermove", (event) => {
  if (pan) stage.scrollTo(pan.left + pan.x - event.clientX, pan.top + pan.y - event.clientY);
});
stage.addEventListener("lostpointercapture", () => {
  pan = null;
  stage.classList.remove("panning");
});
new ResizeObserver(updateGuides).observe(stage);

for (const button of presetButtons) button.addEventListener("click", () => selectPreset(button.dataset.preset));
byId("reset").addEventListener("click", () => {
  selected = -1;
  selectPreset("balanced");
});
byId("rgb").addEventListener("click", () => { selected = -1; schedule(); });
byId("cleanup").addEventListener("click", () => {
  cleanup = !cleanup;
  byId("cleanup").setAttribute("aria-pressed", cleanup);
  schedule();
});
byId("compare").addEventListener("click", () => { comparing = !comparing; schedule(); });
byId("fit").addEventListener("click", () => setZoom(false));
byId("actual").addEventListener("click", () => setZoom(true));
byId("rotate").addEventListener("click", () => { turns = (turns + 1) % 4; drawOrientation(); });
byId("flip").addEventListener("click", () => { mirrored = !mirrored; drawOrientation(); });
byId("grid").addEventListener("click", () => { grid = !grid; drawOrientation(); });
byId("reset-frame").addEventListener("click", resetFrame);

function downloadPNG(blob, filename) {
  const url = URL.createObjectURL(blob);
  const link = document.createElement("a");
  link.href = url;
  link.download = filename;
  link.click();
  setTimeout(() => URL.revokeObjectURL(url), 30000);
}

byId("export").addEventListener("click", () => {
  render();
  const filename = dataset.slug + (selected < 0 ? "" : "-" + dataset.layers[selected].filter) + ".png";
  canvas.toBlob((blob) => { if (blob) downloadPNG(blob, filename); }, "image/png");
});

byId("export-native").addEventListener("click", async () => {
  if (exportingNative || !dataset.parent_pixels) return;
  const status = byId("export-status");
  const button = byId("export-native");
  const [width, height] = dataset.parent_pixels;
  const grade = makeGrade(comparing ? base : values(), dataset.skyStep);
  const mono = selected === dataset.luminanceLayer;
  const clean = cleanup && !mono;
  const rotation = turns;
  const flip = mirrored;
  const inputs = {
    width, height, previewWidth: dataset.width, previewHeight: dataset.height,
    grade, mono, clean, planes, colorPatch: repairs,
  };
  const folder = "../.work/studio/" + key + "/";
  const filename = dataset.slug + (mono ? "-vis" : "") + "-native-8k.png";
  exportingNative = true;
  button.disabled = true;
  status.hidden = false;
  status.textContent = "Loading native Euclid pixels…";
  try {
    const [visBytes, nativePatch] = await Promise.all([
      asset(folder + "native-vis.f32").then((response) => response.arrayBuffer()),
      clean ? asset(folder + "native-repair.bin").then((response) => response.arrayBuffer()) : null,
    ]);
    const vis = new Float32Array(visBytes);
    if (vis.length !== width * height || (nativePatch && nativePatch.byteLength % 8)) {
      throw new Error("Unexpected native layer size.");
    }
    const output = document.createElement("canvas");
    output.width = rotation % 2 ? height : width;
    output.height = rotation % 2 ? width : height;
    const brush = output.getContext("2d");
    const reframe = rotation !== 0 || flip;
    const strip = reframe ? document.createElement("canvas") : null;
    if (reframe) {
      brush.translate(output.width / 2, output.height / 2);
      brush.rotate(rotation * Math.PI / 2);
      if (flip) brush.scale(-1, 1);
      strip.width = width;
    }
    status.textContent = "Rendering 33 million native pixels…";
    for (const { row, count, out } of nativeRows({ ...inputs, vis, nativePatch })) {
      const image = new ImageData(out, width, count);
      if (reframe) {
        strip.height = count;
        strip.getContext("2d").putImageData(image, 0, 0);
        brush.drawImage(strip, -width / 2, row - height / 2);
      } else {
        brush.putImageData(image, 0, row);
      }
      await new Promise((resolve) => setTimeout(resolve, 0));
    }
    status.textContent = "Encoding lossless PNG…";
    const blob = await new Promise((resolve) => output.toBlob(resolve, "image/png"));
    if (!blob) throw new Error("The browser could not encode the native canvas.");
    downloadPNG(blob, filename);
    status.textContent = output.width.toLocaleString() + " × " + output.height.toLocaleString() + " native PNG downloaded.";
  } catch (error) {
    status.textContent = "Native export failed. " + error.message;
  } finally {
    exportingNative = false;
    button.disabled = false;
  }
});

function loadLayerButtons(layers) {
  byId("layers").replaceChildren();
  layers.forEach((layer, i) => {
    const button = document.createElement("button");
    const dot = document.createElement("span");
    dot.className = "swatch";
    dot.setAttribute("aria-hidden", "true");
    dot.style.setProperty("--band", layer.color);
    const name = document.createElement("span");
    name.textContent = layer.filter;
    const wavelength = document.createElement("small");
    wavelength.textContent = layer.label;
    button.append(dot, name, wavelength);
    button.addEventListener("click", () => {
      selected = selected === i ? -1 : i;
      comparing = false;
      schedule();
    });
    byId("layers").append(button);
  });
}

function setLink(id, url, name) {
  const link = byId(id);
  link.hidden = !url;
  if (url) link.href = url;
  if (name) link.textContent = name;
}

function activate(next, { metadata, pixels, patch }) {
  const channels = metadata.luminanceLayer === undefined ? 3 : 4;
  if (pixels.length !== metadata.width * metadata.height * channels) throw new Error("Unexpected observation size.");
  if (dataset && key !== next) grades.set(key, values());
  key = next;
  dataset = metadata;
  planes = pixels;
  repairs = patch;
  byId("cleanup").hidden = !repairs;
  base = { ...defaults, detail: dataset.balancedDetail ?? defaults.detail };
  baselines = {
    balanced: base,
    deep: { ...base, sky: -9, detail: Math.min(95, base.detail + 14), highlights: 69, color: 106 },
    soft: { ...base, sky: 7, detail: Math.max(0, base.detail - 13), highlights: 80, color: 79 },
  };
  selected = -1;
  comparing = false;
  assign(grades.get(key) ?? linkedGrade(key) ?? base);
  scratch.width = dataset.width;
  scratch.height = dataset.height;
  frame = scratchContext.createImageData(dataset.width, dataset.height);
  byId("target").textContent = dataset.target;
  byId("subtitle").textContent = dataset.subtitle;
  byId("status").textContent = dataset.width.toLocaleString() + " × " + dataset.height.toLocaleString() + " working pixels · " + dataset.note;
  setLink("source", dataset.source);
  setLink("reference", dataset.reference, dataset.referenceLabel ?? "Hubble reference");
  loadLayerButtons(dataset.layers);
  byId("rgb").textContent = dataset.layers.length === 1 ? "Mono" : "RGB";
  byId("export").textContent = dataset.parent_pixels ? "Export Preview PNG" : "Export PNG";
  resetFrame();
  canvas.classList.add("ready");
  byId("loading").hidden = true;
  stage.setAttribute("aria-busy", "false");
  document.querySelectorAll("[data-needs-image]").forEach((element) => { element.disabled = false; });
  for (const id of ["color", "warmth", "tint", "red", "green", "blue"]) controls[id].disabled = dataset.layers.length === 1;
  render();
}

async function asset(path) {
  const response = await fetch(path);
  if (!response.ok) throw new Error(path + " returned HTTP " + response.status);
  return response;
}

function linkedGrade(key) {
  const params = new URLSearchParams(window.location.search);
  if (params.get("target") !== key) return;
  const encoded = params.get("grade");
  if (!encoded) return;
  const fields = Object.values(definitions).flat();
  const entries = encoded.split(",");
  if (entries.length !== fields.length || entries.some((entry) => !/^-?\d+$/.test(entry))) return;
  if (fields.some(([, , min, max], i) => Number(entries[i]) < min || Number(entries[i]) > max)) return;
  return Object.fromEntries(fields.map(([id], i) => [id, Number(entries[i])]));
}

function readRepairs(bytes, pixelCount) {
  const stride = 6;
  const words = new Uint32Array(bytes);
  if (words.length % stride) throw new Error("Unexpected display repair size.");
  const floats = new Float32Array(bytes);
  const indices = new Uint32Array(words.length / stride);
  const values = new Float32Array(indices.length * 5);
  for (let i = 0; i < indices.length; i++) {
    const offset = i * stride;
    const index = words[offset];
    if (index >= pixelCount || (i && index <= indices[i - 1])) throw new Error("Invalid display repair position.");
    indices[i] = index;
    values.set(floats.subarray(offset + 1, offset + stride), i * 5);
  }
  return { indices, values };
}

async function choose(next) {
  const token = ++request;
  const status = byId("loading");
  stage.setAttribute("aria-busy", "true");
  status.textContent = "Loading observation layers…";
  status.hidden = false;
  try {
    if (next === "local" && localObservation) {
      activate(next, localObservation);
      return;
    }
    const folder = next === "eso300-014" ? "../.work/studio/eso300-014/" : "../.work/studio/";
    const [metadata, bytes, repairBytes] = await Promise.all([
      asset(folder + "observation.json").then((response) => response.json()),
      asset(folder + "observation.f32").then((response) => response.arrayBuffer()),
      next === "eso300-014"
        ? fetch(folder + "display-repair.bin").then((response) => response.ok ? response.arrayBuffer() : null)
        : null,
    ]);
    const patch = repairBytes ? readRepairs(repairBytes, metadata.width * metadata.height) : undefined;
    if (request === token) activate(next, { metadata, pixels: new Float32Array(bytes), patch });
  } catch (error) {
    if (request !== token) return;
    stage.setAttribute("aria-busy", "false");
    status.textContent = "Could not load the observation. " + error.message;
    if (dataset) byId("observations").value = key;
  }
}

const picker = byId("observations");
picker.addEventListener("change", () => choose(picker.value));

const dialog = byId("import-dialog");
const form = byId("import-form");
const message = byId("import-error");
byId("open-fits").addEventListener("click", () => {
  message.textContent = "";
  dialog.showModal();
});
byId("cancel-import").addEventListener("click", () => dialog.close());
form.addEventListener("submit", async (event) => {
  event.preventDefault();
  const red = byId("fits-red").files[0];
  const green = byId("fits-green").files[0];
  const blue = byId("fits-blue").files[0];
  if (Boolean(green) !== Boolean(blue)) {
    message.textContent = "Choose red alone for monochrome, or add both green and blue.";
    return;
  }
  const token = ++request;
  const submit = form.querySelector("button[type=submit]");
  submit.disabled = true;
  message.textContent = "Reading the observation layers…";
  try {
    const observation = await importFits(green ? [red, green, blue] : [red]);
    if (request !== token || !dialog.open) return;
    grades.delete("local");
    activate("local", observation);
    localObservation = observation;
    picker.querySelector('[value="local"]').hidden = false;
    picker.value = "local";
    dialog.close();
    form.reset();
  } catch (error) {
    message.textContent = error.message;
  } finally {
    submit.disabled = false;
  }
});

const initialTarget = new URLSearchParams(window.location.search).get("target");
picker.value = initialTarget === "eso300-014" ? initialTarget : "sombrero";
choose(picker.value);
