import { applyTone, makeTone } from "./tone-balance.js?v=tone-suite-1";
import { mountToneWidgets } from "./tone-widgets.js?v=tone-suite-1";
import { mountExposureReview } from "./exposure-review.js?v=tone-suite-1";
import { drawMagnetism } from "./magnetism.js";
import { makeGrade, paintPixel } from "./render.js?v=native-view-2";
import { extractReferenceStatsFromFile, solveGradeMatch } from "./grade-match.js";
import { importFits } from "./fits.js";
import { collectDroppedFiles, collectPickedFiles, importLocalFolder } from "./folder-import.js?v=tone-suite-1";
import { applyChannelBlendModes, blendModes, defaultLayers, hybridChannels, makeHybridGrade, normalizeLayerOrder, paintHybrid, pigmentMode, xrayHybridChannels, makeWavelengthGrade, paintWavelength, wavelengthPalettes, wavelengthDefaults, visibility } from "./hybrid.js";
import { loadLayers, loadEditHistory, saveEditHistory, stamp } from "./masks.js";
import { editableStops, mountGradientEditor } from "./gradient-editor.js";
import { recordEdit } from "./edit-history.js";
import { attachHistogram } from "./histogram.js";
import { gradientLibraryKey, gradientRecord, importGradient, readGradientLibrary } from "./gradient-files.js";
import { nativeRender, nativeStripDrawer } from "./native-render.js?v=tone-suite-1";
import { cacheNativeBytes, mountNativePreview } from "./native-preview.js?v=tone-suite-1";
import { signatureGeometry, signatureSVG } from "./credit.js?v=credit-1";
import { creditRaster, rasterFormats, signatureSource } from "./credit-export.js?v=credit-1";
import { mountCreditPanel } from "./credit-panel.js?v=credit-format-1";

const byId = (id) => document.getElementById(id);
const canvas = byId("image");
const stage = byId("stage");
const imageWrap = byId("image-wrap");
const nativeCanvas = byId("native-image");
const nativePreview = mountNativePreview(stage, nativeCanvas, byId("native-status"));
const histogram = byId("histogram");
const context = canvas.getContext("2d");
const scratch = document.createElement("canvas");
const scratchContext = scratch.getContext("2d");
const scratchRaster = document.createElement("canvas");
const scratchRasterContext = scratchRaster.getContext("2d");
const presetButtons = [...document.querySelectorAll("[data-preset]")];
const tabs = [...document.querySelectorAll("[data-panel]")];
const controls = {};
const doubleRelic = "abell-3376";
const wideRelicFrames = new Set(["abell-3376-52", "abell-3376-60"]);
const jetCloseup = "mrc-0600-399";
const galacticCenter = "galactic-center-8k";
// Local studio reads ../.work/studio/; the published site sets <body data-data-root="data/">.
const dataRoot = document.body.dataset.dataRoot ?? "../.work/studio/";
const hybridObservations = new Set([doubleRelic, ...wideRelicFrames, jetCloseup, galacticCenter]);
let paletteEdits = {};
let layerRows = [];
let layerOrder = [0];
let draggedLayer = null;
let openLayer = null;
let history;
const gradientRadioControls = ["radioGamma", "radioSpine", "radioSaturation"];
const magneticDefaults = {
  magneticVisible: true,
  magneticColorMode: "intensity",
  magneticColor: "#ffdca8",
  magneticIntLow: "#b86b2a",
  magneticIntMid: "#ffd28a",
  magneticIntHigh: "#fff7e6",
  magneticAnglePar: "#ffcb74",
  magneticAnglePerp: "#e3b5ff",
  magneticIntensityShading: true,
  magneticDashed: false,
  magneticArrows: false,
};
const definitions = {
  magnetism: [
    ["magneticOpacity", "Line opacity", 0, 100, 82, "Adjust the strength of the magnetic field overlay."],
    ["magneticThickness", "Line thickness", 1, 24, 4.0, "Set core filament thickness in pixels on the 8K source grid."],
    ["magneticTaper", "Taper", 0, 100, 65, "Physically narrow filament ends into organic needle points."],
    ["magneticGlow", "Glow", 0, 100, 65, "Adjust additive Gaussian energy halo around the magnetic filaments."],
    ["magneticThreshold", "Intensity threshold", 0, 95, 0, "Hide fainter filaments below this real FIREPLACE polarized-intensity level."],
    ["magneticDensity", "Line density", 10, 100, 100, "Thin out how many magnetic streamlines are shown across the field."],
    ["magneticDashLength", "Dash length", 6, 160, 28, "Set the length of dashes in source pixels."],
  ],
  xray: [
    ["xrayRolloff", "X-ray rolloff", 0, 100, 73, "Adjust how gradually bright gas reaches maximum intensity."],
    ["xraySaturation", "Saturation", 0, 130, 100, "Soften the tint toward white or intensify the color."],
    ["xrayCutoff", "Faint gas cutoff", -100, 100, 0, "Lower to reveal faint gas. Raise to limit the overlay to brighter emission."],
    ["xrayContrast", "Gas contrast", -50, 50, 0, "Raise to emphasize bright structures. Lower for a broader, softer veil."],
    ["xrayGamma", "X-ray gamma", 45, 180, wavelengthDefaults.xrayGamma, "Lift or darken intermediate gas brightness."],
  ],
  tone: [
    ["exposure", "Exposure", -20, 20, 0, "Brighten or darken the whole image."],
    ["sky", "Sky", -100, 100, 0, "Set the depth of the background."],
    ["detail", "Faint detail", 0, 100, 68, "Lift the halo and outer structure."],
    ["midtones", "Midtones", -50, 50, 0, "Lighten or darken the body of the object."],
    ["contrast", "Contrast", -50, 50, 0, "Separate dark dust from surrounding light."],
    ["highlights", "Highlights", 0, 100, 58, "Soften the brightest parts of the image."],
    ["starCrispness", "Star crispness", 0, 100, 50, "Control the contrast of fine detail in the VIS layer."],
    ["opticalHighlightStrength", "Optical core lift", 0, 75, 0, "Blend bright optical cores above the radio and X-ray layers."],
    ["opticalHighlightThreshold", "Core brightness threshold", 0, 95, 70, "Raise to limit the lift to brighter optical pixels."],
  ],
  palette: [
    ["color", "Color strength", 0, 160, 105, "Blend from grayscale to stronger color."],
    ["warmth", "Warmth", -50, 50, 0, "Shift between blue and amber."],
    ["tint", "Tint", -50, 50, 0, "Shift between green and magenta."],
    ["red", "Red gain", -50, 50, 0, "Adjust the red observation layer."],
    ["green", "Green gain", -50, 50, 0, "Adjust the green observation layer."],
    ["blue", "Blue gain", -50, 50, 0, "Adjust the blue observation layer."],
  ],
  radio: [
    ["radioGlow", "Radio glow intensity", 0, 100, 48, "Adjust both radio layers together."],
    ["radioFloor", "Background floor", 0, 220, 36, "Fade faint compact sources and noise with a softer cutoff for broad emission."],
    ["relicBoost", "Diffuse relic boost", 0, 100, 50, "Lift the low surface brightness radio arcs."],
    ["jetCompression", "Jet core compression", 0, 100, 50, "Soften bright jets and compact sources."],
    ["plasmaHue", "Plasma hue", 0, 360, 193, "Sweep the radio tint through cyan, violet, and warm ember."],
    ["radioSaturation", "Radio saturation", 0, 130, 100, "Adjust saturation across the radio gradient."],
    ["radioGamma", "Radio gamma", 45, 180, wavelengthDefaults.radioGamma, "Lift or darken intermediate jet and lobe brightness."],
    ["radioSpine", "Jet spine contrast", -45, 70, wavelengthDefaults.radioSpine, "Bring the cyan-white highlights forward inside the softer lobes."],
  ],
};
const defaults = Object.fromEntries(Object.values(definitions).flat().map(([id, , , , value]) => [id, value]));
defaults.wavelengthPalette = wavelengthDefaults.wavelengthPalette;
const histories = new Map();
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
let reviewMagnification = 1;
let request = 0;
let composite = defaultLayers();
let painting = false;
let restoreBrush = false;
let stroke;
let previewBytes, exposureReview, exposureView, toneBase, toneQueued;
const creditPanel = mountCreditPanel({
  changed() { updateCreditPreview(); if (dataset) syncExportLabels(); },
  commit, download: downloadBlob,
  dimensions() {
    if (!dataset) return null;
    const [width, height] = canRenderNative() ? dataset.parent_pixels : [dataset.width, dataset.height];
    return { width: turns % 2 ? height : width, height: turns % 2 ? width : height, name: dataset.slug };
  },
});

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
      if (id === "magneticThickness") input.step = 0.5;
      hint.id = id + "-hint";
      hint.textContent = description;
      header.append(title, output);
      label.append(header, input, hint);
      byId(panel === "tone" ? "base-tone" : panel).append(label);
      input.addEventListener("input", () => {
        comparing = false;
        schedule();
      });
      controls[id] = input;
    }
  }
}
buildControls();
const toneSuite = mountToneWidgets(byId("tone-suite"), {
  changed() {
    if (!toneBase || toneQueued) return;
    toneQueued = requestAnimationFrame(() => {
      toneQueued = undefined;
      if (toneBase) paintTonePreview();
    });
  },
  commit,
  inspect: inspectTone,
});
for (const pin of toneSuite.pins) byId("tone-overlay").append(pin);

function syncMagneticModeUI() {
  const mode = byId("magneticColorMode")?.value || "intensity";
  byId("mag-stops-solid").hidden = mode !== "solid";
  byId("mag-stops-intensity").hidden = mode !== "intensity";
  byId("mag-stops-angle").hidden = mode !== "plane-angle";
}

