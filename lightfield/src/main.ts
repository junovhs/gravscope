import { buildAttributionText, buildAutoCredit, drawCreditBar } from "./core/credit";
import { DEMO_DATASETS } from "./core/demos";
import { parseFitsFile } from "./core/fits";
import { applyPaletteToLayers, PALETTES, renderComposite } from "./core/palettes";
import { embedRecipeInPng, extractRecipeFromPng, parseRecipeJson } from "./core/png-recipe";
import { isPresetConnected, loadSavedPresets, savePresetFromRecipe, type SavedPreset } from "./core/preset-store";
import { autoBalanceLayers, computeLayerStats, DEFAULT_GRADE } from "./core/stretch";
import type { BlendMode, CreditConfig, FitsPlane, GradeParams, LayerState, PaletteId, StudioRecipe } from "./core/types";
import { pixelToSky, reprojectPlaneToReference } from "./core/wcs";

interface Snapshot {
  grade: GradeParams;
  layers: Array<{
    id: string;
    visible: boolean;
    solo: boolean;
    opacity: number;
    gain: number;
    blackOffset: number;
    blendMode: BlendMode;
    color: [number, number, number];
  }>;
}

const SLIDER_SPECS: Array<{ key: keyof GradeParams; label: string; min: number; max: number; step: number; unit?: string }> = [
  { key: "exposure", label: "Exposure", min: -2, max: 2, step: 0.05, unit: " EV" },
  { key: "sky", label: "Sky Black Point", min: -1, max: 2.5, step: 0.05, unit: " σ" },
  { key: "faintDetail", label: "Faint Detail (asinh)", min: 0, max: 100, step: 1 },
  { key: "midtones", label: "Midtones", min: -50, max: 50, step: 1 },
  { key: "contrast", label: "Contrast", min: -50, max: 50, step: 1 },
  { key: "highlights", label: "Highlight Roll-off", min: 0, max: 100, step: 1 },
  { key: "saturation", label: "Saturation", min: 0, max: 180, step: 1, unit: "%" },
  { key: "warmth", label: "Warmth", min: -50, max: 50, step: 1 },
  { key: "tint", label: "Tint", min: -50, max: 50, step: 1 },
  { key: "scnrGreen", label: "SCNR Green Tame", min: 0, max: 100, step: 1, unit: "%" },
];

const $ = <T extends HTMLElement>(id: string): T => document.getElementById(id) as T;

const canvas = $<HTMLCanvasElement>("render-canvas");
const ctx = canvas.getContext("2d")!;
const histCanvas = $<HTMLCanvasElement>("hist-canvas");
const histCtx = histCanvas.getContext("2d")!;

let planes: FitsPlane[] = [];
let activeDemoId: string | undefined = DEMO_DATASETS[0].id;
let activePresetId: string | undefined;
let pendingReconnectPreset: SavedPreset | null = null;
let savedPresets: SavedPreset[] = loadSavedPresets();
let referenceIndex = 0;
let layers: LayerState[] = [];
let grade: GradeParams = { ...DEFAULT_GRADE };
let credit: CreditConfig = { enabled: true, title: "", subtitle: "", dataCredit: "", processor: "Processed in Lightfield" };
let compareLinear = false;
let histLog = true;
let lastHistogram: Uint32Array = new Uint32Array(256);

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
    layers: layers.map((l) => ({
      id: l.id,
      visible: l.visible,
      solo: l.solo,
      opacity: l.opacity,
      gain: l.gain,
      blackOffset: l.blackOffset,
      blendMode: l.blendMode,
      color: [...l.color] as [number, number, number],
    })),
  };
}

function pushUndo(): void {
  undoStack.push(takeSnapshot());
  if (undoStack.length > 40) undoStack.shift();
  redoStack.length = 0;
  syncUndoButtons();
}

