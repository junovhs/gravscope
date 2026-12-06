import { buildAttributionText, buildAutoCredit, drawCreditBar } from "./core/credit";
import { DEMO_DATASETS } from "./core/demos";
import { parseFitsFile, parseStoredFits } from "./core/fits";
import { applyPaletteToLayers, BLEND_MODE_CHOICES, PALETTES, renderComposite } from "./core/palettes";
import { embedRecipeInPng, extractRecipeFromPng, parseRecipeJson } from "./core/png-recipe";
import { isPresetConnected, loadSavedPresets, savePresetFromRecipe, type SavedPreset } from "./core/preset-store";
import {
  asBlendMode,
  buildBundleFromFileMap,
  collectFolderFilesFromDrop,
  collectFolderFilesFromInput,
  COLORMAP_CHOICES,
  colormapToRgb,
  manifestCreditToConfig,
  overlayKindToBandRole,
  type StoredProjectBundle,
} from "./core/project-bundle";
import { createProjectStore } from "./core/project-store";
import { autoBalanceLayers, buildPreviewPlane, computeLayerStats, DEFAULT_GRADE } from "./core/stretch";
import type { BlendMode, CreditConfig, FitsPlane, GradeParams, LayerState, PaletteId, StudioRecipe } from "./core/types";
import { pixelToSky, reprojectPlaneToReference } from "./core/wcs";

interface Snapshot {
  grade: GradeParams;
  credit: CreditConfig;
  layerOrder: string[];
  layers: Array<{
    id: string;
    visible: boolean;
    solo: boolean;
    opacity: number;
    gain: number;
    blackOffset: number;
    blendMode: BlendMode;
    colormap?: string;
    color: [number, number, number];
    maskOpacity?: number;
    maskInverted?: boolean;
    mask?: Float32Array;
  }>;
}

type SliderSpec = { key: keyof GradeParams; label: string; min: number; max: number; step: number; unit?: string };

const TONE_SLIDERS: SliderSpec[] = [
  { key: "exposure", label: "Exposure", min: -2, max: 2, step: 0.05, unit: " EV" },
  { key: "sky", label: "Sky Black Point", min: -1, max: 2.5, step: 0.05, unit: " σ" },
  { key: "faintDetail", label: "Faint Detail (asinh)", min: 0, max: 100, step: 1 },
  { key: "midtones", label: "Midtones", min: -50, max: 50, step: 1 },
  { key: "contrast", label: "Contrast", min: -50, max: 50, step: 1 },
  { key: "highlights", label: "Highlight Roll-off", min: 0, max: 100, step: 1 },
];

const COLOR_SLIDERS: SliderSpec[] = [
  { key: "saturation", label: "Saturation", min: 0, max: 180, step: 1, unit: "%" },
  { key: "warmth", label: "Warmth", min: -50, max: 50, step: 1 },
  { key: "tint", label: "Tint", min: -50, max: 50, step: 1 },
  { key: "scnrGreen", label: "SCNR Green Tame", min: 0, max: 100, step: 1, unit: "%" },
];

const THERMAL_SLIDERS: SliderSpec[] = [
  { key: "thermalFloor", label: "Thermal Floor", min: -2, max: 5, step: 0.1, unit: " σ" },
  { key: "thermalGamma", label: "Thermal Gamma", min: 45, max: 180, step: 1 },
  { key: "thermalSaturation", label: "Thermal Saturation", min: 0, max: 160, step: 1, unit: "%" },
  { key: "thermalCore", label: "Lava Core Glow", min: 0, max: 100, step: 1 },
];

const RADIO_SLIDERS: SliderSpec[] = [
  { key: "radioFloor", label: "Radio Floor", min: -2, max: 5, step: 0.1, unit: " σ" },
  { key: "radioGamma", label: "Radio Gamma", min: 45, max: 180, step: 1 },
  { key: "radioSaturation", label: "Radio Saturation", min: 0, max: 160, step: 1, unit: "%" },
  { key: "radioSpine", label: "Jet Spine Contrast", min: -45, max: 70, step: 1 },
];

const XRAY_SLIDERS: SliderSpec[] = [
  { key: "xrayFloor", label: "X-ray Floor", min: -2, max: 5, step: 0.1, unit: " σ" },
  { key: "xrayGamma", label: "X-ray Gamma", min: 45, max: 180, step: 1 },
  { key: "xraySaturation", label: "X-ray Saturation", min: 0, max: 160, step: 1, unit: "%" },
  { key: "xrayContrast", label: "Gas Contrast", min: -50, max: 50, step: 1 },
];

const $ = <T extends HTMLElement>(id: string): T => document.getElementById(id) as T;

const canvas = $<HTMLCanvasElement>("render-canvas");
const ctx = canvas.getContext("2d")!;
const histCanvas = $<HTMLCanvasElement>("hist-canvas");
const histCtx = histCanvas.getContext("2d")!;

const projectStore = createProjectStore();

let planes: FitsPlane[] = [];
let activeDemoId: string | undefined = DEMO_DATASETS[0].id;
let activeProjectId: string | undefined;
let activePresetId: string | undefined;
let pendingReconnectPreset: SavedPreset | null = null;
let storedProjects: StoredProjectBundle[] = [];
let savedPresets: SavedPreset[] = loadSavedPresets();
let referenceIndex = 0;
let projectSaveTimer: number | null = null;
let layers: LayerState[] = [];
let grade: GradeParams = { ...DEFAULT_GRADE };
let credit: CreditConfig = { enabled: true, showPreview: true, title: "", subtitle: "", dataCredit: "", processor: "Processed in Lightfield" };
let compareLinear = false;
let actualSizeView = false;
let histLog = true;
let lastHistogram: Uint32Array = new Uint32Array(256);
let activePanel = "tone";
let openLayerId: string | null = null;
let maskBrushLayerId: string | null = null;
let maskBrushSize = 28;
let paintingMask = false;
let draggedLayerId: string | null = null;
let rafPending = false;
let nativeRefineTimer: number | null = null;

const undoStack: Snapshot[] = [];
const redoStack: Snapshot[] = [];

function rgbToHex([r, g, b]: [number, number, number]): string {
  const h = (v: number): string => Math.round(Math.max(0, Math.min(1, v)) * 255).toString(16).padStart(2, "0");
  return `#${h(r)}${h(g)}${h(b)}`;
}

function hexToRgb(hex: string): [number, number, number] {
  const clean = hex.replace("#", "");
  return [
    parseInt(clean.slice(0, 2), 16) / 255,
    parseInt(clean.slice(2, 4), 16) / 255,
    parseInt(clean.slice(4, 6), 16) / 255,
  ];
}

function takeSnapshot(): Snapshot {
  return {
    grade: { ...grade },
    credit: { ...credit },
    layerOrder: layers.map((l) => l.id),
    layers: layers.map((l) => ({
      id: l.id,
      visible: l.visible,
      solo: l.solo,
      opacity: l.opacity,
      gain: l.gain,
      blackOffset: l.blackOffset,
      blendMode: l.blendMode,
      colormap: l.colormap,
      color: [...l.color] as [number, number, number],
      maskOpacity: l.maskOpacity,
      maskInverted: l.maskInverted,
      mask: l.mask ? new Float32Array(l.mask) : undefined,
    })),
  };
}