for (const id of Object.keys(magneticDefaults)) {
  const el = byId(id);
  const handler = () => {
    if (id === "magneticColorMode") syncMagneticModeUI();
    comparing = false;
    selected = -1;
    schedule();
  };
  el.addEventListener("input", handler);
  if (el.tagName === "SELECT") el.addEventListener("change", handler);
}
const wavelengthPalette = byId("wavelength-palette");
const gradientStatus = byId("gradient-status");
const gradientFile = byId("gradient-file");
const gradientDialog = byId("save-gradient-dialog");
let savedGradients = [];
let activeGradient = 1;

function gradientPresets() {
  return [...wavelengthPalettes, ...savedGradients];
}

function refreshGradientMenu() {
  const menu = gradientPresets();
  wavelengthPalette.replaceChildren(...menu.map(({name},i)=>new Option(name,i+1)));
  const actions = document.createElement("optgroup");
  actions.label = "Actions";
  actions.append(new Option("Save Gradient…","save"), new Option("Import Gradient…","import"));
  wavelengthPalette.append(actions);
  wavelengthPalette.value = activeGradient;
}

try {
  savedGradients = readGradientLibrary();
} catch {
  gradientStatus.textContent = "Browser gradient storage could not be read. Your current grade is still available.";
}
refreshGradientMenu();
controls.wavelengthPalette = wavelengthPalette;

function currentStops(preset,kind) {
  const source = gradientPresets()[preset-1] ?? wavelengthPalettes[0];
  return paletteEdits[preset]?.[kind] ?? editableStops(source[kind]);
}

function currentGradient() {
  return {
    radio: currentStops(activeGradient,"radio"), xray: currentStops(activeGradient,"xray"),
    saturation:{radio:Number(controls.radioSaturation.value),xray:Number(controls.xraySaturation.value)},
  };
}

function selectGradient(index, applySaturation = false) {
  activeGradient = index;
  wavelengthPalette.value = index;
  const { saturation } = gradientPresets()[index-1] ?? {};
  if (applySaturation && saturation) {
    controls.radioSaturation.value = saturation.radio;
    controls.xraySaturation.value = saturation.xray;
  }
  comparing = false;
  selected = -1;
  rebuildGradients();
  schedule();
}

function storeGradient(record, download) {
  let library;
  let persisted = false;
  try {
    library = [...readGradientLibrary(), record];
    localStorage.setItem(gradientLibraryKey, JSON.stringify(library));
    persisted = true;
  } catch {
    library = [...savedGradients, record];
  }
  savedGradients = library;
  activeGradient = wavelengthPalettes.length + library.length;
  refreshGradientMenu();
  selectGradient(activeGradient, true);
  commit();
  if (download || !persisted) {
    const file = new Blob([JSON.stringify({ format:"lightfield-gradient",version:1,...record },null,2)],
      { type:"application/json" });
    const stem = record.name.replace(/[^A-Za-z0-9._-]+/g,"-").replace(/^-|-$/g,"") || "lightfield";
    downloadBlob(file, stem + ".gradient.json");
  }
  gradientStatus.textContent = persisted
    ? (download ? "Saved in this browser and downloaded." : "Imported and saved in this browser.")
    : "Browser storage is unavailable. Keep the downloaded gradient file.";
}

wavelengthPalette.addEventListener("change", () => {
  const action = wavelengthPalette.value;
  if (action === "save" || action === "import") {
    wavelengthPalette.value = activeGradient;
    if (action === "save") {
      const input = byId("gradient-name");
      input.value = gradientPresets()[activeGradient-1].name + " (custom)";
      gradientDialog.showModal();
      input.select();
    } else gradientFile.click();
    return;
  }
  selectGradient(Number(action),true);
});

byId("cancel-gradient-save").addEventListener("click",()=>gradientDialog.close());
byId("save-gradient-form").addEventListener("submit",event=>{
  event.preventDefault();
  const name = byId("gradient-name").value.trim();
  if (!name) return;
  const record = gradientRecord(name,currentGradient());
  gradientDialog.close();
  storeGradient(record,true);
});

gradientFile.addEventListener("change",async ()=>{
  const file = gradientFile.files[0];
  gradientFile.value = "";
  if (!file) return;
  const target = key;
  try {
    if (file.size > 32 * 1024 * 1024) throw new Error("Gradient files must be 32 MB or smaller.");
    const text = await file.text();
    if (key !== target) return;
    const name = file.name.replace(/(?:\.gradient)?\.[^.]+$/i,"");
    const record = importGradient(text,name,byId("gradient-layer").value,currentGradient(),gradientPresets());
    storeGradient(record,false);
  } catch (error) {
    gradientStatus.textContent = error.message;
  }
});

function values() {
  const settings = Object.fromEntries(Object.entries(controls)
    .filter(([id]) => dataset?.magnetic || !id.startsWith("magnetic"))
    .map(([id, input]) => [id, Number(input.value)]));
  if (dataset?.magnetic) {
    for (const id of Object.keys(magneticDefaults)) {
      const control = byId(id);
      settings[id] = control.type === "checkbox" ? control.checked : control.value;
    }
  }
  return settings;
}

function assign(settings) {
  for (const [id, input] of Object.entries(controls)) input.value = settings[id] ?? defaults[id];
  for (const [id, initial] of Object.entries(magneticDefaults)) {
    const control = byId(id);
    if (control.type === "checkbox") control.checked = settings[id] ?? initial;
    else if (control.tagName === "SELECT") control.value = ["solid", "intensity", "plane-angle"].includes(settings[id]) ? settings[id] : initial;
    else control.value = /^#[0-9a-f]{6}$/i.test(settings[id]) ? settings[id] : initial;
  }
  syncMagneticModeUI();
  activeGradient = Number(wavelengthPalette.value) || 1;
  wavelengthPalette.value = activeGradient;
}

byId("gradient-layer").addEventListener("change", rebuildGradients);

function rebuildGradients() {
  if (!dataset?.xray) return;
  const kind = byId("gradient-layer").value;
  const preset = Number(wavelengthPalette.value);
  const current = () => currentStops(preset,kind);
  mountGradientEditor(byId("gradient-editor"), current, (stops) => {
    paletteEdits = { ...paletteEdits, [preset]: { ...paletteEdits[preset], [kind]: stops } };
    comparing = false;
    selected = -1;
    schedule();
  }, commit);
}

function renderSettings() {
  if (comparing) return base;
  const settings = values();
  return dataset.xray ? { ...settings,
    paletteStops:{ radio:currentStops(activeGradient,"radio"), xray:currentStops(activeGradient,"xray") },
  } : settings;
}

function snapshot() {
  const scale = reviewMagnification / Math.min(window.devicePixelRatio || 1, 2);
  const reviewViewport = exposureReview && zoomed ? {
    magnification: reviewMagnification,
    centerX: (stage.scrollLeft + stage.clientWidth / 2) / scale,
    centerY: (stage.scrollTop + stage.clientHeight / 2) / scale,
  } : undefined;
  return { ...creditPanel.state(), settings: values(), paletteEdits, gradientLayer: byId("gradient-layer").value,
    layers: composite.map(layer => ({ ...layer })), layerOrder, openLayer, selected, comparing, cleanup,
    turns, mirrored, grid, zoomed, painting, restoreBrush,
    exposureReview: exposureReview?.snapshot(), reviewViewport, toneSuite: toneSuite.save(),
    panel: tabs.find(button => button.getAttribute("aria-pressed") === "true")?.dataset.panel ?? "tone",
    brush: ["brush-size","brush-hardness","brush-opacity"].map(id=>Number(byId(id).value)),
  };
}

function syncHistoryButtons() {
  byId("undo").disabled = !history || history.index <= 0;
  byId("redo").disabled = !history || history.index >= history.states.length-1;
}

function persistHistory() {
  if (key === "local") return;
  const currentKey = key;
  saveEditHistory(currentKey, history).catch(() => {
    if (key === currentKey) byId("history-status").textContent = "Edits are available in this tab. Browser storage is unavailable.";
  });
}

function commit() {
  if (!history || !dataset || stroke) return;
  if (recordEdit(history,snapshot())) persistHistory();
  syncHistoryButtons();
}

function migrateXrayGrade(settings) {
  if (!dataset.xray) return;
  if (Number.isFinite(settings?.xrayOpacity)) {
    composite[3].opacity *= settings.xrayOpacity / 100;
  }
  const shift = settings?.xrayHue;
  if (!Number.isFinite(shift) || shift === 0) return;
  gradientPresets().forEach((_,i)=>{
    const preset = i+1;
    const xray = currentStops(preset,"xray").map(([t,[h,s,v]])=>[t,[((h+shift)%360+360)%360,s,v]]);
    paletteEdits = { ...paletteEdits, [preset]:{ ...paletteEdits[preset], xray } };
  });
}

function applySnapshot(state) {
  toneSuite.restore(state.toneSuite);
  exposureReview?.restore(state.exposureReview);
  creditPanel.restore(state);
  assign(state.settings);
  paletteEdits = state.paletteEdits ?? {};
  byId("gradient-layer").value = state.gradientLayer ?? "radio";
  composite = composite.map((_layer,index) => {
    const layer = { ...(state.layers[index] ??
      { opacity:100, mode:"screen", inverted:false, maskOpacity:100, pixels:null }) };
    // Fold visibility from older grouped projects into the individual layers.
    const legacyGroup = state.layerGroups?.[index] ??
      (index === 3 ? "X-ray" : index === 1 || index === 2 ? "Radio" : "Optical + IR");
    if (state.groupsVisible?.[legacyGroup] === false) layer.visible = false;
    return layer;
  });
  migrateXrayGrade(state.settings);
  layerOrder = dataset.hybrid ? normalizeLayerOrder(state.layerOrder, dataset.xray) : [0];
  selected = state.selected;
  comparing = state.comparing;
  cleanup = state.cleanup;
  turns = state.turns;
  mirrored = state.mirrored;
  grid = state.grid;
  restoreBrush = state.restoreBrush;
  byId("mask-hide").setAttribute("aria-pressed", !restoreBrush);
  byId("mask-restore").setAttribute("aria-pressed", restoreBrush);
  byId("cleanup").setAttribute("aria-pressed", cleanup);
  ["brush-size","brush-hardness","brush-opacity"].forEach((id,i)=>showRange(id,state.brush[i]));
  setPanel(state.panel);
  loadLayerButtons();
  openLayerPanel(state.openLayer);
  setPainting(Boolean(state.painting && openLayer !== null));
  const viewport = exposureReview && state.reviewViewport;
  const magnification = Number.isFinite(viewport?.magnification) ? Math.min(8, Math.max(1, viewport.magnification)) : 1;
  setZoom(state.zoomed, magnification);
  if (zoomed && Number.isFinite(viewport?.centerX) && Number.isFinite(viewport?.centerY)) {
    const scale = magnification / Math.min(window.devicePixelRatio || 1, 2);
    stage.scrollTo(viewport.centerX * scale - stage.clientWidth / 2, viewport.centerY * scale - stage.clientHeight / 2);
  }
  rebuildGradients();
  syncLayerList();
  schedule();
}

