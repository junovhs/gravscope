import { creditLayoutDefaults, parseCredit, signatureGeometry, signatureSVG } from "./credit.js?v=credit-1";
import { creditRaster, drawSignature, rasterFormats } from "./credit-export.js?v=credit-1";

export function mountCreditPanel({ changed, commit, download, dimensions }) {
  const byId = id => document.getElementById(id);
  const editor = byId("credit-json");
  const error = byId("credit-error");
  const status = byId("credit-status");
  const show = byId("credit-show");
  const include = byId("credit-include");
  const format = byId("credit-format");
  const svg = byId("credit-svg");
  const svgFrame = byId("credit-svg-frame");
  const fileInput = byId("credit-import");
  const importedPanel = byId("credit-imported");
  const importedPreview = byId("credit-import-preview");
  const importedExport = byId("credit-import-export");
  const importedStatus = byId("credit-import-status");
  const controls = {
    mode: byId("credit-mode"), showFieldInfo: byId("credit-field"),
    opacity: byId("credit-opacity"), scale: byId("credit-scale"),
  };
  /** @type {import("./credit-types").Credit | null} */
  let credit = null;
  let target = "";
  let imported;
  let load = 0;
  let thumbnail = 0;
  let exporting = false;

  /** @returns {import("./credit-types").CreditState} */
  function state() {
    return { credit, showCredit: show.checked, includeCredit: include.checked,
      rasterFormat: /** @type {import("./credit-types").RasterFormat} */ (format.value) };
  }

  function clearError() {
    error.hidden = true;
    error.textContent = "";
    editor.removeAttribute("aria-invalid");
  }

  function syncLayout() {
    const layout = { ...creditLayoutDefaults, ...credit?.layout };
    for (const [key, input] of Object.entries(controls)) {
      if (input.type === "checkbox") input.checked = layout[key];
      else input.value = layout[key];
      input.disabled = !credit;
    }
    byId("credit-opacity-value").value = Math.round(layout.opacity * 100) + "%";
    byId("credit-scale-value").value = layout.scale.toFixed(2) + "×";
    show.disabled = include.disabled = svg.disabled = svgFrame.disabled = !credit;
    byId("credit-copy").disabled = !credit;
    importedExport.disabled = exporting || !credit;
  }

  function writeJSON() {
    editor.value = credit ? JSON.stringify(credit, null, 2) : "";
    syncLayout();
  }

  async function drawImported() {
    if (!imported) return;
    const token = ++thumbnail;
    const { bitmap } = imported;
    const frame = show.checked && credit ? signatureGeometry(credit, bitmap.width, bitmap.height) : null;
    const scale = Math.min(1, 300 / bitmap.width, 220 / (frame?.height ?? bitmap.height));
    const drawing = document.createElement("canvas");
    drawing.width = Math.max(1, Math.round(bitmap.width * scale));
    drawing.height = Math.max(1, Math.round((frame?.height ?? bitmap.height) * scale));
    const context = drawing.getContext("2d");
    try {
      context.drawImage(bitmap, 0, 0, bitmap.width * scale, bitmap.height * scale);
      if (frame) await drawSignature(context, frame, scale);
      if (token !== thumbnail) return;
      importedPreview.width = drawing.width;
      importedPreview.height = drawing.height;
      importedPreview.getContext("2d").drawImage(drawing, 0, 0);
    } catch (error) {
      if (token === thumbnail) importedStatus.textContent = "Could not preview the signature. " + error.message;
    }
  }

  function update() {
    changed();
    drawImported();
  }

  byId("credit-apply").addEventListener("click", () => {
    try {
      const next = parseCredit(editor.value);
      if (!credit) show.checked = true;
      credit = next;
      clearError();
      writeJSON();
      status.textContent = "Credit applied.";
      update();
      commit();
    } catch (failure) {
      error.textContent = failure instanceof SyntaxError ? "Invalid JSON. " + failure.message : failure.message;
      error.hidden = false;
      editor.setAttribute("aria-invalid", "true");
      status.textContent = "";
    }
  });

  byId("credit-copy-example").addEventListener("click", async () => {
    const example = byId("credit-example");
    const notice = byId("credit-example-status");
    try {
      await navigator.clipboard.writeText(example.textContent.trim());
      notice.textContent = "Example copied.";
    } catch {
      example.focus();
      const range = document.createRange();
      range.selectNodeContents(example);
      const selection = window.getSelection();
      selection.removeAllRanges();
      selection.addRange(range);
      notice.textContent = "Example selected. Use your copy shortcut.";
    }
  });

  editor.addEventListener("input", () => { clearError(); status.textContent = ""; });
  byId("credit-copy").addEventListener("click", async () => {
    try {
      await navigator.clipboard.writeText(JSON.stringify(credit, null, 2));
      status.textContent = "Credit JSON copied.";
    } catch {
      editor.focus();
      editor.select();
      status.textContent = "Clipboard access is unavailable. Copy the selected JSON.";
    }
  });

  for (const [key, input] of Object.entries(controls)) {
    const live = input.type === "range";
    input.addEventListener(live ? "input" : "change", () => {
      if (!credit) return;
      const value = input.type === "checkbox" ? input.checked : live ? Number(input.value) : input.value;
      credit = { ...credit, layout: { ...credit.layout, [key]: value } };
      clearError();
      writeJSON();
      update();
      if (!live) commit();
    });
    if (live) input.addEventListener("change", commit);
  }
  for (const input of [show, include, format]) input.addEventListener("change", () => { update(); commit(); });

  function removeImport() {
    ++load;
    ++thumbnail;
    imported?.bitmap.close();
    imported = undefined;
    importedPanel.hidden = true;
    fileInput.value = "";
    importedStatus.textContent = "";
  }
  byId("credit-import-remove").addEventListener("click", removeImport);

  fileInput.addEventListener("change", async () => {
    const file = fileInput.files[0];
    if (!file) return;
    removeImport();
    const token = load;
    importedStatus.textContent = "Opening image…";
    try {
      if (!Object.hasOwn(rasterFormats, file.type)) throw new Error("Choose a PNG, JPEG or WebP image.");
      const bitmap = await createImageBitmap(file);
      if (load !== token) { bitmap.close(); return; }
      imported = { file, bitmap, name: file.name.replace(/\.[^.]+$/, "") };
      importedPanel.hidden = false;
      byId("credit-import-name").textContent = file.name + " · " + bitmap.width.toLocaleString() + " × " + bitmap.height.toLocaleString();
      format.value = file.type;
      importedStatus.textContent = "";
      syncLayout();
      update();
      commit();
    } catch (error) {
      if (load === token) importedStatus.textContent = error.message;
    }
  });

  importedExport.addEventListener("click", async () => {
    if (!imported || !credit || exporting) return;
    const { file, bitmap, name } = imported;
    const options = state();
    exporting = true;
    syncLayout();
    importedStatus.textContent = "Exporting image…";
    try {
      const result = await creditRaster(bitmap, options, file);
      download(result, name + (options.includeCredit ? "-signed." : "-credited.") + rasterFormats[options.rasterFormat].extension);
      importedStatus.textContent = "Image downloaded.";
    } catch (error) {
      importedStatus.textContent = "Export failed. " + error.message;
    } finally {
      exporting = false;
      syncLayout();
    }
  });

  svg.addEventListener("click", () => {
    try {
      const size = imported ? { width: imported.bitmap.width, height: imported.bitmap.height, name: imported.name } : dimensions();
      if (!credit || !size) return;
      const markup = signatureSVG(signatureGeometry(credit, size.width, size.height), { tight: !svgFrame.checked });
      download(new Blob([markup], { type: "image/svg+xml" }), size.name + "-signature.svg");
      status.textContent = "Signature SVG downloaded.";
    } catch (error) {
      status.textContent = "SVG export failed. " + error.message;
    }
  });

  return {
    state,
    restore(saved, name, observation = target) {
      if (target !== observation) removeImport();
      target = observation;
      credit = null;
      clearError();
      try {
        if (saved?.credit) credit = parseCredit(JSON.stringify(saved.credit));
      } catch (failure) {
        error.textContent = failure.message;
        error.hidden = false;
        editor.setAttribute("aria-invalid", "true");
      }
      show.checked = Boolean(credit && saved?.showCredit);
      include.checked = Boolean(credit && saved?.includeCredit);
      format.value = Object.hasOwn(rasterFormats, saved?.rasterFormat) ? saved.rasterFormat : "image/png";
      if (name) byId("credit-json-hint").textContent = "Paste a lightfield.credit.v1 block for " + name + ".";
      status.textContent = "";
      writeJSON();
      drawImported();
    },
  };
}