function pushUndo(): void {
  undoStack.push(takeSnapshot());
  if (undoStack.length > 50) undoStack.shift();
  redoStack.length = 0;
  syncUndoButtons();
}

function applySnapshot(snap: Snapshot): void {
  grade = { ...snap.grade };
  credit = { ...snap.credit };

  // Restore exact layer order
  const byId = new Map(layers.map((l) => [l.id, l]));
  const reordered: LayerState[] = [];
  for (const id of snap.layerOrder) {
    const found = byId.get(id);
    if (found) {
      reordered.push(found);
      byId.delete(id);
    }
  }
  for (const leftover of byId.values()) reordered.push(leftover);
  layers = reordered;

  for (const s of snap.layers) {
    const target = layers.find((l) => l.id === s.id);
    if (target) {
      target.visible = s.visible;
      target.solo = s.solo;
      target.opacity = s.opacity;
      target.gain = s.gain;
      target.blackOffset = s.blackOffset;
      target.blendMode = s.blendMode;
      target.colormap = s.colormap;
      target.color = [...s.color] as [number, number, number];
      target.maskOpacity = s.maskOpacity;
      target.maskInverted = s.maskInverted;
      target.mask = s.mask ? new Float32Array(s.mask) : undefined;
    }
  }
  syncUI();
  scheduleRender();
}

function syncUndoButtons(): void {
  $<HTMLButtonElement>("btn-undo").disabled = undoStack.length === 0;
  $<HTMLButtonElement>("btn-redo").disabled = redoStack.length === 0;
}

function alignAndBuildLayers(newPlanes: FitsPlane[], refIdx: number, palette: PaletteId): void {
  planes = newPlanes;
  referenceIndex = Math.max(0, Math.min(refIdx, planes.length - 1));
  const ref = planes[referenceIndex];

  layers = planes.map((plane) => {
    const { values, report } = reprojectPlaneToReference(plane, ref);
    const prev = buildPreviewPlane(values, ref.width, ref.height, 600);
    const stats = computeLayerStats(values);
    return {
      id: plane.id,
      plane,
      alignedValues: values,
      previewValues: prev.values,
      previewWidth: prev.width,
      previewHeight: prev.height,
      stats,
      alignment: report,
      visible: true,
      solo: false,
      role: plane.role,
      color: [1, 1, 1],
      opacity: 1,
      gain: 1,
      blackOffset: 0,
      blendMode: "screen",
    };
  });
  // Put overlay/emission layers on TOP of base optical layers by default (index 0 = top)
  layers.reverse();

  grade = { ...DEFAULT_GRADE, palette };
  applyPaletteToLayers(layers, palette);
  autoBalanceLayers(layers);
  credit = buildAutoCredit(layers);
  undoStack.length = 0;
  redoStack.length = 0;

  const alignedWcs = layers.filter((l) => l.alignment.status === "wcs-aligned").length;
  $("wcs-summary").textContent = ref.wcs
    ? alignedWcs > 0
      ? `WCS · ${alignedWcs + 1}/${layers.length} aligned`
      : "WCS Ref"
    : "Pixel Grid";

  syncUI();
  renderFrame();
}

function drawHistogram(hist: Uint32Array): void {
  lastHistogram = hist;
  const w = histCanvas.width;
  const h = histCanvas.height;
  histCtx.clearRect(0, 0, w, h);

  let peak = 1;
  for (let i = 1; i < 255; i++) {
    const v = histLog ? Math.log1p(hist[i]) : hist[i];
    if (v > peak) peak = v;
  }

  histCtx.fillStyle = "rgba(228, 169, 90, 0.72)";
  for (let i = 0; i < 256; i++) {
    const v = histLog ? Math.log1p(hist[i]) : hist[i];
    const barH = Math.min(h, Math.round((v / peak) * (h - 4)));
    histCtx.fillRect(i, h - barH, 1, barH);
  }
}

function scheduleRender(forceNative = false): void {
  if (nativeRefineTimer !== null) {
    window.clearTimeout(nativeRefineTimer);
    nativeRefineTimer = null;
  }
  if (forceNative) {
    renderFrame(true);
    return;
  }
  if (rafPending) return;
  rafPending = true;
  requestAnimationFrame(() => {
    rafPending = false;
    // Fast 600px LUT preview while actively dragging, then auto-refine to full native res 160ms after release!
    renderFrame(false);
    nativeRefineTimer = window.setTimeout(() => {
      nativeRefineTimer = null;
      renderFrame(true);
    }, 160);
  });
}

function renderFrame(useNative = actualSizeView): void {
  const ref = planes[referenceIndex];
  const firstLayer = layers[0];
  if (!ref || !firstLayer) return;

  const native = useNative || actualSizeView;
  const w = native ? ref.width : firstLayer.previewWidth;
  const h = native ? ref.height : firstLayer.previewHeight;
  if (canvas.width !== w || canvas.height !== h) {
    canvas.width = w;
    canvas.height = h;
  }

  const { rgba, histogram } = renderComposite(layers, w, h, grade, compareLinear, !native);
  const img = new ImageData(new Uint8ClampedArray(rgba), w, h);
  ctx.putImageData(img, 0, 0);

  // Live Credit / Signature preview directly on canvas
  if (credit.showPreview !== false) {
    drawCreditBar(ctx, w, h, { ...credit, enabled: true });
  }

  drawHistogram(histogram);

  const wcsCount = layers.filter((l) => l.alignment.status === "wcs-aligned").length;
  const resTag = native ? `native ${w} × ${h} px` : `fast preview ${w} × ${h} (refining to ${ref.width} × ${ref.height})`;
  $("status-readout").textContent = `${resTag} · ${layers.length} layer${layers.length === 1 ? "" : "s"}${wcsCount > 0 ? ` · ${wcsCount} auto-aligned via TAN WCS` : ""}`;
  scheduleProjectGradeSave();
}

function scheduleProjectGradeSave(): void {
  if (!activeProjectId) return;
  const projectId = activeProjectId;
  if (projectSaveTimer !== null) window.clearTimeout(projectSaveTimer);
  projectSaveTimer = window.setTimeout(() => {
    projectSaveTimer = null;
    const recipe = buildCurrentRecipe();
    void projectStore.updateRecipe(projectId, recipe).then(() => {
      const item = storedProjects.find((p) => p.id === projectId);
      if (item) item.savedRecipe = recipe;
    });
  }, 350);
}

function moveLayer(fromIdx: number, toIdx: number): void {
  if (toIdx < 0 || toIdx >= layers.length || fromIdx === toIdx) return;
  pushUndo();
  const [moved] = layers.splice(fromIdx, 1);
  layers.splice(toIdx, 0, moved);
  syncUI();
  scheduleRender();
}