function moveHistory(direction) {
  if (!history) return;
  endMaskStroke();
  const next = history.index + direction;
  if (next < 0 || next >= history.states.length) return;
  history.index = next;
  applySnapshot(history.states[next]);
  persistHistory();
  syncHistoryButtons();
}

byId("undo").addEventListener("click",()=>moveHistory(-1));
byId("redo").addEventListener("click",()=>moveHistory(1));
document.addEventListener("keydown",event=>{
  if (!(event.ctrlKey || event.metaKey) || event.altKey || document.querySelector("dialog[open]")) return;
  const key = event.key.toLowerCase();
  if (key !== "z" && key !== "y") return;
  event.preventDefault();
  commit();
  moveHistory(key === "y" || event.shiftKey ? 1 : -1);
});
document.querySelector("aside").addEventListener("change", event => {
  if (event.target.id !== "histogram-bin" && event.target.id !== "histogram-log") commit();
});
document.addEventListener("click",event=>{
  if (event.target.closest("[data-history]")) commit();
});

function syncControls(settings) {
  const suffix = { magneticOpacity:"%", magneticThickness:" px", magneticTaper:"%", magneticGlow:"%", magneticThreshold:"%", magneticDensity:"%", magneticDashLength:" px", radioSaturation:"%", xraySaturation:"%", opticalHighlightStrength:"%", opticalHighlightThreshold:"%" };
  for (const [id, value] of Object.entries(settings)) {
    const output = byId(id + "-value");
    if (output) output.value = id === "exposure" ? (value / 10).toFixed(1) + " EV"
      : id.endsWith("Gamma") ? (value / 100).toFixed(2) : value + (suffix[id] ?? "");
  }
  const active = Object.keys(baselines).find((name) => Object.keys(settings).every((id) => baselines[name][id] === settings[id]));
  presetButtons.forEach((button) => button.setAttribute("aria-pressed", button.dataset.preset === active));
  byId("rgb").setAttribute("aria-pressed", selected === -1);
  byId("compare").setAttribute("aria-pressed", comparing);
  byId("mode").hidden = !comparing;
  syncExportLabels();
}

function syncExportLabels() {
  const nativeAvailable = canRenderNative();
  const { credit, rasterFormat } = creditPanel.state();
  const label = rasterFormats[rasterFormat].label;
  const nativeK = dataset.parent_pixels ? Math.round(Math.max(...dataset.parent_pixels) / 1000) + "K" : "8K";
  byId("export-native").hidden = !nativeAvailable;
  byId("export-native").disabled = exportingNative;
  byId("export-native").textContent = (dataset.xray ? `Export Native ${nativeK} ` : `Export ${nativeK} `) + label;
  byId("export").textContent = (dataset.parent_pixels && !dataset.previewOnly ? "Export Preview " : "Export ") + label;
  byId("save-tile-grade").hidden = !dataset.hybrid && !credit;
  byId("save-tile-grade").textContent = dataset.hybrid ? "Save Tile Grade" : "Save Grade";
  byId("export").classList.toggle("primary", !nativeAvailable);
}

function canRenderNative() {
  return Boolean(dataset?.parent_pixels && !dataset.previewOnly &&
    (dataset.hybrid || selected < 0 || selected === dataset.luminanceLayer));
}

function displayedCanvas() {
  return stage.classList.contains("native-view") ? nativeCanvas : canvas;
}

function selectPreset(name) {
  assign(baselines[name]);
  comparing = false;
  schedule();
}

const updateHistogram = attachHistogram(histogram,byId("histogram-stats"),byId("histogram-bin"),
  byId("histogram-count"),byId("histogram-log"));

function drawOrientation() {
  const odd = turns % 2 === 1;
  const srcW = odd ? dataset.height : dataset.width;
  const srcH = odd ? dataset.width : dataset.height;
  // Render Fit view at native display DPI (capped at 2560px) so stars & vector magnetism stay razor-sharp
  const dpr = Math.min(window.devicePixelRatio || 1, 2);
  const availW = Math.max(1, (stage.clientWidth || srcW) * dpr);
  const availH = Math.max(1, (stage.clientHeight || srcH) * dpr);
  const fitScale = Math.min(availW / srcW, availH / srcH);
  const scale = Math.max(1, Math.min(2560 / Math.max(srcW, srcH), fitScale));
  const width = Math.max(srcW, Math.round(srcW * scale));
  const height = Math.max(srcH, Math.round(srcH * scale));
  if (canvas.width !== width || canvas.height !== height) {
    canvas.width = width;
    canvas.height = height;
  }
  context.setTransform(1, 0, 0, 1, 0, 0);
  context.clearRect(0, 0, width, height);
  context.imageSmoothingEnabled = true;
  context.imageSmoothingQuality = "high";
  context.save();
  context.translate(width / 2, height / 2);
  context.rotate(turns * Math.PI / 2);
  if (mirrored) context.scale(-1, 1);
  const drawW = odd ? height : width;
  const drawH = odd ? width : height;
  const rasterSource = dataset.hybrid ? scratchRaster : scratch;
  context.drawImage(rasterSource, -drawW / 2, -drawH / 2, drawW, drawH);
  if (dataset.magnetic && selected < 0) {
    context.translate(-drawW / 2, -drawH / 2);
    drawMagnetism(context, dataset.magnetic, renderSettings(), drawW, drawH);
  }
  context.restore();
  byId("orientation").textContent = turns * 90 + "°" + (mirrored ? " · mirrored" : "");
  byId("flip").setAttribute("aria-pressed", mirrored);
  byId("grid").setAttribute("aria-pressed", grid);
  refreshNativeView();
  updateCreditPreview();
  updateGuides();
  inspectTone();
}

function updateCreditPreview() {
  const overlay = byId("credit-overlay");
  const { credit, showCredit } = creditPanel.state();
  const image = displayedCanvas();
  const frame = credit && showCredit && canvas.classList.contains("ready")
    ? signatureGeometry(credit, image.width, image.height) : null;
  canvas.style.width = canvas.style.height = canvas.style.marginBottom = "";
  imageWrap.style.paddingBottom = "";
  overlay.hidden = !frame;
  if (!frame) return;
  if (frame.barHeight) {
    if (zoomed) imageWrap.style.paddingBottom = frame.barHeight * image.getBoundingClientRect().width / image.width + "px";
    else {
      const scale = Math.min(imageWrap.clientWidth / frame.width, imageWrap.clientHeight / frame.height);
      image.style.width = frame.width * scale + "px";
      image.style.height = frame.imageHeight * scale + "px";
      image.style.marginBottom = frame.barHeight * scale + "px";
    }
  }
  const rect = image.getBoundingClientRect();
  const wrap = imageWrap.getBoundingClientRect();
  const scale = Math.min(rect.width / image.width, rect.height / image.height);
  overlay.style.left = rect.left - wrap.left + (rect.width - image.width * scale) / 2 + "px";
  overlay.style.top = rect.top - wrap.top + (rect.height - image.height * scale) / 2 + "px";
  overlay.style.width = frame.width * scale + "px";
  overlay.style.height = frame.height * scale + "px";
  const source = signatureSource(signatureSVG(frame, { strip: true }));
  if (overlay.getAttribute("src") !== source) overlay.src = source;
}

function updateGuides() {
  const overlay = byId("guides");
  overlay.hidden = !grid;
  if (!grid || !dataset) return;
  const image = displayedCanvas();
  const scale = zoomed ? image.clientWidth / image.width : Math.min(imageWrap.clientWidth / image.width, imageWrap.clientHeight / image.height);
  overlay.style.width = image.width * scale + "px";
  overlay.style.height = image.height * scale + "px";
}

function nativeCropDimensions() {
  if (!dataset) return [1200, 675];
  if (dataset.parent_pixels) return dataset.parent_pixels;
  if (dataset.magnetic?.width && dataset.magnetic?.height) {
    return [dataset.magnetic.width, dataset.magnetic.height];
  }
  return [dataset.width * 3, dataset.height * 3];
}

function refreshNativeView() {
  if (!zoomed || !dataset) {
    nativePreview.hide();
    return;
  }
  const [width, height] = nativeCropDimensions();
  nativePreview.showCrop({
    zoom: reviewMagnification,
    width,
    height,
    turns,
    mirrored,
    raster: dataset.hybrid ? scratchRaster : scratch,
    magnetic: dataset.magnetic,
    settings: renderSettings(),
    selected,
    nativeFrame: canRenderNative() ? currentNativeRender(previewBytes) : null,
    afterPaint: inspectTone,
  });
}