function applySnapshot(snap: Snapshot): void {
  grade = { ...snap.grade };
  for (const s of snap.layers) {
    const target = layers.find((l) => l.id === s.id);
    if (target) {
      target.visible = s.visible;
      target.solo = s.solo;
      target.opacity = s.opacity;
      target.gain = s.gain;
      target.blackOffset = s.blackOffset;
      target.blendMode = s.blendMode;
      target.color = [...s.color] as [number, number, number];
    }
  }
  syncUI();
  renderFrame();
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
    const stats = computeLayerStats(values);
    return {
      id: plane.id,
      plane,
      alignedValues: values,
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

function renderFrame(): void {
  const ref = planes[referenceIndex];
  if (!ref) return;

  if (canvas.width !== ref.width || canvas.height !== ref.height) {
    canvas.width = ref.width;
    canvas.height = ref.height;
  }

  const { rgba, histogram } = renderComposite(layers, ref.width, ref.height, grade, compareLinear);
  const img = new ImageData(new Uint8ClampedArray(rgba), ref.width, ref.height);
  ctx.putImageData(img, 0, 0);
  drawHistogram(histogram);

  const wcsCount = layers.filter((l) => l.alignment.status === "wcs-aligned").length;
  $("status-readout").textContent = `${ref.width} × ${ref.height} px · ${layers.length} layer${layers.length === 1 ? "" : "s"}${wcsCount > 0 ? ` · ${wcsCount} auto-aligned via TAN WCS` : ""}`;
}

function syncUI(): void {
  syncUndoButtons();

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
      renderFrame();
    });
    pGrid.appendChild(btn);
  }

  // Layers
  const list = $("layer-list");
  list.innerHTML = "";
  layers.forEach((layer, idx) => {
    const item = document.createElement("div");
    item.className = "layer-item";

    const badgeClass = layer.alignment.status === "no-overlap" || layer.alignment.status === "pixel-grid" ? "layer-badge warn" : "layer-badge";
    const badgeLabel =
      layer.alignment.status === "reference"
        ? "REF"
        : layer.alignment.status === "wcs-aligned"
        ? `WCS ${Math.round(layer.alignment.overlapFraction * 100)}%`
        : layer.alignment.status === "no-overlap"
        ? "NO OVERLAP"
        : "PIXEL";

    item.innerHTML = `
      <div class="layer-top">
        <input type="checkbox" class="l-vis" ${layer.visible ? "checked" : ""} title="Toggle layer visibility" />
        <input type="color" class="layer-swatch" value="${rgbToHex(layer.color)}" title="Layer tint color" />
        <span class="layer-name" title="${layer.plane.fileName}">${layer.plane.label}</span>
        <span class="${badgeClass}" title="${layer.alignment.detail}">${badgeLabel}</span>
      </div>
      <div class="layer-meta">
        <span>${layer.role.toUpperCase()} · ${layer.plane.nativeWidth}×${layer.plane.nativeHeight}</span>
        <span>
          <button type="button" class="quiet-btn l-solo">${layer.solo ? "Unsolo" : "Solo"}</button>
          ${idx !== referenceIndex ? `<button type="button" class="quiet-btn l-ref">Set Ref</button>` : ""}
        </span>
      </div>
      <div class="layer-controls">
        <label>Opacity (${Math.round(layer.opacity * 100)}%)
          <input type="range" class="l-op" min="0" max="1" step="0.02" value="${layer.opacity}" />
        </label>
        <label>Blend
          <select class="l-blend">
            ${(["screen", "add", "lighten", "normal"] as BlendMode[])
              .map((m) => `<option value="${m}" ${layer.blendMode === m ? "selected" : ""}>${m}</option>`)
              .join("")}
          </select>
        </label>
      </div>
    `;

    item.querySelector<HTMLInputElement>(".l-vis")!.addEventListener("change", (e) => {
      pushUndo();
      layer.visible = (e.target as HTMLInputElement).checked;
      renderFrame();
    });
    item.querySelector<HTMLInputElement>(".layer-swatch")!.addEventListener("input", (e) => {
      layer.color = hexToRgb((e.target as HTMLInputElement).value);
      renderFrame();
    });
    item.querySelector<HTMLButtonElement>(".l-solo")!.addEventListener("click", () => {
      pushUndo();
      layer.solo = !layer.solo;
      syncUI();
      renderFrame();
    });
    const refBtn = item.querySelector<HTMLButtonElement>(".l-ref");
    if (refBtn) {
      refBtn.addEventListener("click", () => {
        alignAndBuildLayers(planes, idx, grade.palette);
      });
    }
    item.querySelector<HTMLInputElement>(".l-op")!.addEventListener("input", (e) => {
      layer.opacity = Number((e.target as HTMLInputElement).value);
      renderFrame();
    });
    item.querySelector<HTMLSelectElement>(".l-blend")!.addEventListener("change", (e) => {
      pushUndo();
      layer.blendMode = (e.target as HTMLSelectElement).value as BlendMode;
      renderFrame();
    });

    list.appendChild(item);
  });

  // Sliders
  const sliderBox = $("sliders");
  sliderBox.innerHTML = "";
  for (const spec of SLIDER_SPECS) {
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
      renderFrame();
    });
    sliderBox.appendChild(row);
  }

  // Credit fields
  $<HTMLInputElement>("credit-enabled").checked = credit.enabled;
  $<HTMLInputElement>("credit-title").value = credit.title;
  $<HTMLInputElement>("credit-subtitle").value = credit.subtitle;
  $<HTMLInputElement>("credit-data").value = credit.dataCredit;
  $<HTMLInputElement>("credit-processor").value = credit.processor;
}