function setActivePanel(panel: string): void {
  activePanel = panel;
  document.querySelectorAll<HTMLButtonElement>(".inst-tab").forEach((btn) => {
    btn.setAttribute("aria-pressed", String(btn.dataset.panel === panel));
  });
  for (const name of ["tone", "color", "thermal", "radio", "xray", "credit"]) {
    $(`panel-${name}`).hidden = name !== panel;
  }
}

function populateSliders(containerId: string, specs: SliderSpec[]): void {
  const box = $(containerId);
  box.innerHTML = "";
  for (const spec of specs) {
    const row = document.createElement("div");
    row.className = "slider-row";
    const val = Number(grade[spec.key]);
    row.innerHTML = `
      <div class="slider-head">
        <span>${spec.label}</span>
        <output>${val}${spec.unit ?? ""}</output>
      </div>
      <input type="range" min="${spec.min}" max="${spec.max}" step="${spec.step}" value="${val}" />
    `;
    const input = row.querySelector("input")!;
    const out = row.querySelector("output")!;
    input.addEventListener("pointerdown", () => pushUndo());
    input.addEventListener("input", () => {
      const n = Number(input.value);
      (grade as unknown as Record<string, number>)[spec.key] = n;
      out.textContent = `${n}${spec.unit ?? ""}`;
      scheduleRender();
    });
    box.appendChild(row);
  }
}

function syncUI(): void {
  syncUndoButtons();

  // Dynamic instrument tabs: show Thermal / Radio / X-ray whenever ANY project has those layers
  const hasThermal = layers.some((l) => l.overlayKind === "thermal" || l.colormap === "thermal-fire");
  const hasRadio = layers.some((l) => l.overlayKind === "radio" || l.role === "radio");
  const hasXray = layers.some((l) => l.overlayKind === "xray" || l.role === "xray");

  const tabThermal = document.querySelector<HTMLButtonElement>('.inst-tab[data-panel="thermal"]')!;
  const tabRadio = document.querySelector<HTMLButtonElement>('.inst-tab[data-panel="radio"]')!;
  const tabXray = document.querySelector<HTMLButtonElement>('.inst-tab[data-panel="xray"]')!;
  tabThermal.hidden = !hasThermal;
  tabRadio.hidden = !hasRadio;
  tabXray.hidden = !hasXray;

  if ((activePanel === "thermal" && !hasThermal) || (activePanel === "radio" && !hasRadio) || (activePanel === "xray" && !hasXray)) {
    activePanel = "tone";
  }
  setActivePanel(activePanel);

  // Palettes
  const pGrid = $("palette-grid");
  pGrid.innerHTML = "";
  for (const p of PALETTES) {
    const btn = document.createElement("button");
    btn.type = "button";
    btn.className = "palette-btn";
    btn.title = p.description;
    btn.textContent = p.name;
    btn.setAttribute("aria-pressed", String(grade.palette === p.id));
    btn.addEventListener("click", () => {
      pushUndo();
      grade.palette = p.id;
      applyPaletteToLayers(layers, p.id);
      syncUI();
      scheduleRender();
    });
    pGrid.appendChild(btn);
  }

  // Layers (index 0 = TOP layer, compact 1-line collapsed rows — click to expand properties)
  const list = $("layer-list");
  list.innerHTML = "";
  layers.forEach((layer, idx) => {
    const item = document.createElement("div");
    const isOpen = openLayerId === layer.id;
    item.className = isOpen ? "layer-item open" : "layer-item";
    item.draggable = true;

    const isMaskActive = maskBrushLayerId === layer.id;
    const defaultRamp =
      layer.overlayKind === "thermal"
        ? "thermal-fire"
        : layer.overlayKind === "xray"
        ? "crimson-xray"
        : layer.overlayKind === "radio"
        ? "cyan-ice"
        : "neutral";
    const selectedRamp = COLORMAP_CHOICES.some((c) => c.id === layer.colormap) ? layer.colormap! : defaultRamp;
    const maskOpacityPct = Math.round((layer.maskOpacity ?? 1) * 100);

    item.innerHTML = `
      <div class="layer-top">
        <input type="checkbox" class="l-vis" ${layer.visible ? "checked" : ""} title="Toggle layer visibility" />
        <input type="color" class="layer-swatch" value="${rgbToHex(layer.color)}" title="Layer color" />
        <button type="button" class="layer-name-btn" aria-expanded="${isOpen}" title="Click to edit layer properties">${layer.plane.label}</button>
        <span class="layer-order-btns">
          <button type="button" class="quiet-btn l-up" ${idx === 0 ? "disabled" : ""} title="Move layer up">↑</button>
          <button type="button" class="quiet-btn l-down" ${idx === layers.length - 1 ? "disabled" : ""} title="Move layer down">↓</button>
        </span>
      </div>
      ${isOpen ? `
        <div class="layer-drawer">
          <div class="layer-controls">
            <label>Blend mode
              <select class="l-blend">
                ${BLEND_MODE_CHOICES
                  .map((m) => `<option value="${m.id}" ${layer.blendMode === m.id ? "selected" : ""}>${m.label}</option>`)
                  .join("")}
              </select>
            </label>
            <label>Layer opacity (${Math.round(layer.opacity * 100)}%)
              <input type="range" class="l-op" min="0" max="1" step="0.02" value="${layer.opacity}" />
            </label>
            ${layer.isOverlay ? `
              <label>Floor (${layer.blackOffset.toFixed(1)} σ)
                <input type="range" class="l-floor" min="-2" max="5" step="0.1" value="${layer.blackOffset}" />
              </label>
              <label>Ramp
                <select class="l-ramp">
                  ${COLORMAP_CHOICES.map((c) => `<option value="${c.id}" ${selectedRamp === c.id ? "selected" : ""}>${c.label}</option>`).join("")}
                </select>
              </label>
            ` : ""}
            <label>Mask opacity (${maskOpacityPct}%)
              <input type="range" class="l-mask-op" min="0" max="1" step="0.02" value="${layer.maskOpacity ?? 1}" />
            </label>
            <label>Brush size (${maskBrushSize} px)
              <input type="range" class="l-brush-sz" min="4" max="120" step="2" value="${maskBrushSize}" />
            </label>
          </div>
          <div class="mask-bar">
            <button type="button" class="quiet-btn l-mask" aria-pressed="${isMaskActive}" title="Drag on canvas to mask (Shift+drag to reveal)">${isMaskActive ? "Done masking" : "Mask brush"}</button>
            <button type="button" class="quiet-btn l-mask-inv" aria-pressed="${Boolean(layer.maskInverted)}">Invert mask</button>
            <button type="button" class="quiet-btn l-mask-clr">Clear mask</button>
            <button type="button" class="quiet-btn l-solo" aria-pressed="${layer.solo}">${layer.solo ? "Unsolo" : "Solo"}</button>
          </div>
        </div>
      ` : ""}
    `;

    // Drag & drop reorder
    item.addEventListener("dragstart", () => {
      draggedLayerId = layer.id;
      item.classList.add("dragging");
    });
    item.addEventListener("dragend", () => {
      draggedLayerId = null;
      item.classList.remove("dragging");
    });
    item.addEventListener("dragover", (e) => {
      e.preventDefault();
      if (draggedLayerId && draggedLayerId !== layer.id) item.classList.add("drag-over");
    });
    item.addEventListener("dragleave", () => item.classList.remove("drag-over"));
    item.addEventListener("drop", (e) => {
      e.preventDefault();
      item.classList.remove("drag-over");
      if (!draggedLayerId || draggedLayerId === layer.id) return;
      const fromIdx = layers.findIndex((l) => l.id === draggedLayerId);
      const toIdx = layers.findIndex((l) => l.id === layer.id);
      if (fromIdx >= 0 && toIdx >= 0) moveLayer(fromIdx, toIdx);
    });

    item.querySelector<HTMLButtonElement>(".layer-name-btn")!.addEventListener("click", () => {
      openLayerId = isOpen ? null : layer.id;
      syncUI();
    });
    item.querySelector<HTMLButtonElement>(".l-up")!.addEventListener("click", () => moveLayer(idx, idx - 1));
    item.querySelector<HTMLButtonElement>(".l-down")!.addEventListener("click", () => moveLayer(idx, idx + 1));

    item.querySelector<HTMLInputElement>(".l-vis")!.addEventListener("change", (e) => {
      pushUndo();
      layer.visible = (e.target as HTMLInputElement).checked;
      scheduleRender();
    });
    const swatchEl = item.querySelector<HTMLInputElement>(".layer-swatch")!;
    swatchEl.addEventListener("pointerdown", () => pushUndo());
    swatchEl.addEventListener("input", (e) => {
      layer.color = hexToRgb((e.target as HTMLInputElement).value);
      scheduleRender();
    });

    if (isOpen) {
      item.querySelector<HTMLSelectElement>(".l-blend")!.addEventListener("change", (e) => {
        pushUndo();
        layer.blendMode = (e.target as HTMLSelectElement).value as BlendMode;
        scheduleRender();
      });
      const opEl = item.querySelector<HTMLInputElement>(".l-op")!;
      opEl.addEventListener("pointerdown", () => pushUndo());
      opEl.addEventListener("input", (e) => {
        layer.opacity = Number((e.target as HTMLInputElement).value);
        scheduleRender();
      });
      const floorInput = item.querySelector<HTMLInputElement>(".l-floor");
      if (floorInput) {
        floorInput.addEventListener("pointerdown", () => pushUndo());
        floorInput.addEventListener("input", (e) => {
          layer.blackOffset = Number((e.target as HTMLInputElement).value);
          scheduleRender();
        });
      }
      const rampSelect = item.querySelector<HTMLSelectElement>(".l-ramp");
      if (rampSelect) {
        rampSelect.addEventListener("change", (e) => {
          pushUndo();
          const ramp = (e.target as HTMLSelectElement).value;
          layer.colormap = ramp;
          layer.color = colormapToRgb(ramp, layer.overlayKind ?? "other");
          syncUI();
          scheduleRender();
        });
      }
      const maskOpEl = item.querySelector<HTMLInputElement>(".l-mask-op")!;
      maskOpEl.addEventListener("pointerdown", () => pushUndo());
      maskOpEl.addEventListener("input", (e) => {
        layer.maskOpacity = Number((e.target as HTMLInputElement).value);
        scheduleRender();
      });
      item.querySelector<HTMLInputElement>(".l-brush-sz")!.addEventListener("input", (e) => {
        maskBrushSize = Number((e.target as HTMLInputElement).value);
      });
      item.querySelector<HTMLButtonElement>(".l-mask")!.addEventListener("click", () => {
        maskBrushLayerId = maskBrushLayerId === layer.id ? null : layer.id;
        canvas.classList.toggle("mask-cursor", Boolean(maskBrushLayerId));
        syncUI();
      });
      item.querySelector<HTMLButtonElement>(".l-mask-inv")!.addEventListener("click", () => {
        pushUndo();
        if (!layer.mask) {
          layer.mask = new Float32Array(layer.previewWidth * layer.previewHeight).fill(1);
        }
        layer.maskInverted = !layer.maskInverted;
        syncUI();
        scheduleRender();
      });
      item.querySelector<HTMLButtonElement>(".l-mask-clr")!.addEventListener("click", () => {
        pushUndo();
        layer.mask = undefined;
        layer.maskInverted = false;
        syncUI();
        scheduleRender();
      });
      item.querySelector<HTMLButtonElement>(".l-solo")!.addEventListener("click", () => {
        pushUndo();
        layer.solo = !layer.solo;
        syncUI();
        scheduleRender();
      });
    }

    list.appendChild(item);
  });

  // Tabbed Sliders
  populateSliders("sliders-tone", TONE_SLIDERS);
  populateSliders("sliders-color", COLOR_SLIDERS);
  if (hasThermal) populateSliders("sliders-thermal", THERMAL_SLIDERS);
  if (hasRadio) populateSliders("sliders-radio", RADIO_SLIDERS);
  if (hasXray) populateSliders("sliders-xray", XRAY_SLIDERS);

  // Credit fields
  $<HTMLInputElement>("credit-preview").checked = credit.showPreview !== false;
  $<HTMLInputElement>("credit-enabled").checked = credit.enabled;
  $<HTMLInputElement>("credit-title").value = credit.title;
  $<HTMLInputElement>("credit-subtitle").value = credit.subtitle;
  $<HTMLInputElement>("credit-data").value = credit.dataCredit;
  $<HTMLInputElement>("credit-processor").value = credit.processor;
}