function inspectTone() {
  const overlay = byId("tone-overlay");
  const active = dataset && canvas.classList.contains("ready") && !byId("tone").hidden;
  stage.classList.toggle("tone-picking", Boolean(active && toneSuite.pendingPick()));
  const showPixels = active && toneSuite.showClipping();
  const samples = toneSuite.samplePoints();
  overlay.hidden = !active || (!showPixels && !samples.some(Boolean));
  if (overlay.hidden) return;
  const image = displayedCanvas(), rect = image.getBoundingClientRect();
  const wrap = imageWrap.getBoundingClientRect();
  const scale = Math.min(rect.width/image.width, rect.height/image.height);
  const left = rect.left - wrap.left + (rect.width-image.width*scale)/2;
  const top = rect.top - wrap.top + (rect.height-image.height*scale)/2;
  Object.assign(overlay.style, { left:left+"px", top:top+"px", width:image.width*scale+"px", height:image.height*scale+"px" });
  const clips = byId("tone-clips");
  clips.hidden = !showPixels;
  if (showPixels && image.width && image.height) {
    const src = image.getContext("2d").getImageData(0,0,image.width,image.height);
    if (clips.width !== image.width || clips.height !== image.height) {
      clips.width = image.width; clips.height = image.height;
    }
    const ctx = clips.getContext("2d"), mask = ctx.createImageData(image.width,image.height);
    const highlights = [255,94,70,174], shadows = [80,148,255,174];
    for (let i=0; i<src.data.length; i+=4) {
      const r=src.data[i], g=src.data[i+1], b=src.data[i+2];
      if (!src.data[i+3]) continue;
      if (r>=254 || g>=254 || b>=254) {
        mask.data.set(highlights,i);
      } else if (r<=1 && g<=1 && b<=1) mask.data.set(shadows,i);
    }
    ctx.putImageData(mask,0,0);
  }
  const crop = image === nativeCanvas && stage.classList.contains("crop-view");
  const [w,h] = crop ? nativeCropDimensions() : [image.width,image.height];
  const odd = turns % 2;
  const zoom = reviewMagnification / Math.min(window.devicePixelRatio || 1,2);
  for (const [i,point] of samples.entries()) {
    const pin = toneSuite.pins[i];
    pin.hidden = !point;
    if (!point) continue;
    const imageW = crop ? w : odd ? image.height : image.width;
    const imageH = crop ? h : odd ? image.width : image.height;
    const x = ((point.x+.5)/dataset.width-.5)*imageW*(mirrored ? -1 : 1);
    const y = ((point.y+.5)/dataset.height-.5)*imageH;
    const u = [x,-y,-x,y][turns] + (odd ? imageH : imageW)/2;
    const v = [y,x,-y,-x][turns] + (odd ? imageW : imageH)/2;
    const px = crop ? u*zoom-stage.scrollLeft : u*scale;
    const py = crop ? v*zoom-stage.scrollTop : v*scale;
    pin.hidden = px < 0 || py < 0 || px > image.width*scale || py > image.height*scale;
    pin.style.left = px+"px"; pin.style.top = py+"px";
  }
}

function paintTonePreview(forExport = false) {
  if (!toneBase) return;
  const transform = !forExport && toneSuite.before() ? null : makeTone(toneSuite.value());
  applyTone(toneBase, transform, frame.data);
  scratchContext.putImageData(frame, 0, 0);
  if (scratchRaster.width !== dataset.width || scratchRaster.height !== dataset.height) {
    scratchRaster.width = dataset.width;
    scratchRaster.height = dataset.height;
  }
  scratchRasterContext.putImageData(frame,0,0);
  drawOrientation();
  updateHistogram(frame.data);
  toneSuite.update(toneBase,frame.data,dataset.width,dataset.height);
}

function render(forExport = false) {
  pending = false;
  if (!planes) return;
  const current = values();
  syncControls(current);
  const settings = renderSettings();
  const out = frame.data;
  const layers = composite;
  if (dataset.hybrid) {
    const grade = dataset.xray ? makeWavelengthGrade(settings, layers, 2, layerOrder) : makeHybridGrade(settings, layers, layerOrder);
    const paint = dataset.xray ? paintWavelength : paintHybrid;
    const stride = dataset.xray ? xrayHybridChannels : hybridChannels;
    const patch = cleanup && selected < 0 ? repairs : undefined;
    let record = 0;
    for (let i = 0, j = 0; j < out.length; i += stride, j += 4) {
      const repaired = patch?.indices[record] === j / 4;
      if (repaired) paint(out, j, planes, i, grade, selected, patch.values[record * 2], patch.values[record++ * 2 + 1]);
      else paint(out, j, planes, i, grade, selected);
    }
    toneBase.set(out);
    paintTonePreview(forExport);
    return;
  }
  const grade = makeGrade(settings, dataset.skyStep);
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
    paintPixel(
      out, j, grade, source[offset], source[offset + 1], source[offset + 2],
      light, independentLuminance ? 0.022 : 0.0001, !mono && selected < 0 ? chroma : 0
    );
    if (selected < 0 && layers[4]) {
      const px = j / 4;
      const lum = (0.2126 * out[j] + 0.7152 * out[j + 1] + 0.0722 * out[j + 2]) / 255;
      const [br, bg, bb] = applyChannelBlendModes(out[j] / 255, out[j + 1] / 255, out[j + 2] / 255, lum, layers, px);
      out[j] = 255 * br;
      out[j + 1] = 255 * bg;
      out[j + 2] = 255 * bb;
    }
    if (selected < 0) out[j+3] *= visibility(layers[0], j/4);
  }
  toneBase.set(out);
  paintTonePreview(forExport);
}

function schedule() {
  if (!pending) {
    pending = true;
    requestAnimationFrame(() => render());
  }
}

function setZoom(actual, magnification = 1) {
  reviewMagnification = magnification;
  zoomed = actual;
  stage.classList.toggle("zoomed", actual);
  byId("fit").setAttribute("aria-pressed", !actual);
  byId("actual").setAttribute("aria-pressed", actual && magnification === 1);
  refreshNativeView();
  updateCreditPreview();
  updateGuides();
}

function resetFrame() {
  turns = 0;
  mirrored = false;
  grid = false;
  setZoom(false);
  schedule();
}

function setPanel(name) {
  for (const option of tabs) {
    option.setAttribute("aria-pressed", option.dataset.panel === name);
    byId(option.dataset.panel).hidden = option.dataset.panel !== name;
  }
  inspectTone();
}
for (const button of tabs) {
  button.addEventListener("click", () => {
    setPainting(false);
    setPanel(button.dataset.panel);
  });
}

stage.addEventListener("pointerdown", (event) => {
  const image = displayedCanvas();
  if (event.target === image && event.button === 0 && toneSuite.pendingPick() && !byId("tone").hidden) {
    const point = brushPoint(event);
    cursor.hidden = true;
    if (point) toneSuite.pick(point);
    return;
  }
  if (event.target === image && event.button === 0 && exposureReview?.isMarking()) {
    const point = brushPoint(event);
    cursor.hidden = true;
    if (point) exposureReview.addSpot(point);
    return;
  }
  if (event.target === image && event.button === 0 && painting) {
    beginMaskStroke(event);
    return;
  }
  if (!zoomed || event.target !== image || event.button !== 0) return;
  pan = { x: event.clientX, y: event.clientY, left: stage.scrollLeft, top: stage.scrollTop };
  stage.setPointerCapture(event.pointerId);
  stage.classList.add("panning");
});
stage.addEventListener("pointermove", (event) => {
  if (painting) moveMaskStroke(event);
  if (pan) stage.scrollTo(pan.left + pan.x - event.clientX, pan.top + pan.y - event.clientY);
});
stage.addEventListener("pointerup", endMaskStroke);
stage.addEventListener("pointercancel", endMaskStroke);
stage.addEventListener("pointerleave", () => { cursor.hidden = true; });
stage.addEventListener("lostpointercapture", () => {
  endMaskStroke();
  pan = null;
  stage.classList.remove("panning");
});
new ResizeObserver(() => { updateCreditPreview(); updateGuides(); inspectTone(); }).observe(stage);

for (const button of presetButtons) button.addEventListener("click", () => selectPreset(button.dataset.preset));
byId("reset").addEventListener("click", () => {
  selected = -1;
  paletteEdits = {};
  selectPreset("balanced");
  rebuildGradients();
});
byId("rgb").addEventListener("click", () => { selected = -1; schedule(); });
byId("cleanup").addEventListener("click", () => {
  cleanup = !cleanup;
  byId("cleanup").setAttribute("aria-pressed", cleanup);
  schedule();
});
byId("compare").addEventListener("click", () => { setPainting(false); comparing = !comparing; schedule(); });
byId("fit").addEventListener("click", () => setZoom(false));
byId("actual").addEventListener("click", () => setZoom(true));
function zoomReview(step, clientX, clientY) {
  if (!exposureReview) return;
  const bounds = stage.getBoundingClientRect();
  const x = clientX ?? bounds.left + stage.clientWidth / 2;
  const y = clientY ?? bounds.top + stage.clientHeight / 2;
  if (zoomed && reviewMagnification <= 1 && step < 0) { setZoom(false); return; }
  if (!zoomed && step < 0) return;
  const dpr = Math.min(window.devicePixelRatio || 1, 2);
  const [width, height] = nativeCropDimensions();
  const odd = turns % 2 === 1;
  const px = x - bounds.left - stage.clientLeft, py = y - bounds.top - stage.clientTop;
  const image = displayedCanvas().getBoundingClientRect();
  const fit = image.width * dpr / (odd ? height : width);
  const target = Math.max(1, Math.min(8, (zoomed ? reviewMagnification : fit) * 1.3 ** step));
  const sourceX = zoomed ? (stage.scrollLeft + px) * dpr / reviewMagnification
    : (odd ? height : width) * Math.max(0, Math.min(1, (x - image.left) / image.width));
  const sourceY = zoomed ? (stage.scrollTop + py) * dpr / reviewMagnification
    : (odd ? width : height) * Math.max(0, Math.min(1, (y - image.top) / image.height));
  setZoom(true, target);
  stage.scrollTo(sourceX * target / dpr - px, sourceY * target / dpr - py);
}
byId("review-zoom-in").addEventListener("click", () => zoomReview(1));
byId("review-zoom-out").addEventListener("click", () => zoomReview(-1));
stage.addEventListener("wheel", event => {
  if (!exposureReview || painting || !event.deltaY) return;
  event.preventDefault();
  zoomReview(event.deltaY < 0 ? 1 : -1, event.clientX, event.clientY);
}, { passive: false });
byId("rotate").addEventListener("click", () => { turns = (turns + 1) % 4; drawOrientation(); });
byId("flip").addEventListener("click", () => { mirrored = !mirrored; drawOrientation(); });
byId("grid").addEventListener("click", () => {
  grid = !grid;
  byId("grid").setAttribute("aria-pressed", grid);
  updateGuides();
});
byId("reset-frame").addEventListener("click", resetFrame);

