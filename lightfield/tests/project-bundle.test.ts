import { describe, expect, it } from "vitest";
import { encodeFits2D, parseStoredFits } from "../src/core/fits";
import { renderComposite } from "../src/core/palettes";
import {
  asBlendMode,
  buildBundleFromFileMap,
  colormapToRgb,
  manifestCreditToConfig,
  overlayKindToBandRole,
  PROJECT_BUNDLE_SCHEMA,
  validateProjectManifest,
} from "../src/core/project-bundle";
import { InMemoryProjectStore } from "../src/core/project-store";
import { computeLayerStats, DEFAULT_GRADE } from "../src/core/stretch";
import type { BlendMode, GradeParams, LayerState, StudioRecipe } from "../src/core/types";
import { reprojectPlaneToReference } from "../src/core/wcs";

function makeMemFile(content: string | ArrayBuffer) {
  return {
    text: async () => (typeof content === "string" ? content : new TextDecoder().decode(content)),
    arrayBuffer: async () =>
      typeof content === "string" ? new TextEncoder().encode(content).buffer : content,
  };
}

function makeMrcSampleFolder() {
  const w = 32;
  const h = 24;
  // Pre-balanced [0, 1] neutral gray base (0.4 in R, G, B) so autoStretch: false must produce zero color cast
  const baseVal = new Float32Array(w * h).fill(0.4);
  const detailVal = new Float32Array(w * h).fill(0.1);
  const radioVal = new Float32Array(w * h).fill(0);
  const xrayVal = new Float32Array(w * h).fill(0);
  // Bright radio jet spot at center (16, 12)
  radioVal[12 * w + 16] = 0.9;
  xrayVal[12 * w + 18] = 0.85;

  const manifest = {
    schema: PROJECT_BUNDLE_SCHEMA,
    id: "mrc-0600-399",
    name: "MRC 0600-399",
    subtitle: "Abell 3376 · 10′ × 5.625′ · Euclid, DECam, MeerKAT and Chandra",
    base: {
      mode: "rgb-fits",
      r: "base_r.fits",
      g: "base_g.fits",
      b: "base_b.fits",
      detail: "detail.fits",
    },
    overlays: [
      {
        id: "meerkat-radio",
        label: "MeerKAT radio",
        file: "meerkat_radio.fits",
        kind: "radio",
        blend: "screen",
        colormap: "cyan-ice",
        enabled: true,
        opacity: 0.9,
        floor: 0.0,
      },
      {
        id: "chandra-xray",
        label: "Chandra X-ray gas",
        file: "chandra_xray.fits",
        kind: "xray",
        blend: "screen",
        colormap: "crimson-xray",
        enabled: false,
        opacity: 0.72,
        floor: 0.0,
      },
    ],
    defaultGrade: {
      autoStretch: false,
      palette: "observatory",
      exposure: 0,
      sky: 0,
      faintDetail: 0,
      contrast: 0,
      highlights: 0,
      saturation: 100,
    },
    credit: {
      schema: "lightfield.credit.v1",
      enabled: true,
      title: "MRC 0600-399",
      subtitle: "Abell 3376 · 10′ × 5.625′",
      dataCredit: "Data: ESA/Euclid, NOIRLab/DECam, SARAO/MeerKAT, NASA/Chandra",
      processor: "Processing: Spencer Nunamaker / Project Lookback",
    },
  };

  const map = new Map([
    ["lightfield-project.json", makeMemFile(JSON.stringify(manifest))],
    ["base_r.fits", makeMemFile(encodeFits2D(w, h, baseVal, { OBJECT: "MRC 0600-399" }))],
    ["base_g.fits", makeMemFile(encodeFits2D(w, h, baseVal, { OBJECT: "MRC 0600-399" }))],
    ["base_b.fits", makeMemFile(encodeFits2D(w, h, baseVal, { OBJECT: "MRC 0600-399" }))],
    ["detail.fits", makeMemFile(encodeFits2D(w, h, detailVal, { OBJECT: "MRC 0600-399" }))],
    ["meerkat_radio.fits", makeMemFile(encodeFits2D(w, h, radioVal, { OBJECT: "MRC 0600-399" }))],
    ["chandra_xray.fits", makeMemFile(encodeFits2D(w, h, xrayVal, { OBJECT: "MRC 0600-399" }))],
  ]);

  return { map, manifest, w, h };
}