function buildCurrentRecipe(includeAiContext = false): StudioRecipe {
  const ref = planes[referenceIndex];
  const allSpecs = [...TONE_SLIDERS, ...COLOR_SLIDERS, ...THERMAL_SLIDERS, ...RADIO_SLIDERS, ...XRAY_SLIDERS];
  const controls = includeAiContext
    ? Object.fromEntries(allSpecs.map((s) => [s.key, { min: s.min, max: s.max, step: s.step }]))
    : undefined;

  return {
    schema: "lightfield.grade.v1",
    version: 1,
    savedAt: new Date().toISOString(),
    ...(activeDemoId ? { demoId: activeDemoId } : {}),
    ...(includeAiContext && ref
      ? {
          project: {
            name: $("stage-title").textContent || credit.title || "Untitled",
            subtitle: $("stage-subtitle").textContent || credit.subtitle || "",
            width: ref.width,
            height: ref.height,
          },
          controls,
        }
      : {}),
    grade: { ...grade },
    credit: { ...credit },
    layers: layers.map((l) => ({
      id: l.id,
      fileName: l.plane.fileName,
      label: l.plane.label,
      role: l.role,
      ...(l.overlayKind ? { overlayKind: l.overlayKind } : {}),
      ...(l.colormap ? { colormap: l.colormap } : {}),
      visible: l.visible,
      solo: l.solo,
      opacity: l.opacity,
      gain: l.gain,
      blackOffset: l.blackOffset,
      blendMode: l.blendMode,
      color: [...l.color] as [number, number, number],
      ...(l.maskOpacity !== undefined ? { maskOpacity: l.maskOpacity } : {}),
      ...(l.maskInverted ? { maskInverted: l.maskInverted } : {}),
      ...(includeAiContext
        ? {
            stats: {
              median: Number(l.stats.median.toPrecision(4)),
              madSigma: Number(l.stats.madSigma.toPrecision(4)),
              p99: Number(l.stats.p99.toPrecision(4)),
              p999: Number(l.stats.p999.toPrecision(4)),
            },
          }
        : {}),
    })),
  };
}