for (const button of [...tabs, ...presetButtons]) button.dataset.history = "";
for (const id of ["reset","rgb","cleanup","compare","fit","actual","rotate","flip","grid","reset-frame",
  "mask-brush","mask-invert","mask-clear","mask-hide","mask-restore"]) byId(id).dataset.history = "";

const cursor = document.createElement("div");
cursor.className = "brush-ring";
cursor.hidden = true;
stage.append(cursor);
const inspector = byId("layer-inspector");
const editorMode = byId("blend-mode");
const pigmentOption = new Option("Pigment Mix", pigmentMode);
for (const [mode, label] of blendModes) editorMode.add(new Option(label, mode));

function activeLayer() {
  return composite[openLayer];
}

function showRange(id, value) {
  byId(id).value = value;
  byId(id + "-value").value = value + (id === "brush-size" ? " px" : "%");
}

function syncMaskControls() {
  const layer = activeLayer();
  if (!layer) return;
  byId("blend-field").hidden = openLayer === 0;
  if (dataset.xray && openLayer === 3) editorMode.add(pigmentOption, 0);
  else pigmentOption.remove();
  editorMode.value = layer.mode;
  byId("pigment-hint").hidden = editorMode.value !== pigmentMode;
  showRange("mask-opacity", layer.maskOpacity);
  showRange("layer-opacity", layer.opacity);
  byId("mask-invert").setAttribute("aria-pressed", layer.inverted);
  byId("mask-clear").disabled = !(layer.pixels || layer.inverted);
}

function setPainting(on) {
  if (painting && !on) endMaskStroke();
  painting = on;
  stage.classList.toggle("masking", on);
  byId("mask-settings").hidden = !on;
  byId("mask-brush").setAttribute("aria-pressed", on);
  cursor.hidden = true;
  if (on) {
    selected = -1;
    comparing = false;
    schedule();
  }
}

function brushPoint(event) {
  const image = displayedCanvas();
  const rect = image.getBoundingClientRect();
  const isCrop = stage.classList.contains("crop-view") && image === nativeCanvas;
  const [width, height] = image === nativeCanvas ? nativeCropDimensions() : [dataset.width, dataset.height];
  let scale, dx, dy;
  if (isCrop) {
    const dpr = Math.min(window.devicePixelRatio || 1, 2);
    const odd = turns % 2 === 1;
    const fullW = odd ? height : width;
    const fullH = odd ? width : height;
    scale = reviewMagnification / dpr;
    dx = (stage.scrollLeft + event.clientX - rect.left) / scale - fullW / 2;
    dy = (stage.scrollTop + event.clientY - rect.top) / scale - fullH / 2;
  } else {
    scale = Math.min(rect.width / image.width, rect.height / image.height);
    dx = (event.clientX - rect.left - rect.width / 2) / scale;
    dy = (event.clientY - rect.top - rect.height / 2) / scale;
  }
  const x = [dx, dy, -dx, -dy][turns] * (mirrored ? -1 : 1) * dataset.width / width + dataset.width / 2 - 0.5;
  const y = [dy, -dx, -dy, dx][turns] * dataset.height / height + dataset.height / 2 - 0.5;
  if (x < -0.5 || x >= dataset.width - 0.5 || y < -0.5 || y >= dataset.height - 0.5) {
    cursor.hidden = true;
    return null;
  }
  const size = Number(byId("brush-size").value) * scale * width / dataset.width + "px";
  Object.assign(cursor.style, { width: size, height: size, left: event.clientX + "px", top: event.clientY + "px" });
  cursor.hidden = false;
  return { x, y };
}

function dab(point) {
  const { layer, before, coverage, radius, hardness, opacity, restore } = stroke;
  stamp(layer.pixels, before, coverage, dataset.width, dataset.height, point.x, point.y,
    radius, hardness, opacity, restore);
}

function beginMaskStroke(event) {
  const point = brushPoint(event);
  if (!point || stroke) return;
  const layer = activeLayer();
  const n = dataset.width * dataset.height;
  const before = layer.pixels ?? new Uint8Array(n);
  // Snapshot masks are immutable. Each stroke writes to a new mask.
  layer.pixels = before.slice();
  stroke = {
    layer, pointer: event.pointerId, last: point, before, coverage: new Uint8Array(n),
    radius: Number(byId("brush-size").value) / 2,
    hardness: Number(byId("brush-hardness").value) / 100,
    opacity: Number(byId("brush-opacity").value) / 100,
    restore: restoreBrush !== layer.inverted,
  };
  stage.setPointerCapture(event.pointerId);
  event.preventDefault();
  dab(point);
  schedule();
}

function moveMaskStroke(event) {
  const point = brushPoint(event);
  if (!stroke || event.pointerId !== stroke.pointer) return;
  if (point) {
    const last = stroke.last ?? point;
    const n = Math.max(1, Math.ceil(Math.hypot(point.x - last.x, point.y - last.y) / Math.max(1, stroke.radius / 4)));
    for (let i = 1; i <= n; i++) {
      dab({ x: last.x + (point.x - last.x) * i / n, y: last.y + (point.y - last.y) * i / n });
    }
    schedule();
  }
  stroke.last = point;
}

function endMaskStroke(event) {
  if (!stroke || (event && event.pointerId !== stroke.pointer)) return;
  const pointer = stroke.pointer;
  stroke = null;
  if (stage.hasPointerCapture(pointer)) stage.releasePointerCapture(pointer);
  syncMaskControls();
  commit();
}

editorMode.addEventListener("change", () => {
  activeLayer().mode = editorMode.value;
  syncMaskControls();
  comparing = false;
  schedule();
  commit();
});
for (const [id, field] of [["layer-opacity", "opacity"], ["mask-opacity", "maskOpacity"]]) {
  byId(id).addEventListener("input", (event) => {
    const value = Number(event.target.value);
    activeLayer()[field] = value;
    showRange(id, value);
    comparing = false;
    schedule();
  });
}
for (const id of ["brush-size", "brush-hardness", "brush-opacity"]) {
  showRange(id, Number(byId(id).value));
  byId(id).addEventListener("input", () => showRange(id, Number(byId(id).value)));
}
byId("mask-brush").addEventListener("click", () => setPainting(!painting));
for (const id of ["mask-hide", "mask-restore"]) {
  byId(id).addEventListener("click", () => {
    restoreBrush = id === "mask-restore";
    byId("mask-hide").setAttribute("aria-pressed", !restoreBrush);
    byId("mask-restore").setAttribute("aria-pressed", restoreBrush);
  });
}
for (const [id, edit] of [
  ["mask-invert", (layer) => { layer.inverted = !layer.inverted; }],
  ["mask-clear", (layer) => { layer.inverted = false; layer.pixels = null; }],
]) {
  byId(id).addEventListener("click", () => {
    endMaskStroke();
    edit(activeLayer());
    comparing = false;
    syncMaskControls();
    schedule();
    commit();
  });
}

function downloadBlob(blob, filename) {
  const url = URL.createObjectURL(blob);
  const link = document.createElement("a");
  link.href = url;
  link.download = filename;
  link.click();
  setTimeout(() => URL.revokeObjectURL(url), 30000);
}

byId("save-tile-grade").addEventListener("click", () => {
  endMaskStroke();
  const layers = composite.map(({ opacity, mode, inverted, maskOpacity, pixels, visible }) => {
    let mask = null;
    if (pixels) {
      const chunks = [];
      for (let offset = 0; offset < pixels.length; offset += 8192) {
        chunks.push(String.fromCharCode(...pixels.subarray(offset, offset + 8192)));
      }
      mask = btoa(chunks.join(""));
    }
    return { opacity, mode, inverted, maskOpacity, mask, visible };
  });
  const config = {
    version: 1, target: key, ...creditPanel.state(), settings: renderSettings(), layers, layerOrder,
    paletteEdits,
    maskSize: [dataset.width, dataset.height],
    cleanup: Boolean(cleanup && repairs), turns, mirrored,
  };
  downloadBlob(new Blob([JSON.stringify(config)], { type: "application/json" }), dataset.slug + "-tile-grade.json");
});

const readNativeBytes = path => (key === "local" && localObservation?.readBytes)
  ? localObservation.readBytes(path)
  : asset(path, { cache: "no-cache" }).then(response => response.arrayBuffer());

function currentNativeRender(readBytes, snapshotMasks = false) {
  const view = exposureView;
  const readFrameBytes = view ? (path) => path.endsWith("/native-vis.f32")
    ? Promise.resolve(view.vis.buffer)
    : readBytes(path) : readBytes;
  return nativeRender({
    metadata: dataset, folder: dataRoot + key + "/", settings: renderSettings(), layerOrder,
    layers: composite.map(layer => ({ ...layer, pixels: snapshotMasks ? layer.pixels?.slice() : layer.pixels })),
    selected, planes, repairs, cleanup, turns, mirrored, readBytes: readFrameBytes, readRepairs,
    tone: snapshotMasks || !toneSuite.before() ? makeTone(toneSuite.value()) : null,
  });
}

