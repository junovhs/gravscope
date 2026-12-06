import { describe, expect, it } from "vitest";
import { buildAttributionText, buildAutoCredit } from "../src/core/credit";
import { DEMO_DATASETS } from "../src/core/demos";
import { encodeFits2D, parseFitsBuffer } from "../src/core/fits";
import { applyPaletteToLayers, renderComposite } from "../src/core/palettes";
import { embedRecipeInPng, extractRecipeFromPng, isPng } from "../src/core/png-recipe";
import { isPresetConnected, loadSavedPresets, savePresetFromRecipe, type StorageLike } from "../src/core/preset-store";
import { autoBalanceLayers, computeLayerStats, DEFAULT_GRADE, stretchPixel } from "../src/core/stretch";
import type { LayerState, StudioRecipe } from "../src/core/types";
import { pixelToSky, reprojectPlaneToReference, skyToPixel } from "../src/core/wcs";

function makeGaussianStarFrame(
  width: number,
  height: number,
  ra0: number,
  dec0: number,
  scaleArcsec: number,
  rotDeg: number,
  starRa: number,
  starDec: number
): { buffer: ArrayBuffer; expectedX: number; expectedY: number } {
  const scaleDeg = scaleArcsec / 3600;
  const rad = (rotDeg * Math.PI) / 180;
  const cos = Math.cos(rad);
  const sin = Math.sin(rad);

  const headers = {
    OBJECT: "WCS-Test-Star",
    TELESCOP: rotDeg === 0 ? "Euclid" : "Chandra",
    FILTER: rotDeg === 0 ? "VIS" : "X-ray",
    CTYPE1: "RA---TAN",
    CTYPE2: "DEC--TAN",
    CRPIX1: (width + 1) / 2,
    CRPIX2: (height + 1) / 2,
    CRVAL1: ra0,
    CRVAL2: dec0,
    CD1_1: -scaleDeg * cos,
    CD1_2: scaleDeg * sin,
    CD2_1: scaleDeg * sin,
    CD2_2: scaleDeg * cos,
  };

  // Use a temporary 0-filled FITS to extract the exact WCS for placing the star
  const empty = new Float32Array(width * height);
  const tempPlane = parseFitsBuffer(encodeFits2D(width, height, empty, headers), "temp.fits", 4096);
  const starPx = skyToPixel(tempPlane.wcs!, starRa, starDec)!;

  const data = new Float32Array(width * height);
  const sigma = 2.0;
  for (let y = 0; y < height; y++) {
    for (let x = 0; x < width; x++) {
      const d2 = (x - starPx.x) ** 2 + (y - starPx.y) ** 2;
      data[y * width + x] = 10 + 1000 * Math.exp(-d2 / (2 * sigma * sigma));
    }
  }

  return {
    buffer: encodeFits2D(width, height, data, headers),
    expectedX: starPx.x,
    expectedY: starPx.y,
  };
}

function findCentroid(values: Float32Array, width: number, height: number): { x: number; y: number } {
  let sumW = 0;
  let sumX = 0;
  let sumY = 0;
  for (let y = 0; y < height; y++) {
    for (let x = 0; x < width; x++) {
      const v = values[y * width + x];
      if (!Number.isFinite(v)) continue;
      const w = Math.max(0, v - 100);
      if (w > 0) {
        sumW += w;
        sumX += x * w;
        sumY += y * w;
      }
    }
  }
  return { x: sumX / sumW, y: sumY / sumW };
}