function applyRecipe(recipe: StudioRecipe, sourceLabel: string): void {
  pushUndo();
  grade = { ...DEFAULT_GRADE, ...recipe.grade };
  credit = { ...credit, ...recipe.credit };

  // Match layers in recipe's top-to-bottom order so AI/user reordering is honored!
  const remaining = [...layers];
  const ordered: LayerState[] = [];
  for (const r of recipe.layers) {
    let idx = remaining.findIndex((l) => r.id && l.id === r.id);
    if (idx < 0) idx = remaining.findIndex((l) => r.fileName && l.plane.fileName === r.fileName);
    if (idx < 0) idx = remaining.findIndex((l) => l.plane.label === r.label);
    if (idx < 0) idx = remaining.findIndex((l) => l.role === r.role);
    if (idx >= 0) {
      const [layer] = remaining.splice(idx, 1);
      layer.visible = r.visible;
      if (typeof r.solo === "boolean") layer.solo = r.solo;
      layer.opacity = r.opacity;
      layer.gain = r.gain;
      layer.blackOffset = r.blackOffset;
      layer.blendMode = r.blendMode;
      if (r.colormap) layer.colormap = r.colormap;
      layer.color = [...r.color] as [number, number, number];
      if (typeof r.maskOpacity === "number") layer.maskOpacity = r.maskOpacity;
      if (typeof r.maskInverted === "boolean") layer.maskInverted = r.maskInverted;
      ordered.push(layer);
    }
  }
  layers = [...ordered, ...remaining];

  syncUI();
  scheduleRender();
  const sourceFiles = recipe.layers.map((l) => l.fileName || l.label).filter(Boolean).join(", ");
  $("status-readout").textContent = `Loaded grade from ${sourceLabel}${sourceFiles ? ` (${sourceFiles})` : ""}`;
}

function showReconnectPrompt(preset: SavedPreset): void {
  pendingReconnectPreset = preset;
  const needed = preset.recipe.layers
    .map((l) => l.fileName || l.label)
    .filter(Boolean)
    .join(", ");
  $("reconnect-title").textContent = `Reconnect "${preset.name}"`;
  $("reconnect-detail").textContent = needed
    ? `Source FITS files (${needed}) are not loaded in this browser session. Drop or select the original image with metadata, or the tile grade + original FITS files to reconnect.`
    : `Original image data is not loaded in this browser session. Drop or select the original image with metadata, or the tile grade + FITS files to reconnect.`;
  $("reconnect-banner").hidden = false;
}

function hideReconnectPrompt(): void {
  pendingReconnectPreset = null;
  $("reconnect-banner").hidden = true;
}

function showImportErrors(errors: string[]): void {
  const ul = $("import-error-list");
  ul.innerHTML = "";
  for (const err of errors) {
    const li = document.createElement("li");
    li.textContent = err;
    ul.appendChild(li);
  }
  $("import-error-banner").hidden = false;
}

function hideImportErrors(): void {
  $("import-error-banner").hidden = true;
}

function refreshObservationDropdown(): void {
  demoSelect.innerHTML = "";

  if (storedProjects.length > 0) {
    const projGroup = document.createElement("optgroup");
    projGroup.label = "Imported Projects";
    for (const proj of storedProjects) {
      const opt = document.createElement("option");
      opt.value = `project:${proj.id}`;
      opt.textContent = `◆ ${proj.manifest.name}`;
      projGroup.appendChild(opt);
    }
    demoSelect.appendChild(projGroup);
  }

  const demoGroup = document.createElement("optgroup");
  demoGroup.label = "Demo Observations";
  for (const d of DEMO_DATASETS) {
    const opt = document.createElement("option");
    opt.value = d.id;
    opt.textContent = d.name;
    demoGroup.appendChild(opt);
  }
  demoSelect.appendChild(demoGroup);

  if (savedPresets.length > 0) {
    const savedGroup = document.createElement("optgroup");
    savedGroup.label = "Saved Presets (Browser)";
    for (const p of savedPresets) {
      const opt = document.createElement("option");
      opt.value = p.id;
      opt.textContent = `★ ${p.name}`;
      savedGroup.appendChild(opt);
    }
    demoSelect.appendChild(savedGroup);
  }

  if (activeProjectId && storedProjects.some((p) => p.id === activeProjectId)) {
    demoSelect.value = `project:${activeProjectId}`;
  } else if (activePresetId && savedPresets.some((p) => p.id === activePresetId)) {
    demoSelect.value = activePresetId;
  } else if (activeDemoId) {
    demoSelect.value = activeDemoId;
  }

  $<HTMLButtonElement>("btn-delete-project").hidden = !activeProjectId;
}