byId("export").addEventListener("click", async () => {
  render(true);
  const options = creditPanel.state();
  const status = byId("export-status");
  const basename = dataset.slug + (selected < 0 ? "" : "-" + dataset.layers.find((layer, i) => (layer.channel ?? i) === selected).filter);
  status.hidden = false;
  status.textContent = "Encoding preview…";
  try {
    const blob = await creditRaster(canvas, options);
    downloadBlob(blob, basename + "." + rasterFormats[options.rasterFormat].extension);
    status.textContent = "Preview downloaded.";
  } catch (error) {
    status.textContent = "Preview export failed. " + error.message;
  }
});

byId("export-native").addEventListener("click", async () => {
  if (exportingNative || !canRenderNative()) return;
  const status = byId("export-status");
  const button = byId("export-native");
  const suffix = dataset.xray ? "-native" : dataset.hybrid ? "-8k"
    : (selected === dataset.luminanceLayer ? "-vis" : "") + "-native-8k";
  const options = creditPanel.state();
  const format = rasterFormats[options.rasterFormat];
  const filename = dataset.slug + suffix + "." + format.extension;
  exportingNative = true;
  button.disabled = true;
  status.hidden = false;
  try {
    const frame = currentNativeRender(readNativeBytes, true);
    const output = document.createElement("canvas");
    const draw = nativeStripDrawer(output, frame);
    for (let row = 0; row < frame.height; row += frame.stripRows) {
      const count = Math.min(frame.stripRows, frame.height - row);
      status.textContent = "Rendering native · " + Math.round(100 * row / frame.height) + "%";
      draw(row, count, await frame.render(row, count));
      await new Promise(resolve => setTimeout(resolve, 0));
    }
    if (frame.magnetic && frame.selected < 0) {
      status.textContent = "Drawing native magnetic field…";
      await new Promise(resolve => setTimeout(resolve, 0));
      const ctx = output.getContext("2d");
      ctx.save();
      ctx.setTransform(1, 0, 0, 1, 0, 0);
      ctx.translate(output.width / 2, output.height / 2);
      ctx.rotate(frame.turns * Math.PI / 2);
      if (frame.mirrored) ctx.scale(-1, 1);
      ctx.translate(-frame.width / 2, -frame.height / 2);
      drawMagnetism(ctx, frame.magnetic, frame.settings, frame.width, frame.height);
      ctx.restore();
    }
    status.textContent = "Encoding native " + format.label + "…";
    const blob = await creditRaster(output, options);
    downloadBlob(blob, filename);
    const size = options.includeCredit && options.credit ? signatureGeometry(options.credit, output.width, output.height) : output;
    status.textContent = size.width.toLocaleString() + " × " + size.height.toLocaleString() + " " + format.label + " downloaded.";
  } catch (error) {
    status.textContent = "Native export failed. " + error.message;
  } finally {
    exportingNative = false;
    button.disabled = false;
  }
});

function openLayerPanel(index) {
  setPainting(false);
  openLayer = index;
  const row = layerRows.find(layer=>layer.index===index);
  inspector.hidden = !row;
  if (!row) {
    byId("layers").append(inspector);
    syncLayerList();
    return;
  }
  row.slot.append(inspector);
  const bands = row.index === 0
    ? dataset.layers.filter((band,i)=>!dataset.hybrid || (band.channel ?? i) < 4)
    : dataset.layers.filter((band,i)=>(band.channel ?? i) === row.channel);
  const picker = byId("inspect-band");
  picker.replaceChildren(new Option("Show composite", -1));
  bands.forEach((band,i)=>picker.add(new Option(band.filter,band.channel ?? i)));
  picker.value = [...picker.options].some(option=>+option.value===selected) ? selected : -1;
  byId("inspect-field").hidden = !bands.length;
  syncMaskControls();
  syncLayerList();
}

byId("inspect-band").addEventListener("change",event=>{
  setPainting(false);
  selected = Number(event.target.value);
  comparing = false;
  schedule();
});

function syncLayerList() {
  for (const row of layerRows) {
    row.toggle.checked = composite[row.index].visible !== false;
    row.button.setAttribute("aria-expanded", row.index === openLayer);
    row.button.classList.toggle("expanded", row.index === openLayer);
  }
}

function arrangeLayerRows() {
  const container = byId("layers");
  const topFirst = layerOrder.toReversed();
  const sources = layerRows.filter(row => row.index >= 4);
  for (const [position, index] of topFirst.entries()) {
    const layer = layerRows.find(row => row.index === index);
    if (layer.up) {
      layer.up.disabled = position === 0;
      layer.down.disabled = position === topFirst.length - 1;
    }
    container.append(layer.row);
    if (index === 0) container.append(...sources.map(source => source.row));
  }
}

function moveLayer(index, position) {
  if (position < 0 || position >= layerOrder.length || layerOrder[position] === index) return;
  endMaskStroke();
  const focused = document.activeElement;
  const next = layerOrder.filter(layer => layer !== index);
  next.splice(position, 0, index);
  layerOrder = next;
  selected = -1;
  byId("inspect-band").value = "-1";
  comparing = false;
  arrangeLayerRows();
  const layer = layerRows.find(row => row.index === index);
  if (focused === layer.up || focused === layer.down) {
    const replacement = focused === layer.up ? layer.down : layer.up;
    (focused.disabled ? replacement : focused).focus({ preventScroll:true });
  }
  schedule();
  commit();
}

function addLayerOrdering(row, title, layer) {
  const controls = document.createElement("div");
  controls.className = "layer-order";
  const createMoveButton = (label, arrow, direction) => {
    const button = document.createElement("button");
    button.type = "button";
    button.textContent = arrow;
    button.title = "Move " + layer.title + " " + label;
    button.setAttribute("aria-label", button.title);
    button.addEventListener("click", () => moveLayer(layer.index, layerOrder.indexOf(layer.index) + direction));
    controls.append(button);
    return button;
  };
  const up = createMoveButton("up", "↑", 1);
  const down = createMoveButton("down", "↓", -1);
  row.append(controls);

  title.draggable = true;
  title.addEventListener("dragstart", event => {
    draggedLayer = layer.index;
    event.dataTransfer.effectAllowed = "move";
    event.dataTransfer.setData("text/plain", layer.title);
  });
  title.addEventListener("dragend", () => { draggedLayer = null; });
  title.addEventListener("dragover", event => {
    if (draggedLayer === null || draggedLayer === layer.index) return;
    event.preventDefault();
    event.dataTransfer.dropEffect = "move";
    title.classList.add("layer-drop-target");
  });
  title.addEventListener("dragleave", () => title.classList.remove("layer-drop-target"));
  title.addEventListener("drop", event => {
    title.classList.remove("layer-drop-target");
    if (draggedLayer === null || draggedLayer === layer.index) return;
    event.preventDefault();
    moveLayer(draggedLayer, layerOrder.indexOf(layer.index));
    draggedLayer = null;
  });
  return { up, down };
}

function loadLayerButtons() {
  const container = byId("layers");
  inspector.hidden = true;
  container.replaceChildren(inspector);
  draggedLayer = null;
  byId("layer-order-hint").hidden = !dataset.hybrid;
  const layers = [{
    index:0, title:dataset.hybrid ? "Hybrid optical + IR" : "Optical composite", channel:3, color:"#f5edcb",
  }];
  if (dataset.hybrid || dataset.layers.length > 1) {
    dataset.layers.forEach((band,i) => {
      const channel = band.channel ?? i;
      if (channel < 4) layers.push({ index:4+channel, title:band.filter, channel, color:band.color });
    });
  }
  if (dataset.hybrid) {
    if (!dataset.xray) layers.push({index:1,title:"Diffuse radio",channel:4,color:"#73d9e5",detail:"15″"});
    layers.push({index:2,title:dataset.xray ? "MeerKAT radio" : "Jet radio",channel:5,color:"#77a8ff",detail:dataset.magnetic ? "4″" : "7.4″"});
    if (dataset.xray) layers.push({index:3,title:"Chandra gas",channel:7,color:"#ff8f4f",detail:dataset.magnetic ? "2022 ACIS-I" : "0.5–2.0 keV"});
  }
  layerRows = layers.map(layer => {
    const row = document.createElement("div");
    row.className = "layer-row";
    row.classList.toggle("layer-source", layer.index >= 4);
    const toggle = document.createElement("input");
    toggle.type = "checkbox";
    toggle.setAttribute("aria-label","Show "+layer.title);
    toggle.addEventListener("change", () => {
      composite[layer.index].visible = toggle.checked;
      selected = -1;
      comparing = false;
      setPainting(false);
      schedule();
    });
    const button = document.createElement("button");
    button.type = "button";
    button.dataset.history = "";
    const dot = document.createElement("span");
    dot.className = "swatch";
    dot.style.setProperty("--band",layer.color);
    button.append(dot,layer.title);
    if (layer.detail) {
      const detail = document.createElement("small");
      detail.textContent = layer.detail;
      button.append(detail);
    }
    const slot = document.createElement("div");
    slot.className = "layer-slot";
    button.addEventListener("click",()=>openLayerPanel(openLayer===layer.index ? null : layer.index));
    row.append(toggle, button);
    const ordering = dataset.hybrid && layer.index < 4 ? addLayerOrdering(row, button, layer) : {};
    row.append(slot);
    return { ...layer, row, toggle, button, slot, ...ordering };
  });
  arrangeLayerRows();
  syncLayerList();
}

function setLink(id, url, name) {
  const link = byId(id);
  link.hidden = !url;
  if (url) link.href = url;
  if (name) link.textContent = name;
}