describe("Lightfield Project Bundle (lightfield.project.v1)", () => {
  it("validates, packs, persists, toggles overlays, preserves autoStretch:false neutrality, and deletes cleanly", async () => {
    const { map, w, h } = makeMrcSampleFolder();
    const res = await buildBundleFromFileMap(map);
    expect(res.ok).toBe(true);
    if (!res.ok) return;

    const { bundle } = res;
    expect(bundle.id).toBe("mrc-0600-399");
    expect(Object.keys(bundle.files)).toHaveLength(6);

    // Auto-fill credit from lightfield.credit.v1
    const credit = manifestCreditToConfig(bundle.manifest);
    expect(credit.title).toBe("MRC 0600-399");
    expect(credit.dataCredit).toContain("MeerKAT");
    expect(credit.processor).toContain("Spencer Nunamaker");

    // Persist in ProjectStore and reload across sessions
    const store = new InMemoryProjectStore();
    await store.put(bundle);
    const listed = await store.list();
    expect(listed.map((p) => p.id)).toEqual(["mrc-0600-399"]);

    const reloaded = await store.get("mrc-0600-399");
    expect(reloaded).not.toBeNull();

    // Parse base + overlay planes from persisted bundle
    const rPlane = await parseStoredFits(reloaded!.files["base_r.fits"], "base_r.fits");
    const gPlane = await parseStoredFits(reloaded!.files["base_g.fits"], "base_g.fits");
    const bPlane = await parseStoredFits(reloaded!.files["base_b.fits"], "base_b.fits");
    const radioPlane = await parseStoredFits(reloaded!.files["meerkat_radio.fits"], "meerkat_radio.fits");

    const radioCfg = reloaded!.manifest.overlays[0];
    const makeLayer = (
      plane: typeof rPlane,
      color: [number, number, number],
      blend: BlendMode,
      visible: boolean,
      opacity: number
    ): LayerState => {
      const { values, report } = reprojectPlaneToReference(plane, rPlane);
      return {
        id: plane.id,
        plane,
        alignedValues: values,
        previewValues: values,
        previewWidth: rPlane.width,
        previewHeight: rPlane.height,
        stats: computeLayerStats(values),
        alignment: report,
        visible,
        solo: false,
        role: plane.role,
        color,
        opacity,
        gain: 1,
        blackOffset: 0,
        blendMode: blend,
      };
    };

    radioPlane.role = overlayKindToBandRole(radioCfg.kind);
    const layers: LayerState[] = [
      // Index 0 = TOP layer (radio overlay sits on top of base R/G/B below it)
      makeLayer(radioPlane, colormapToRgb(radioCfg.colormap, radioCfg.kind), asBlendMode(radioCfg.blend), true, radioCfg.opacity ?? 0.9),
      makeLayer(rPlane, [1, 0, 0], "add", true, 1),
      makeLayer(gPlane, [0, 1, 0], "add", true, 1),
      makeLayer(bPlane, [0, 0, 1], "add", true, 1),
    ];

    const grade: GradeParams = {
      ...DEFAULT_GRADE,
      ...reloaded!.manifest.defaultGrade,
      autoStretch: false,
    };

    // With overlay ON, center pixel (16, 12 -> canvas y = h - 1 - 12 = 11) gets bright cyan-blue radio boost
    const withRadio = renderComposite(layers, w, h, grade);
    const pxIdx = ((h - 1 - 12) * w + 16) * 4;
    const bgIdx = (0 * w + 0) * 4;

    // Background pixel (no radio) must be strictly neutral R === G === B with autoStretch: false
    expect(withRadio.rgba[bgIdx]).toBe(withRadio.rgba[bgIdx + 1]);
    expect(withRadio.rgba[bgIdx + 1]).toBe(withRadio.rgba[bgIdx + 2]);
    // Center pixel has strong blue radio contribution
    expect(withRadio.rgba[pxIdx + 2]).toBeGreaterThan(withRadio.rgba[bgIdx + 2] + 60);

    // Toggle overlay OFF -> center pixel returns to neutral base
    layers[0].visible = false;
    const withoutRadio = renderComposite(layers, w, h, grade);
    expect(withoutRadio.rgba[pxIdx + 2]).toBe(withoutRadio.rgba[bgIdx + 2]);

    // Save per-project grade state and verify persistence + deletion
    const recipe: StudioRecipe = {
      version: 1,
      savedAt: "2026-12-06T21:33:00.000Z",
      grade: { ...grade, exposure: 0.35 },
      credit,
      layers: [],
    };
    await store.updateRecipe("mrc-0600-399", recipe);
    expect((await store.get("mrc-0600-399"))?.savedRecipe?.grade.exposure).toBe(0.35);

    await store.delete("mrc-0600-399");
    expect(await store.list()).toHaveLength(0);
  });

  it("reports clear inline errors when schema is wrong or referenced FITS files are missing", () => {
    const badManifest = {
      schema: "wrong.schema",
      id: "bad project!",
      name: "",
      subtitle: "Test",
      base: { mode: "rgb-fits", r: "base_r.fits", g: "missing_g.fits", b: "base_b.fits" },
      overlays: [{ id: "o1", label: "Radio", file: "missing_radio.fits", kind: "invalid", blend: "multiply" }],
    };

    const res = validateProjectManifest(badManifest, new Set(["base_r.fits", "base_b.fits"]));
    expect(res.ok).toBe(false);
    if (res.ok) return;

    const joined = res.errors.join("\n");
    expect(joined).toContain('expected "lightfield.project.v1"');
    expect(joined).toContain('Missing base FITS file "missing_g.fits"');
    expect(joined).toContain('Missing overlay FITS file "missing_radio.fits"');
    expect(joined).toContain("kind must be one of");
    expect(joined).toContain("blend must be one of");
  });
});