async function loadStoredProject(bundle: StoredProjectBundle): Promise<void> {
  hideImportErrors();
  hideReconnectPrompt();
  const { manifest, files } = bundle;
  $("status-readout").textContent = `Loading project "${manifest.name}"…`;

  const rPlane = await parseStoredFits(files[manifest.base.r], manifest.base.r);
  const gPlane = await parseStoredFits(files[manifest.base.g], manifest.base.g);
  const bPlane = await parseStoredFits(files[manifest.base.b], manifest.base.b);
  rPlane.role = "red";
  rPlane.label = "Base Red";
  gPlane.role = "green";
  gPlane.label = "Base Green";
  bPlane.role = "blue";
  bPlane.label = "Base Blue";

  const loadedPlanes: FitsPlane[] = [rPlane, gPlane, bPlane];
  let detailPlane: FitsPlane | null = null;
  if (manifest.base.detail && files[manifest.base.detail]) {
    detailPlane = await parseStoredFits(files[manifest.base.detail], manifest.base.detail);
    detailPlane.role = "luminance";
    detailPlane.label = `Detail (${manifest.base.detail})`;
    loadedPlanes.push(detailPlane);
  }

  const overlayPlanes: Array<{ plane: FitsPlane; cfg: (typeof manifest.overlays)[number] }> = [];
  for (const cfg of manifest.overlays) {
    const op = await parseStoredFits(files[cfg.file], cfg.file);
    op.role = overlayKindToBandRole(cfg.kind);
    op.label = cfg.label;
    loadedPlanes.push(op);
    overlayPlanes.push({ plane: op, cfg });
  }

  planes = loadedPlanes;
  referenceIndex = 0;
  activeProjectId = bundle.id;
  activeDemoId = undefined;
  activePresetId = undefined;

  const ref = planes[0];
  const makeBundleLayer = (
    plane: FitsPlane,
    opts: Omit<LayerState, "id" | "plane" | "alignedValues" | "previewValues" | "previewWidth" | "previewHeight" | "stats" | "alignment"> & { id?: string }
  ): LayerState => {
    const { values, report } = reprojectPlaneToReference(plane, ref);
    const prev = buildPreviewPlane(values, ref.width, ref.height, 600);
    return {
      id: opts.id ?? plane.id,
      plane,
      alignedValues: values,
      previewValues: prev.values,
      previewWidth: prev.width,
      previewHeight: prev.height,
      stats: computeLayerStats(values),
      alignment: report,
      visible: opts.visible,
      solo: opts.solo,
      role: opts.role,
      isOverlay: opts.isOverlay,
      overlayKind: opts.overlayKind,
      colormap: opts.colormap,
      color: opts.color,
      opacity: opts.opacity,
      gain: opts.gain,
      blackOffset: opts.blackOffset,
      blendMode: opts.blendMode,
    };
  };

  // Place OVERLAYS AT THE TOP OF THE STACK (index 0, 1, ...) so JIRAM thermal / MeerKAT / Chandra
  // always draw cleanly ON TOP of the base RGB layers below them!
  const stackedLayers: LayerState[] = [];
  for (const { plane, cfg } of overlayPlanes) {
    const defaultBlend: BlendMode = cfg.kind === "thermal" && cfg.blend === "screen" ? "normal-key" : asBlendMode(cfg.blend);
    stackedLayers.push(
      makeBundleLayer(plane, {
        id: cfg.id,
        visible: cfg.enabled ?? true,
        solo: false,
        role: overlayKindToBandRole(cfg.kind),
        isOverlay: true,
        overlayKind: cfg.kind,
        colormap: cfg.colormap ?? (cfg.kind === "radio" ? "cyan-ice" : cfg.kind === "xray" ? "crimson-xray" : cfg.kind === "thermal" ? "thermal-fire" : "neutral"),
        color: colormapToRgb(cfg.colormap, cfg.kind),
        opacity: cfg.opacity ?? 0.85,
        gain: 1,
        blackOffset: cfg.floor ?? 1.0,
        blendMode: defaultBlend,
      })
    );
  }

  if (detailPlane) {
    stackedLayers.push(
      makeBundleLayer(detailPlane, {
        visible: true,
        solo: false,
        role: "luminance",
        isOverlay: true,
        overlayKind: "detail",
        colormap: "neutral",
        color: [0.96, 0.95, 0.92],
        opacity: 0.35,
        gain: 1,
        blackOffset: 0,
        blendMode: "screen",
      })
    );
  }

  for (const { plane, color } of [
    { plane: rPlane, color: [1, 0, 0] as [number, number, number] },
    { plane: gPlane, color: [0, 1, 0] as [number, number, number] },
    { plane: bPlane, color: [0, 0, 1] as [number, number, number] },
  ]) {
    stackedLayers.push(
      makeBundleLayer(plane, {
        visible: true,
        solo: false,
        role: plane.role,
        color,
        opacity: 1,
        gain: 1,
        blackOffset: 0,
        blendMode: "add",
      })
    );
  }

  layers = stackedLayers;
  const autoStretch = manifest.defaultGrade?.autoStretch ?? true;
  grade = {
    ...DEFAULT_GRADE,
    ...(autoStretch ? {} : { sky: 0, faintDetail: 0, contrast: 0, highlights: 0, saturation: 100 }),
    ...manifest.defaultGrade,
    autoStretch,
  };
  credit = { ...manifestCreditToConfig(manifest), showPreview: true };
  undoStack.length = 0;
  redoStack.length = 0;

  $("stage-title").textContent = manifest.name;
  $("stage-subtitle").textContent = manifest.subtitle;
  const alignedWcs = layers.filter((l) => l.alignment.status === "wcs-aligned").length;
  $("wcs-summary").textContent = ref.wcs
    ? alignedWcs > 0
      ? `WCS · ${alignedWcs + 1}/${layers.length} aligned`
      : "WCS Ref"
    : "Project Bundle";

  if (bundle.savedRecipe) {
    applyRecipe(bundle.savedRecipe, `saved state for "${manifest.name}"`);
  } else {
    syncUI();
    renderFrame();
  }
  refreshObservationDropdown();
}

async function importProjectFolder(fileMap: Map<string, File>): Promise<void> {
  hideImportErrors();
  $("status-readout").textContent = "Validating lightfield-project.json bundle…";
  const result = await buildBundleFromFileMap(fileMap);
  if (!result.ok) {
    showImportErrors(result.errors);
    $("status-readout").textContent = `Project import failed (${result.errors.length} issue${result.errors.length === 1 ? "" : "s"}).`;
    return;
  }

  await projectStore.put(result.bundle);
  storedProjects = await projectStore.list();
  await loadStoredProject(result.bundle);
  $("status-readout").textContent = `Imported project "${result.bundle.manifest.name}" and saved to browser storage.`;
}

async function deleteActiveProject(): Promise<void> {
  if (!activeProjectId) return;
  const target = storedProjects.find((p) => p.id === activeProjectId);
  await projectStore.delete(activeProjectId);
  storedProjects = await projectStore.list();
  activeProjectId = undefined;

  if (storedProjects.length > 0) {
    await loadStoredProject(storedProjects[0]);
  } else {
    loadDemo(DEMO_DATASETS[0].id);
  }
  $("status-readout").textContent = `Removed imported project "${target?.manifest.name ?? "project"}" from browser storage.`;
}

function selectSavedPreset(presetId: string): void {
  const preset = savedPresets.find((p) => p.id === presetId);
  if (!preset) return;
  activePresetId = preset.id;

  if (preset.recipe.demoId) {
    hideReconnectPrompt();
    loadDemo(preset.recipe.demoId, false);
    applyRecipe(preset.recipe, `saved preset "${preset.name}"`);
    refreshObservationDropdown();
    return;
  }

  if (isPresetConnected(preset, planes)) {
    hideReconnectPrompt();
    applyRecipe(preset.recipe, `saved preset "${preset.name}"`);
    refreshObservationDropdown();
    return;
  }

  // Disconnected: apply grade/credit values and ask user to reconnect the original FITS or image+metadata
  applyRecipe(preset.recipe, `saved preset "${preset.name}" (disconnected)`);
  showReconnectPrompt(preset);
  refreshObservationDropdown();
}

function loadDemo(id: string, clearPreset = true): void {
  const demo = DEMO_DATASETS.find((d) => d.id === id) ?? DEMO_DATASETS[0];
  activeDemoId = demo.id;
  activeProjectId = undefined;
  if (clearPreset) {
    activePresetId = undefined;
    hideReconnectPrompt();
  }
  $("stage-title").textContent = demo.name;
  $("stage-subtitle").textContent = demo.subtitle;
  const demoPlanes = demo.buildPlanes();
  alignAndBuildLayers(demoPlanes, 0, demo.recommendedPalette);
  credit.title = demo.creditTitle;
  credit.dataCredit = demo.creditData;
  refreshObservationDropdown();
  syncUI();
}