function activate(next, { metadata, pixels, patch, savedComposite, startingGrade, savedHistory, exposureSources }) {
  const channels = metadata.xray ? xrayHybridChannels : metadata.hybrid ? hybridChannels : metadata.luminanceLayer === undefined ? 3 : 4;
  if (pixels.length !== metadata.width * metadata.height * channels) throw new Error("Unexpected observation size.");
  setPainting(false);
  if (dataset && key !== next) commit();
  key = next;
  dataset = metadata;
  creditPanel.restore(startingGrade, metadata.target, next);
  previewBytes = cacheNativeBytes(readNativeBytes);
  const radioTab = tabs.find((button) => button.dataset.panel === "radio");
  const xrayTab = tabs.find(button => button.dataset.panel === "xray");
  const gradientTab = tabs.find(button => button.dataset.panel === "gradient");
  xrayTab.hidden = !dataset.xray;
  gradientTab.hidden = !dataset.xray;
  tabs.find(button => button.dataset.panel === "magnetism").hidden = !dataset.magnetic;
  radioTab.hidden = !dataset.hybrid;
  setPanel("tone");
  for (const id of gradientRadioControls) controls[id].closest("label").hidden = !dataset.xray;
  controls.plasmaHue.closest("label").hidden = Boolean(dataset.xray);
  const clearLayer = { opacity:100, mode:"screen", inverted:false, maskOpacity:100, pixels:null };
  const normalChannelLayer = { opacity:100, mode:"normal", inverted:false, maskOpacity:100, pixels:null };
  const sourceLayers = Array.from({ length:4 }, () => ({ ...normalChannelLayer }));
  const xrayLayer = dataset.xray ? { ...clearLayer, mode: savedComposite?.[3] ? "screen" : pigmentMode } : clearLayer;
  const layers = [...defaultLayers(), xrayLayer, ...sourceLayers];
  layerOrder = dataset.hybrid ? normalizeLayerOrder(startingGrade?.layerOrder, dataset.xray) : [0];
  composite = layers
    .map((layer,index) => {
      const saved = savedComposite?.[index];
      return saved ? { ...layer, ...saved, pixels: saved.pixels?.length === dataset.width*dataset.height ? saved.pixels : null } : { ...layer };
    });
  byId("gradient-layer").value = "radio";
  paletteEdits = {};
  openLayer = null;
  cleanup = true;
  byId("cleanup").setAttribute("aria-pressed",cleanup);
  controls.starCrispness.closest("label").hidden = !dataset.hybrid;
  controls.opticalHighlightStrength.closest("label").hidden = !dataset.xray;
  controls.opticalHighlightThreshold.closest("label").hidden = !dataset.xray;
  byId("detail-title").textContent = dataset.hybrid ? "Galaxy halo lift" : "Faint detail";
  byId("highlights-title").textContent = dataset.hybrid ? "Highlight roll-off" : "Highlights";
  byId("color-title").textContent = dataset.hybrid ? "Saturation" : "Color strength";
  planes = pixels;
  exposureReview?.destroy();
  exposureView = null;
  const host = byId("exposure-review");
  host.hidden = !exposureSources;
  byId("review-zoom-in").hidden = byId("review-zoom-out").hidden = !exposureSources;
  exposureReview = exposureSources && mountExposureReview({
    host, project: metadata.slug, sources: exposureSources, width: metadata.width, height: metadata.height,
    onFrame(view) {
      exposureView = view;
      planes = view?.pixels ?? pixels;
      selected = -1;
      schedule();
    },
    onCommit: commit,
  });
  repairs = patch;
  byId("cleanup").hidden = !repairs;
  base = { ...defaults, detail: dataset.balancedDetail ?? defaults.detail,
    ...(dataset.xray && startingGrade?.settings ? startingGrade.settings : {}) };
  delete base.xrayHue;
  delete base.xrayOpacity;
  baselines = {
    balanced: base,
    deep: { ...base, sky: -9, detail: Math.min(95, base.detail + 14), highlights: 69, color: 106 },
    soft: { ...base, sky: 7, detail: Math.max(0, base.detail - 13), highlights: 80, color: 79 },
  };
  selected = -1;
  comparing = false;
  const startingSettings = linkedGrade(key) ?? startingGrade?.settings ?? base;
  assign(startingSettings);
  migrateXrayGrade(startingSettings);
  scratch.width = dataset.width;
  scratch.height = dataset.height;
  frame = scratchContext.createImageData(dataset.width, dataset.height);
  toneBase = new Uint8ClampedArray(frame.data.length);
  toneSuite.restore(startingGrade?.toneSuite);
  byId("tone-suite").hidden = false;
  byId("target").textContent = dataset.target;
  byId("subtitle").textContent = dataset.subtitle;
  byId("status").textContent = dataset.width.toLocaleString() + " × " + dataset.height.toLocaleString() + " working pixels · " + dataset.note;
  setLink("source", dataset.source);
  setLink("reference", dataset.reference, dataset.referenceLabel ?? "Hubble reference");
  loadLayerButtons();
  rebuildGradients();
  byId("rgb").textContent = dataset.layers.length === 1 ? "Mono" : "RGB";
  resetFrame();
  canvas.classList.add("ready");
  byId("loading").hidden = true;
  stage.setAttribute("aria-busy", "false");
  document.querySelectorAll("[data-needs-image]").forEach((element) => { element.disabled = false; });
  for (const id of ["color", "warmth", "tint", "red", "green", "blue"]) controls[id].disabled = dataset.layers.length === 1;
  history = histories.get(key) ?? savedHistory ?? { states:[], index:-1 };
  histories.set(key,history);
  const saved = history.states[history.index];
  if (saved) {
    applySnapshot(saved);
  } else recordEdit(history,snapshot());
  syncHistoryButtons();
  render();
}

async function asset(path, options) {
  const response = await fetch(path, options);
  if (!response.ok) throw new Error(path + " returned HTTP " + response.status);
  return response;
}

function linkedGrade(key) {
  const params = new URLSearchParams(window.location.search);
  if (params.get("target") !== key) return;
  const encoded = params.get("grade");
  if (!encoded) return;
  const fields = hybridObservations.has(key) ? [
    ...definitions.tone, ...definitions.palette,
    ...definitions.radio.filter(([id]) => !gradientRadioControls.includes(id)),
    ...(key === jetCloseup ? [
      ["xrayOpacity", "", 0, 100], definitions.xray[0], ["xrayHue", "", -180, 180],
      ...definitions.xray.filter(([id]) => id !== "xrayGamma" && id !== "xrayRolloff"),
    ] : []),
  ]
    : [...definitions.tone.filter(([id]) => id !== "starCrispness"), ...definitions.palette];
  const entries = encoded.split(",");
  // Earlier links carried a jet-detail value between compression and hue.
  if (key !== jetCloseup && hybridObservations.has(key) && entries.length === fields.length + 1) entries.splice(entries.length - 2, 1);
  const originalXrayControlCount = 2;
  const addedXrayControls = fields.filter(([id]) => id.startsWith("xray")).length - originalXrayControlCount;
  const hasOriginalXrayControls = key === jetCloseup && entries.length === fields.length - addedXrayControls;
  const linkedFields = hasOriginalXrayControls ? fields.slice(0, entries.length) : fields;
  if (entries.length !== linkedFields.length || entries.some((entry) => !/^-?\d+$/.test(entry))) return;
  if (linkedFields.some(([, , min, max], i) => Number(entries[i]) < min || Number(entries[i]) > max)) return;
  return Object.fromEntries(linkedFields.map(([id], i) => [id, Number(entries[i])]));
}

function readRepairs(bytes, pixelCount, channels = 5) {
  const stride = channels + 1;
  const words = new Uint32Array(bytes);
  if (words.length % stride) throw new Error("Unexpected display repair size.");
  const floats = new Float32Array(bytes);
  const indices = new Uint32Array(words.length / stride);
  const values = new Float32Array(indices.length * channels);
  for (let i = 0; i < indices.length; i++) {
    const offset = i * stride;
    const index = words[offset];
    if (index >= pixelCount || (i && index <= indices[i - 1])) throw new Error("Invalid display repair position.");
    indices[i] = index;
    values.set(floats.subarray(offset + 1, offset + stride), i * channels);
  }
  return { indices, values };
}

/* ---------- Grade files: the whole look in one portable JSON ---------- */
const toBase64 = (bytes) => { let s = ""; for (let i = 0; i < bytes.length; i += 0x8000) s += String.fromCharCode(...bytes.subarray(i, i + 0x8000)); return btoa(s); };
const fromBase64 = (text) => Uint8Array.from(atob(text), (c) => c.charCodeAt(0));

function gradeDocument() {
  const state = snapshot();
  return {
    format: "lightfield-grade", version: 2, target: key, title: dataset?.target, savedAt: new Date().toISOString(),
    gradientLibrary: savedGradients,
    state: { ...state, painting: false,
      layers: state.layers.map(({ pixels, ...layer }) => ({ ...layer, pixels: pixels ? toBase64(pixels) : null })) },
  };
}

function useGradientLibrary(library) {
  if (!Array.isArray(library) || !library.length) return;
  const records = library.map((entry) => gradientRecord(entry.name, entry));
  if (savedGradients.length) return; // a visitor's own library wins
  savedGradients = records;
  try { if (!localStorage.getItem(gradientLibraryKey)) localStorage.setItem(gradientLibraryKey, JSON.stringify(records)); } catch {}
  refreshGradientMenu();
}

// "Save Tile Grade" files (version 1: settings, layers with base64 masks, palette edits)
// load too, folded into a full studio state.
function tileGradeDocument(doc) {
  const { version, target, settings, layers, layerOrder, paletteEdits, maskSize, cleanup, turns, mirrored, ...credit } = doc;
  return {
    format: "lightfield-grade", target,
    state: {
      ...snapshot(), ...credit, settings, paletteEdits: paletteEdits ?? {}, painting: false,
      layers: layers.map(({ mask, ...layer }) => ({ ...layer, pixels: mask ?? null })),
      layerOrder, cleanup: Boolean(cleanup), turns: turns ?? 0, mirrored: Boolean(mirrored),
    },
  };
}