function buildCurrentRecipe(): StudioRecipe {
  return {
    version: 1,
    savedAt: new Date().toISOString(),
    ...(activeDemoId ? { demoId: activeDemoId } : {}),
    grade: { ...grade },
    credit: { ...credit },
    layers: layers.map((l) => ({
      fileName: l.plane.fileName,
      label: l.plane.label,
      role: l.role,
      visible: l.visible,
      opacity: l.opacity,
      gain: l.gain,
      blackOffset: l.blackOffset,
      blendMode: l.blendMode,
      color: [...l.color] as [number, number, number],
    })),
  };
}

function applyRecipe(recipe: StudioRecipe, sourceLabel: string): void {
  pushUndo();
  grade = { ...DEFAULT_GRADE, ...recipe.grade };
  credit = { ...credit, ...recipe.credit };

  const used = new Set<number>();
  for (const layer of layers) {
    let idx = recipe.layers.findIndex((r, i) => !used.has(i) && r.fileName && r.fileName === layer.plane.fileName);
    if (idx < 0) idx = recipe.layers.findIndex((r, i) => !used.has(i) && r.label === layer.plane.label);
    if (idx < 0) idx = recipe.layers.findIndex((r, i) => !used.has(i) && r.role === layer.role);
    if (idx >= 0) {
      used.add(idx);
      const r = recipe.layers[idx];
      layer.visible = r.visible;
      layer.opacity = r.opacity;
      layer.gain = r.gain;
      layer.blackOffset = r.blackOffset;
      layer.blendMode = r.blendMode;
      layer.color = [...r.color] as [number, number, number];
    }
  }

  syncUI();
  renderFrame();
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

function refreshObservationDropdown(): void {
  demoSelect.innerHTML = "";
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

  if (activePresetId && savedPresets.some((p) => p.id === activePresetId)) {
    demoSelect.value = activePresetId;
  } else if (activeDemoId) {
    demoSelect.value = activeDemoId;
  }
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
  const outCanvas = document.createElement("canvas");
  outCanvas.width = ref.width;
  outCanvas.height = ref.height;
  const outCtx = outCanvas.getContext("2d")!;
  outCtx.drawImage(canvas, 0, 0);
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
  const recipe = buildCurrentRecipe();
  const blob = new Blob([JSON.stringify(recipe, null, 2)], { type: "application/json" });
  const link = document.createElement("a");
  link.download = "lightfield-recipe.json";
  link.href = URL.createObjectURL(blob);
  link.click();
  URL.revokeObjectURL(link.href);
}

// Wire controls
const demoSelect = $<HTMLSelectElement>("demo-select");
refreshObservationDropdown();
demoSelect.addEventListener("change", () => {
  if (demoSelect.value.startsWith("preset:")) {
    selectSavedPreset(demoSelect.value);
  } else {
    loadDemo(demoSelect.value);
  }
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
  $("canvas-wrap").className = "canvas-wrap fit";
  $("btn-fit").setAttribute("aria-pressed", "true");
  $("btn-actual").setAttribute("aria-pressed", "false");
});
$("btn-actual").addEventListener("click", () => {
  $("canvas-wrap").className = "canvas-wrap actual";
  $("btn-fit").setAttribute("aria-pressed", "false");
  $("btn-actual").setAttribute("aria-pressed", "true");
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

$<HTMLInputElement>("credit-enabled").addEventListener("change", (e) => {
  credit.enabled = (e.target as HTMLInputElement).checked;
});
$<HTMLInputElement>("credit-title").addEventListener("input", (e) => {
  credit.title = (e.target as HTMLInputElement).value;
});
$<HTMLInputElement>("credit-subtitle").addEventListener("input", (e) => {
  credit.subtitle = (e.target as HTMLInputElement).value;
});
$<HTMLInputElement>("credit-data").addEventListener("input", (e) => {
  credit.dataCredit = (e.target as HTMLInputElement).value;
});
$<HTMLInputElement>("credit-processor").addEventListener("input", (e) => {
  credit.processor = (e.target as HTMLInputElement).value;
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
  if (e.dataTransfer?.files.length) void handleFiles(e.dataTransfer.files);
});

// Keyboard undo/redo
window.addEventListener("keydown", (e) => {
  if ((e.metaKey || e.ctrlKey) && e.key.toLowerCase() === "z") {
    e.preventDefault();
    if (e.shiftKey) $("btn-redo").click();
    else $("btn-undo").click();
  }
});

// Boot with first multi-telescope WCS demo
loadDemo(DEMO_DATASETS[0].id);
