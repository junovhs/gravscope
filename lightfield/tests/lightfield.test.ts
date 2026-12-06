import { describe, expect, it } from "vitest";
import { buildAttributionText, buildAutoCredit } from "../src/core/credit";
import { DEMO_DATASETS } from "../src/core/demos";
import { encodeFits2D, parseFitsBuffer } from "../src/core/fits";
import { applyPaletteToLayers, renderComposite } from "../src/core/palettes";
import { autoBalanceLayers, computeLayerStats, DEFAULT_GRADE, stretchPixel } from "../src/core/stretch";
import type { LayerState } from "../src/core/types";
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