function applyGradeDocument(doc) {
  if (doc?.version === 1 && doc.settings && Array.isArray(doc.layers) && !doc.format) doc = tileGradeDocument(doc);
  if (doc?.format !== "lightfield-grade" || !doc.state) throw new Error("This is not a coadd grade file.");
  useGradientLibrary(doc.gradientLibrary);
  const size = dataset.width * dataset.height;
  const state = { ...doc.state, layers: doc.state.layers.map(({ pixels, ...layer }) => {
    const mask = typeof pixels === "string" ? fromBase64(pixels) : null;
    return { ...layer, pixels: mask && mask.length === size ? mask : null };
  }) };
  wavelengthPalette.value = state.settings?.wavelengthPalette ?? 1;
  applySnapshot(state);
  commit();
}

byId("grade-save").addEventListener("click", () => {
  const blob = new Blob([JSON.stringify(gradeDocument())], { type: "application/json" });
  downloadBlob(blob, (key || "lightfield") + ".grade.json");
});
byId("grade-load").addEventListener("click", () => byId("grade-file").click());
byId("grade-file").addEventListener("change", async () => {
  const file = byId("grade-file").files[0];
  byId("grade-file").value = "";
  if (!file) return;
  try {
    const doc = JSON.parse(await file.text());
    if (doc.target && doc.target !== key && doc.target !== dataset?.slug && [...picker.options].some((o) => o.value === doc.target && !o.disabled)) {
      pendingGrade = doc;
      picker.value = doc.target;
      await choose(doc.target);
    } else applyGradeDocument(doc);
    byId("history-status").textContent = "Grade loaded: " + file.name;
  } catch (error) {
    byId("history-status").textContent = "Could not load that grade. " + error.message;
  }
});

byId("grade-match")?.addEventListener("click", () => byId("grade-match-file")?.click());
byId("grade-match-file")?.addEventListener("change", async () => {
  const file = byId("grade-match-file").files[0];
  byId("grade-match-file").value = "";
  if (!file || !planes || !dataset) return;
  const statusEl = byId("history-status");
  statusEl.textContent = "Matching grade to " + file.name + "…";
  try {
    const refStats = await extractReferenceStatsFromFile(file);
    const totalPixels = dataset.width * dataset.height;
    const pixelStride = Math.max(1, Math.floor(totalPixels / 3200));
    const sampleCount = Math.ceil(totalPixels / pixelStride);
    const sampleBuf = new Uint8ClampedArray(sampleCount * 4);
    const current = values();
    const layers = composite;
    const mono = dataset.layers.length === 1;
    const independentLuminance = dataset.luminanceLayer !== undefined;
    const bounds = Object.fromEntries(
      Object.values(definitions).flat().map(([id, , min, max]) => [id, { min, max }])
    );

    const renderSample = (cand) => {
      if (dataset.hybrid) {
        const grade = dataset.xray
          ? makeWavelengthGrade(cand, layers, 2, layerOrder)
          : makeHybridGrade(cand, layers, layerOrder);
        const paint = dataset.xray ? paintWavelength : paintHybrid;
        const stride = dataset.xray ? xrayHybridChannels : hybridChannels;
        for (let s = 0, p = 0; p < totalPixels; s++, p += pixelStride) {
          paint(sampleBuf, s * 4, planes, p * stride, grade, -1);
        }
      } else {
        const grade = makeGrade(cand, dataset.skyStep);
        const stride = independentLuminance ? 4 : 3;
        for (let s = 0, p = 0; p < totalPixels; s++, p += pixelStride) {
          const off = p * stride;
          const light = independentLuminance ? planes[off + dataset.luminanceLayer] : undefined;
          paintPixel(
            sampleBuf, s * 4, grade, planes[off], planes[off + 1], planes[off + 2],
            light, independentLuminance ? 0.022 : 0.0001, mono ? 0 : 1
          );
        }
      }
      return sampleBuf;
    };

    const { matchedSettings, beforeLoss, afterLoss } = solveGradeMatch({
      refStats,
      currentSettings: current,
      renderSample,
      bounds,
      allowColor: !mono,
    });
    for (const [id, val] of Object.entries(matchedSettings)) {
      if (controls[id]) controls[id].value = String(val);
    }
    render();
    commit();
    statusEl.textContent = `Matched grade to ${file.name} (delta ${beforeLoss.toFixed(1)} → ${afterLoss.toFixed(1)}; sliders live & undoable).`;
  } catch (error) {
    statusEl.textContent = "Could not match reference image. " + error.message;
  }
});
let pendingGrade = null;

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
    const hybrid = hybridObservations.has(next);
    const folder = next === "eso300-014" || hybrid
      ? dataRoot + next + "/" : dataRoot;
    const [metadata, bytes, repairBytes, savedComposite, startingGrade, savedHistory, publishedGrade] = await Promise.all([
      asset(folder + "observation.json").then((response) => response.json()),
      asset(folder + "observation.f32", { cache: "no-cache" }).then((response) => response.arrayBuffer()),
      next === "eso300-014" || (hybrid && next !== galacticCenter)
        ? fetch(folder + (hybrid ? "optical-repair-preview.bin" : "display-repair.bin"))
          .then((response) => response.ok ? response.arrayBuffer() : null)
        : null,
      hybrid ? loadLayers(next).catch(() => null) : null,
      (wideRelicFrames.has(next) || next === jetCloseup || next === galacticCenter) ? asset(folder + "starting-grade.json").then((response) => response.json()) : null,
      loadEditHistory(next).catch(() => null),
      next === galacticCenter ? null : fetch(folder + "published.grade.json").then((response) => response.ok ? response.json() : null).catch(() => null),
    ]);
    const patch = repairBytes
      ? readRepairs(repairBytes, metadata.width * metadata.height, metadata.hybrid ? 2 : 5) : undefined;
    const layers = savedComposite ?? startingGrade?.layers.map(({ mask, ...layer }) => ({
      ...layer, pixels: mask ? Uint8Array.from(atob(mask), (byte) => byte.charCodeAt(0)) : null,
    }));
    if (request !== token) return;
    activate(next, { metadata, pixels: new Float32Array(bytes), patch, savedComposite: layers, startingGrade, savedHistory });
    // A visitor with no saved work of their own opens on the published grade.
    const grade = pendingGrade ?? (!savedHistory?.states?.length ? publishedGrade : null);
    pendingGrade = null;
    if (grade) applyGradeDocument(grade);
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
    histories.delete("local");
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

async function openLocalFiles({ files, rootName }) {
  const token = ++request;
  const loading = byId("loading");
  stage.setAttribute("aria-busy", "true");
  loading.textContent = "Inspecting local folder…";
  loading.hidden = false;
  try {
    const result = await importLocalFolder(files, rootName, {
      readRepairs,
      onProgress: (text) => { if (request === token) loading.textContent = text; },
    });
    if (request !== token) return;
    if (result.kind === "grade") {
      loading.hidden = true;
      stage.setAttribute("aria-busy", "false");
      if (result.doc.target && result.doc.target !== key && result.doc.target !== dataset?.slug &&
          [...picker.options].some((o) => o.value === result.doc.target && !o.disabled)) {
        pendingGrade = result.doc;
        picker.value = result.doc.target;
        await choose(result.doc.target);
      } else {
        applyGradeDocument(result.doc);
      }
      byId("history-status").textContent = "Grade loaded: " + result.file.name;
      return;
    }
    histories.delete("local");
    localObservation = result.observation;
    const localOption = picker.querySelector('[value="local"]');
    localOption.textContent = "Local · " + result.label;
    localOption.hidden = false;
    picker.value = "local";
    activate("local", result.observation);
    if (result.observation.publishedGrade) applyGradeDocument(result.observation.publishedGrade);
    byId("history-status").textContent = result.observation.readBytes
      ? "Local folder loaded (native full-res export enabled)."
      : "Local folder loaded.";
  } catch (error) {
    if (request !== token) return;
    stage.setAttribute("aria-busy", "false");
    loading.textContent = "Could not open local folder. " + error.message;
  }
}

const folderInput = byId("folder-input");
byId("open-folder")?.addEventListener("click", () => folderInput?.click());
folderInput?.addEventListener("change", async () => {
  const picked = collectPickedFiles(folderInput.files);
  folderInput.value = "";
  if (picked.files.size) await openLocalFiles(picked);
});

const dropOverlay = byId("drop-overlay");
let dragDepth = 0;
const hasFiles = (event) => [...(event.dataTransfer?.types ?? [])].includes("Files");
window.addEventListener("dragenter", (event) => {
  if (!hasFiles(event)) return;
  event.preventDefault();
  dragDepth++;
  if (dropOverlay) dropOverlay.hidden = false;
});
window.addEventListener("dragover", (event) => {
  if (!hasFiles(event)) return;
  event.preventDefault();
  if (event.dataTransfer) event.dataTransfer.dropEffect = "copy";
});
window.addEventListener("dragleave", (event) => {
  if (!hasFiles(event)) return;
  dragDepth = Math.max(0, dragDepth - 1);
  if (dragDepth === 0 && dropOverlay) dropOverlay.hidden = true;
});
window.addEventListener("drop", async (event) => {
  if (!hasFiles(event)) return;
  event.preventDefault();
  dragDepth = 0;
  if (dropOverlay) dropOverlay.hidden = true;
  const dropped = await collectDroppedFiles(event.dataTransfer);
  if (dropped.files.size) await openLocalFiles(dropped);
});

if (document.body.hasAttribute("data-local-only")) {
  picker.hidden = true;
  for (const option of picker.options) option.disabled = option.value !== "local";
  byId("target").textContent = "Studio";
  byId("subtitle").textContent = "Files stay on this machine.";
  byId("loading").textContent = "Open a FITS file or drop a project folder.";
  byId("source").hidden = true;
  byId("reference").hidden = true;
  stage.setAttribute("aria-busy", "false");
} else {
  const initialTarget = document.body.dataset.fixedTarget
    ?? new URLSearchParams(window.location.search).get("target")
    ?? document.body.dataset.defaultTarget;
  picker.value = initialTarget === "eso300-014" || hybridObservations.has(initialTarget) ? initialTarget : "sombrero";
  choose(picker.value);
}