describe("Lightfield FITS & TAN WCS Auto-Alignment", () => {
  it("aligns a rotated, differently-scaled second telescope FITS onto the reference sky grid within < 0.15 px", () => {
    const ra0 = 150.12;
    const dec0 = 2.25;
    // Star offset +18 arcsec East, +12 arcsec North from tangent center
    const starRa = ra0 + (18 / 3600) / Math.cos((dec0 * Math.PI) / 180);
    const starDec = dec0 + 12 / 3600;

    const telA = makeGaussianStarFrame(160, 160, ra0, dec0, 0.5, 0, starRa, starDec);
    const telB = makeGaussianStarFrame(140, 140, ra0 + 0.0012, dec0 - 0.0009, 0.8, 31, starRa, starDec);

    const planeA = parseFitsBuffer(telA.buffer, "euclid_vis.fits", 4096);
    const planeB = parseFitsBuffer(telB.buffer, "chandra_rot31.fits", 4096);

    expect(planeA.wcs).not.toBeNull();
    expect(planeB.wcs).not.toBeNull();
    expect(planeB.role).toBe("xray");

    const { values: alignedB, report } = reprojectPlaneToReference(planeB, planeA);
    expect(report.status).toBe("wcs-aligned");
    expect(report.overlapFraction).toBeGreaterThan(0.5);

    const centroidA = findCentroid(planeA.values, planeA.width, planeA.height);
    const centroidAlignedB = findCentroid(alignedB, planeA.width, planeA.height);

    expect(Math.abs(centroidAlignedB.x - centroidA.x)).toBeLessThan(0.15);
    expect(Math.abs(centroidAlignedB.y - centroidA.y)).toBeLessThan(0.15);
  });

  it("preserves exact tangent-point sky coordinates when a FITS plane is downsampled", () => {
    const ra0 = 90.56;
    const dec0 = -39.94;
    const { buffer } = makeGaussianStarFrame(200, 200, ra0, dec0, 0.4, 0, ra0, dec0);
    const downsampled = parseFitsBuffer(buffer, "large.fits", 100);
    expect(downsampled.downsample).toBe(2);
    expect(downsampled.width).toBe(100);
    const centerSky = pixelToSky(downsampled.wcs!, (downsampled.width - 1) / 2, (downsampled.height - 1) / 2);
    expect(Math.abs(centerSky.ra - ra0)).toBeLessThan(1e-5);
    expect(Math.abs(centerSky.dec - dec0)).toBeLessThan(1e-5);
  });
});