async function handleFiles(fileList: FileList | File[]): Promise<void> {
  const files = [...fileList];
  if (files.length === 0) return;

  const fitsFiles: File[] = [];
  let loadedRecipe: { recipe: StudioRecipe; from: string } | null = null;

  try {
    for (const f of files) {
      const lower = f.name.toLowerCase();
      if (lower.endsWith(".png")) {
        const bytes = new Uint8Array(await f.arrayBuffer());
        const recipe = extractRecipeFromPng(bytes);
        if (recipe) {
          loadedRecipe = { recipe, from: f.name };
        } else if (files.length === 1) {
          $("status-readout").textContent = `${f.name} has no embedded Lightfield recipe metadata.`;
          return;
        }
      } else if (lower.endsWith(".json")) {
        const recipe = parseRecipeJson(await f.text());
        if (recipe) {
          loadedRecipe = { recipe, from: f.name };
        } else if (files.length === 1) {
          $("status-readout").textContent = `${f.name} is not a valid Lightfield recipe JSON.`;
          return;
        }
      } else {
        fitsFiles.push(f);
      }
    }

    if (fitsFiles.length > 0) {
      $("status-readout").textContent = `Parsing ${fitsFiles.length} FITS file${fitsFiles.length === 1 ? "" : "s"} & solving WCS…`;
      const parsed: FitsPlane[] = [];
      for (const f of fitsFiles) {
        parsed.push(await parseFitsFile(f));
      }
      activeDemoId = undefined;
      const hasNb = parsed.some((p) => p.role === "ha" || p.role === "oiii" || p.role === "sii");
      const hasMulti = parsed.some((p) => p.role === "radio" || p.role === "xray");
      const chosenPalette: PaletteId =
        loadedRecipe?.recipe.grade.palette ??
        pendingReconnectPreset?.recipe.grade.palette ??
        (hasMulti ? "observatory" : hasNb ? "sho" : "natural");
      $("stage-title").textContent = parsed[0].metadata.object || "Imported FITS Stack";
      $("stage-subtitle").textContent = `${parsed.length} FITS file${parsed.length === 1 ? "" : "s"} loaded in-browser`;
      alignAndBuildLayers(parsed, 0, chosenPalette);
    } else if (loadedRecipe?.recipe.demoId && loadedRecipe.recipe.demoId !== activeDemoId) {
      loadDemo(loadedRecipe.recipe.demoId, false);
    }

    if (loadedRecipe) {
      const saved = savePresetFromRecipe(loadedRecipe.recipe, loadedRecipe.from);
      savedPresets = loadSavedPresets();
      activePresetId = saved.id;
      applyRecipe(loadedRecipe.recipe, loadedRecipe.from);
      if (isPresetConnected(saved, planes)) {
        hideReconnectPrompt();
      } else {
        showReconnectPrompt(saved);
      }
      refreshObservationDropdown();
    } else if (pendingReconnectPreset && fitsFiles.length > 0) {
      const target = pendingReconnectPreset;
      applyRecipe(target.recipe, `reconnected preset "${target.name}"`);
      if (isPresetConnected(target, planes)) {
        hideReconnectPrompt();
      }
      refreshObservationDropdown();
    }
  } catch (err) {
    $("status-readout").textContent = `Import error: ${err instanceof Error ? err.message : String(err)}`;
  }
}

async function exportPng(): Promise<void> {
  const ref = planes[referenceIndex];
  if (!ref) return;
  $("status-readout").textContent = `Rendering full native ${ref.width} × ${ref.height} PNG…`;
  const outCanvas = document.createElement("canvas");
  outCanvas.width = ref.width;
  outCanvas.height = ref.height;
  const outCtx = outCanvas.getContext("2d")!;
  // Full native resolution render (usePreview = false)
  const { rgba } = renderComposite(layers, ref.width, ref.height, grade, false, false);
  outCtx.putImageData(new ImageData(new Uint8ClampedArray(rgba), ref.width, ref.height), 0, 0);
  drawCreditBar(outCtx, outCanvas.width, outCanvas.height, credit);

  const blob = await new Promise<Blob | null>((resolve) => outCanvas.toBlob(resolve, "image/png"));
  if (!blob) return;
  const rawBytes = new Uint8Array(await blob.arrayBuffer());
  const embeddedBytes = embedRecipeInPng(rawBytes, buildCurrentRecipe());
  const outBlob = new Blob([new Uint8Array(embeddedBytes)], { type: "image/png" });

  const link = document.createElement("a");
  const slug = (credit.title || "lightfield").toLowerCase().replace(/[^a-z0-9]+/g, "-").replace(/^-|-$/g, "");
  link.download = `${slug || "lightfield"}.png`;
  link.href = URL.createObjectURL(outBlob);
  link.click();
  URL.revokeObjectURL(link.href);
  $("status-readout").textContent = `Exported ${link.download} with embedded Lightfield recipe metadata.`;
}

function exportRecipe(): void {
  const recipe = buildCurrentRecipe(true);
  const blob = new Blob([JSON.stringify(recipe, null, 2)], { type: "application/json" });
  const link = document.createElement("a");
  const slug = (credit.title || "lightfield").toLowerCase().replace(/[^a-z0-9]+/g, "-").replace(/^-|-$/g, "");
  link.download = `${slug || "lightfield"}-grade.json`;
  link.href = URL.createObjectURL(blob);
  link.click();
  URL.revokeObjectURL(link.href);
  $("status-readout").textContent = `Exported ${link.download} (includes layer labels, stats, control bounds & settings).`;
}

// Wire controls
const demoSelect = $<HTMLSelectElement>("demo-select");
refreshObservationDropdown();
demoSelect.addEventListener("change", () => {
  if (demoSelect.value.startsWith("project:")) {
    const id = demoSelect.value.slice("project:".length);
    const found = storedProjects.find((p) => p.id === id);
    if (found) void loadStoredProject(found);
  } else if (demoSelect.value.startsWith("preset:")) {
    selectSavedPreset(demoSelect.value);
  } else {
    loadDemo(demoSelect.value);
  }
});

$("btn-delete-project").addEventListener("click", () => {
  void deleteActiveProject();
});
$("btn-error-dismiss").addEventListener("click", hideImportErrors);

$<HTMLInputElement>("folder-input").addEventListener("change", (e) => {
  const files = (e.target as HTMLInputElement).files;
  if (files && files.length > 0) {
    void importProjectFolder(collectFolderFilesFromInput(files));
  }
  (e.target as HTMLInputElement).value = "";
});

$("btn-reconnect").addEventListener("click", () => {
  $<HTMLInputElement>("fits-input").click();
});
$("btn-reconnect-dismiss").addEventListener("click", hideReconnectPrompt);

$<HTMLInputElement>("fits-input").addEventListener("change", (e) => {
  const files = (e.target as HTMLInputElement).files;
  if (files) void handleFiles(files);
});

$("btn-undo").addEventListener("click", () => {
  const prev = undoStack.pop();
  if (!prev) return;
  redoStack.push(takeSnapshot());
  applySnapshot(prev);
});
$("btn-redo").addEventListener("click", () => {
  const next = redoStack.pop();
  if (!next) return;
  undoStack.push(takeSnapshot());
  applySnapshot(next);
});