describe("Lightfield Stretch, Palettes & Credit Provenance", () => {
  it("stretches monotonically and composites demo datasets across Observatory and Foraxx palettes with provenance", () => {
    const demo = DEMO_DATASETS[0];
    const demoPlanes = demo.buildPlanes();
    const ref = demoPlanes[0];

    const layers: LayerState[] = demoPlanes.map((plane) => {
      const { values, report } = reprojectPlaneToReference(plane, ref);
      return {
        id: plane.id,
        plane,
        alignedValues: values,
        previewValues: values,
        previewWidth: ref.width,
        previewHeight: ref.height,
        stats: computeLayerStats(values),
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

    // Verify all 3 telescopes aligned via TAN WCS
    expect(layers[0].alignment.status).toBe("reference");
    expect(layers[1].alignment.status).toBe("wcs-aligned");
    expect(layers[2].alignment.status).toBe("wcs-aligned");

    autoBalanceLayers(layers);
    applyPaletteToLayers(layers, "observatory");

    const sLow = stretchPixel(layers[0].stats.median + 2 * layers[0].stats.madSigma, layers[0].stats, 0, 1, DEFAULT_GRADE);
    const sHigh = stretchPixel(layers[0].stats.median + 20 * layers[0].stats.madSigma, layers[0].stats, 0, 1, DEFAULT_GRADE);
    expect(sHigh).toBeGreaterThan(sLow);

    const { rgba, histogram } = renderComposite(layers, ref.width, ref.height, { ...DEFAULT_GRADE, palette: "observatory" });
    expect(rgba.length).toBe(ref.width * ref.height * 4);
    const totalPixels = histogram.reduce((a, b) => a + b, 0);
    expect(totalPixels).toBe(ref.width * ref.height);

    const credit = buildAutoCredit(layers);
    const attribution = buildAttributionText(credit, layers);
    expect(attribution).toContain("Euclid");
    expect(attribution).toContain("MeerKAT");
    expect(attribution).toContain("Chandra");
    expect(attribution).toContain("WCS-aligned layers: 2");
  });
});

describe("PNG Embedded Recipe Metadata (iTXt)", () => {
  // Minimal valid 1x1 transparent PNG
  const TINY_PNG = new Uint8Array([
    137, 80, 78, 71, 13, 10, 26, 10,
    0, 0, 0, 13, 73, 72, 68, 82, 0, 0, 0, 1, 0, 0, 0, 1, 8, 6, 0, 0, 0, 31, 21, 196, 137,
    0, 0, 0, 11, 73, 68, 65, 84, 120, 156, 99, 248, 15, 4, 0, 9, 251, 3, 253, 167, 159, 132, 181,
    0, 0, 0, 0, 73, 69, 78, 68, 174, 66, 96, 130,
  ]);

  it("embeds a StudioRecipe into a PNG iTXt chunk, extracts it intact, and replaces without duplicating on re-export", () => {
    expect(extractRecipeFromPng(TINY_PNG)).toBeNull();

    const recipe: StudioRecipe = {
      version: 1,
      savedAt: "2026-12-06T21:22:00.000Z",
      demoId: "cluster-jets",
      grade: { ...DEFAULT_GRADE, palette: "observatory", exposure: 0.45, faintDetail: 78 },
      credit: {
        enabled: true,
        title: "MRC 0600-399",
        subtitle: "TAN WCS · 0.65″/px",
        dataCredit: "Euclid, MeerKAT, Chandra",
        processor: "Spencer Nunamaker",
      },
      layers: [
        {
          fileName: "meerkat_radio_rot24.fits",
          label: "MeerKAT · Radio",
          role: "radio",
          visible: true,
          opacity: 0.9,
          gain: 1.2,
          blackOffset: 1.1,
          blendMode: "screen",
          color: [0.22, 0.76, 1],
        },
      ],
    };

    const withRecipe = embedRecipeInPng(TINY_PNG, recipe);
    expect(isPng(withRecipe)).toBe(true);
    expect(withRecipe.length).toBeGreaterThan(TINY_PNG.length);

    const extracted = extractRecipeFromPng(withRecipe);
    expect(extracted).toEqual(recipe);

    // Re-embedding updated settings must replace the existing chunk cleanly
    const updated: StudioRecipe = { ...recipe, grade: { ...recipe.grade, exposure: -0.3 } };
    const reEmbedded = embedRecipeInPng(withRecipe, updated);
    expect(extractRecipeFromPng(reEmbedded)).toEqual(updated);
    expect(Math.abs(reEmbedded.length - withRecipe.length)).toBeLessThan(10);
  });
});

describe("Browser Preset Persistence & Reconnect Detection", () => {
  it("persists loaded grades, deduplicates updates, and detects disconnected vs connected FITS layers", () => {
    const store = new Map<string, string>();
    const storage: StorageLike = {
      getItem: (k) => store.get(k) ?? null,
      setItem: (k, v) => { store.set(k, v); },
    };

    const customRecipe: StudioRecipe = {
      version: 1,
      savedAt: "2026-12-06T21:25:00.000Z",
      grade: { ...DEFAULT_GRADE, palette: "sho", exposure: 0.6 },
      credit: {
        enabled: true,
        title: "Rosette SHO",
        subtitle: "Narrowband",
        dataCredit: "Local Mono FITS",
        processor: "User",
      },
      layers: [
        {
          fileName: "rosette_ha.fits",
          label: "Halpha",
          role: "ha",
          visible: true,
          opacity: 1,
          gain: 1,
          blackOffset: 0,
          blendMode: "screen",
          color: [0.35, 0.96, 0.32],
        },
      ],
    };

    const saved = savePresetFromRecipe(customRecipe, "rosette-sho.png", storage);
    expect(loadSavedPresets(storage)).toHaveLength(1);

    // Updating the same title replaces in-place rather than duplicating
    savePresetFromRecipe({ ...customRecipe, grade: { ...customRecipe.grade, exposure: 0.9 } }, "rosette-sho.png", storage);
    const reloaded = loadSavedPresets(storage);
    expect(reloaded).toHaveLength(1);
    expect(reloaded[0].recipe.grade.exposure).toBe(0.9);

    // Disconnected when different FITS files are loaded
    const otherPlanes = DEMO_DATASETS[0].buildPlanes();
    expect(isPresetConnected(saved, otherPlanes)).toBe(false);

    // Connected when the matching FITS filename is present
    const matchingPlane = parseFitsBuffer(encodeFits2D(16, 16, new Float32Array(256)), "rosette_ha.fits");
    expect(isPresetConnected(saved, [matchingPlane])).toBe(true);
  });
});

describe("Keyed Normal & Color Blend Modes (Thermal Overlays)", () => {
  it("normal-key preserves sunlit surface where thermal is dark and paints bright lava; color tints while preserving surface luminance", () => {
    const w = 4;
    const h = 4;
    const baseData = new Float32Array(w * h).fill(0.6); // Bright sunlit planetary terrain
    const lavaData = new Float32Array(w * h).fill(0.0);
    lavaData[0] = 0.9; // Hot lava pixel at FITS (0,0) -> canvas bottom-left (0, h-1)
    lavaData[2] = 0.15; // Faint edge pixel: must NEVER darken sunlit terrain into a dark halo!

    const basePlane = parseFitsBuffer(encodeFits2D(w, h, baseData), "base.fits");
    const lavaPlane = parseFitsBuffer(encodeFits2D(w, h, lavaData), "jiram_thermal.fits");
    const baseStats = computeLayerStats(basePlane.values);
    const lavaStats = computeLayerStats(lavaPlane.values);

    const makeLayers = (mode: "normal-key" | "color"): LayerState[] => [
      // Index 0 = TOP layer (thermal lava drawn ON TOP of sunlit terrain at index 1!)
      {
        id: "lava",
        plane: lavaPlane,
        alignedValues: lavaPlane.values,
        previewValues: lavaPlane.values,
        previewWidth: w,
        previewHeight: h,
        stats: lavaStats,
        alignment: { status: "pixel-grid", overlapFraction: 1, pixelScaleArcsec: null, rotationDeg: null, detail: "" },
        visible: true,
        solo: false,
        role: "ir",
        isOverlay: true,
        overlayKind: "thermal",
        colormap: "thermal-fire",
        color: [1, 0.3, 0.1],
        opacity: 1,
        gain: 1,
        blackOffset: 0,
        blendMode: mode,
      },
      {
        id: "base",
        plane: basePlane,
        alignedValues: basePlane.values,
        previewValues: basePlane.values,
        previewWidth: w,
        previewHeight: h,
        stats: baseStats,
        alignment: { status: "reference", overlapFraction: 1, pixelScaleArcsec: null, rotationDeg: null, detail: "" },
        visible: true,
        solo: false,
        role: "luminance",
        color: [1, 1, 1],
        opacity: 1,
        gain: 1,
        blackOffset: 0,
        blendMode: "add",
      },
    ];

    const grade = { ...DEFAULT_GRADE, autoStretch: false, sky: 0, faintDetail: 0, contrast: 0, highlights: 0, saturation: 100 };
    const lavaIdx = ((h - 1) * w + 0) * 4;
    const terrainIdx = ((h - 1) * w + 1) * 4;
    const edgeIdx = ((h - 1) * w + 2) * 4;

    // normal-key: sunlit terrain (where lava=0) stays bright ~153 gray, faint edge never darkens below terrain, lava glows hot
    const resKey = renderComposite(makeLayers("normal-key"), w, h, grade);
    expect(resKey.rgba[terrainIdx]).toBeGreaterThan(140);
    expect(resKey.rgba[terrainIdx]).toBe(resKey.rgba[terrainIdx + 2]);
    expect(resKey.rgba[edgeIdx]).toBeGreaterThanOrEqual(resKey.rgba[terrainIdx]);
    expect(resKey.rgba[lavaIdx]).toBeGreaterThan(220);
    expect(resKey.rgba[lavaIdx]).toBeGreaterThan(resKey.rgba[lavaIdx + 2] + 80);

    // color: terrain stays untouched, lava pixel shifts strongly toward red/orange while keeping brightness
    const resColor = renderComposite(makeLayers("color"), w, h, grade);
    expect(resColor.rgba[terrainIdx]).toBeGreaterThan(140);
    expect(resColor.rgba[lavaIdx]).toBeGreaterThan(resColor.rgba[lavaIdx + 2] + 60);
  });
});