$("btn-compare").addEventListener("click", (e) => {
  compareLinear = !compareLinear;
  (e.currentTarget as HTMLButtonElement).setAttribute("aria-pressed", String(compareLinear));
  renderFrame();
});
$("btn-fit").addEventListener("click", () => {
  actualSizeView = false;
  $("canvas-wrap").className = "canvas-wrap fit";
  $("btn-fit").setAttribute("aria-pressed", "true");
  $("btn-actual").setAttribute("aria-pressed", "false");
  scheduleRender(true);
});
$("btn-actual").addEventListener("click", () => {
  actualSizeView = true;
  $("canvas-wrap").className = "canvas-wrap actual";
  $("btn-fit").setAttribute("aria-pressed", "false");
  $("btn-actual").setAttribute("aria-pressed", "true");
  scheduleRender(true);
});

$("btn-autobalance").addEventListener("click", () => {
  pushUndo();
  autoBalanceLayers(layers);
  grade.sky = 0.25;
  grade.exposure = 0;
  syncUI();
  renderFrame();
});

$("btn-reset").addEventListener("click", () => {
  pushUndo();
  grade = { ...DEFAULT_GRADE, palette: grade.palette };
  applyPaletteToLayers(layers, grade.palette);
  autoBalanceLayers(layers);
  syncUI();
  renderFrame();
});

$<HTMLInputElement>("hist-log").addEventListener("change", (e) => {
  histLog = (e.target as HTMLInputElement).checked;
  drawHistogram(lastHistogram);
});

$("btn-export").addEventListener("click", () => { void exportPng(); });
$("btn-recipe").addEventListener("click", exportRecipe);

document.querySelectorAll<HTMLButtonElement>(".inst-tab").forEach((btn) => {
  btn.addEventListener("click", () => {
    if (btn.dataset.panel) setActivePanel(btn.dataset.panel);
  });
});

$<HTMLInputElement>("credit-preview").addEventListener("change", (e) => {
  pushUndo();
  credit.showPreview = (e.target as HTMLInputElement).checked;
  scheduleRender();
});
$<HTMLInputElement>("credit-enabled").addEventListener("change", (e) => {
  pushUndo();
  credit.enabled = (e.target as HTMLInputElement).checked;
});
for (const [id, key] of [
  ["credit-title", "title"],
  ["credit-subtitle", "subtitle"],
  ["credit-data", "dataCredit"],
  ["credit-processor", "processor"],
] as const) {
  const el = $<HTMLInputElement>(id);
  el.addEventListener("focus", () => pushUndo());
  el.addEventListener("input", () => {
    credit[key] = el.value;
    scheduleRender();
  });
}

// Per-layer interactive mask brush painting on canvas (drag to hide, Shift+drag to reveal)
function dabMask(e: PointerEvent): void {
  if (!maskBrushLayerId) return;
  const layer = layers.find((l) => l.id === maskBrushLayerId);
  if (!layer) return;
  const rect = canvas.getBoundingClientRect();
  const cx = ((e.clientX - rect.left) / rect.width) * layer.previewWidth;
  const cy = ((e.clientY - rect.top) / rect.height) * layer.previewHeight;
  const fy = layer.previewHeight - 1 - cy;
  if (!layer.mask) {
    layer.mask = new Float32Array(layer.previewWidth * layer.previewHeight).fill(1);
    syncUI();
  }
  const radius = Math.max(4, maskBrushSize);
  const reveal = e.shiftKey;
  const x0 = Math.max(0, Math.floor(cx - radius));
  const x1 = Math.min(layer.previewWidth - 1, Math.ceil(cx + radius));
  const y0 = Math.max(0, Math.floor(fy - radius));
  const y1 = Math.min(layer.previewHeight - 1, Math.ceil(fy + radius));
  for (let y = y0; y <= y1; y++) {
    for (let x = x0; x <= x1; x++) {
      const dist = Math.hypot(x - cx, y - fy);
      if (dist > radius) continue;
      const falloff = 1 - dist / radius;
      const idx = y * layer.previewWidth + x;
      layer.mask[idx] = reveal
        ? Math.min(1, layer.mask[idx] + falloff * 0.5)
        : Math.max(0, layer.mask[idx] - falloff * 0.5);
    }
  }
  scheduleRender();
}

canvas.addEventListener("pointerdown", (e) => {
  if (!maskBrushLayerId) return;
  pushUndo();
  paintingMask = true;
  canvas.setPointerCapture(e.pointerId);
  dabMask(e);
});
canvas.addEventListener("pointermove", (e) => {
  if (paintingMask) dabMask(e);
});
canvas.addEventListener("pointerup", () => {
  paintingMask = false;
});
$("btn-copy-credit").addEventListener("click", async () => {
  const text = buildAttributionText(credit, layers);
  try {
    await navigator.clipboard.writeText(text);
    $("status-readout").textContent = "Copied attribution text to clipboard.";
  } catch {
    $("status-readout").textContent = text;
  }
});

// Live RA/Dec sky coordinate readout under cursor
canvas.addEventListener("mousemove", (e) => {
  const ref = planes[referenceIndex];
  if (!ref) return;
  const rect = canvas.getBoundingClientRect();
  const cx = Math.floor(((e.clientX - rect.left) / rect.width) * ref.width);
  const cy = Math.floor(((e.clientY - rect.top) / rect.height) * ref.height);
  if (cx < 0 || cy < 0 || cx >= ref.width || cy >= ref.height) return;
  const fy = ref.height - 1 - cy;
  if (ref.wcs) {
    const sky = pixelToSky(ref.wcs, cx, fy);
    $("sky-readout").textContent = `RA ${sky.ra.toFixed(5)}° · Dec ${sky.dec.toFixed(5)}° · px (${cx}, ${fy})`;
  } else {
    $("sky-readout").textContent = `px (${cx}, ${fy})`;
  }
});

// Drag and drop FITS onto stage
const dropStage = $("drop-stage");
const dropOverlay = $("drop-overlay");
dropStage.addEventListener("dragover", (e) => {
  e.preventDefault();
  dropOverlay.hidden = false;
});
dropStage.addEventListener("dragleave", () => {
  dropOverlay.hidden = true;
});
dropStage.addEventListener("drop", (e) => {
  e.preventDefault();
  dropOverlay.hidden = true;
  if (!e.dataTransfer) return;
  const dt = e.dataTransfer;
  void collectFolderFilesFromDrop(dt).then((folderMap) => {
    if (folderMap) {
      void importProjectFolder(folderMap);
    } else if (dt.files.length) {
      void handleFiles(dt.files);
    }
  });
});

// Keyboard undo/redo
window.addEventListener("keydown", (e) => {
  if ((e.metaKey || e.ctrlKey) && e.key.toLowerCase() === "z") {
    e.preventDefault();
    if (e.shiftKey) $("btn-redo").click();
    else $("btn-undo").click();
  }
});

// Boot: restore persisted IndexedDB project bundles, then load default demo
loadDemo(DEMO_DATASETS[0].id);
void projectStore.list().then((items) => {
  storedProjects = items;
  refreshObservationDropdown();
});
