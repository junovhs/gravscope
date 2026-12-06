import { encodeFits2D, parseFitsBuffer } from "./fits";
import type { FitsPlane, PaletteId } from "./types";

export interface DemoDataset {
  id: string;
  name: string;
  subtitle: string;
  recommendedPalette: PaletteId;
  creditTitle: string;
  creditData: string;
  buildPlanes: () => FitsPlane[];
}

function seededNoise(seed: number): () => number {
  let s = seed >>> 0;
  return () => {
    s = (s * 1664525 + 1013904223) >>> 0;
    return s / 4294967296;
  };
}

function makeTanHeaders(
  width: number,
  height: number,
  ra0: number,
  dec0: number,
  scaleArcsec: number,
  rotDeg: number,
  extra: Record<string, string | number>
): Record<string, string | number> {
  const scaleDeg = scaleArcsec / 3600;
  const rad = (rotDeg * Math.PI) / 180;
  const cos = Math.cos(rad);
  const sin = Math.sin(rad);
  return {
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
    ...extra,
  };
}

function renderSkyToWcsFrame(
  width: number,
  height: number,
  scaleArcsec: number,
  rotDeg: number,
  evalSkyArcsec: (dxArcsec: number, dyArcsec: number) => number,
  noiseSigma: number,
  seed: number
): Float32Array {
  const out = new Float32Array(width * height);
  const rand = seededNoise(seed);
  const rad = (rotDeg * Math.PI) / 180;
  const cos = Math.cos(rad);
  const sin = Math.sin(rad);
  const cx = (width - 1) / 2;
  const cy = (height - 1) / 2;

  for (let y = 0; y < height; y++) {
    for (let x = 0; x < width; x++) {
      const px = (x - cx) * scaleArcsec;
      const py = (y - cy) * scaleArcsec;
      // Rotate into sky East/North arcsec
      const east = -px * cos + py * sin;
      const north = px * sin + py * cos;
      const g1 = (rand() + rand() + rand() - 1.5) * noiseSigma;
      out[y * width + x] = 100 + evalSkyArcsec(east, north) + g1;
    }
  }
  return out;
}

export const DEMO_DATASETS: DemoDataset[] = [
  {
    id: "cluster-jets",
    name: "Cluster Bent Jets (3-Telescope WCS Demo)",
    subtitle: "Optical (0°), MeerKAT Radio (rotated +24°), Chandra X-Ray (rotated −14°) auto-aligned via TAN WCS",
    recommendedPalette: "observatory",
    creditTitle: "Bent Radio Jets · Synthetic WCS Benchmark",
    creditData: "Simulated Euclid VIS + MeerKAT L-band + Chandra ACIS (TAN WCS)",
    buildPlanes: () => {
      const ra0 = 90.56;
      const dec0 = -39.94;
      const stars = Array.from({ length: 75 }, (_, i) => {
        const r = seededNoise(900 + i);
        return { e: (r() - 0.5) * 320, n: (r() - 0.5) * 200, amp: 80 + r() * 900, sig: 1.3 + r() * 1.1 };
      });

      const optical = renderSkyToWcsFrame(
        520, 340, 0.65, 0,
        (e, n) => {
          let v = 1400 * Math.exp(-(e * e + (n * 1.25) ** 2) / 140);
          v += 420 * Math.exp(-((e - 42) ** 2 + (n + 26) ** 2) / 75);
          v += 310 * Math.exp(-((e + 58) ** 2 + (n - 34) ** 2) / 90);
          for (const s of stars) {
            const d2 = (e - s.e) ** 2 + (n - s.n) ** 2;
            if (d2 < 80) v += s.amp * Math.exp(-d2 / (2 * s.sig * s.sig));
          }
          return v;
        },
        2.4, 101
      );

      const radio = renderSkyToWcsFrame(
        420, 320, 0.85, 24,
        (e, n) => {
          // Bent double-scythe jets turning east (+e)
          let v = 350 * Math.exp(-(e * e + n * n) / 90);
          for (let t = 0; t <= 1; t += 0.025) {
            const je = t < 0.35 ? t * 14 : 5 + (t - 0.35) * 145;
            const jn = t < 0.35 ? t * 115 : 40 + Math.sin((t - 0.35) * 3.8) * 10;
            const dN = (e - je) ** 2 + (n - jn) ** 2;
            const dS = (e - je * 0.78) ** 2 + (n + jn * 0.86) ** 2;
            v += 52 * Math.exp(-dN / (52 + t * 160));
            v += 42 * Math.exp(-dS / (48 + t * 130));
          }
          return v;
        },
        3.5, 202
      );

      const xray = renderSkyToWcsFrame(
        380, 280, 1.05, -14,
        (e, n) => {
          const core = 260 * Math.exp(-((e + 36) ** 2 / 3800 + (n - 4) ** 2 / 2400));
          const wake = 160 * Math.exp(-((e + 78) ** 2 / 6400 + (n + 8) ** 2 / 3600));
          return core + wake;
        },
        2.8, 303
      );

      const bOpt = encodeFits2D(520, 340, optical, makeTanHeaders(520, 340, ra0, dec0, 0.65, 0, { OBJECT: "MRC-Demo", TELESCOP: "Euclid", INSTRUME: "VIS", FILTER: "VIS" }));
      const bRad = encodeFits2D(420, 320, radio, makeTanHeaders(420, 320, ra0, dec0, 0.85, 24, { OBJECT: "MRC-Demo", TELESCOP: "MeerKAT", INSTRUME: "L-band", FILTER: "Radio 1.28 GHz" }));
      const bXry = encodeFits2D(380, 280, xray, makeTanHeaders(380, 280, ra0, dec0, 1.05, -14, { OBJECT: "MRC-Demo", TELESCOP: "Chandra", INSTRUME: "ACIS", FILTER: "X-ray 0.5-2 keV" }));

      return [
        parseFitsBuffer(bOpt, "euclid_vis_optical.fits"),
        parseFitsBuffer(bRad, "meerkat_radio_rot24.fits"),
        parseFitsBuffer(bXry, "chandra_xray_rot-14.fits"),
      ];
    },
  },
  {
    id: "sho-nebula",
    name: "Emission Nebula (SHO / Foraxx Narrowband)",
    subtitle: "Plate-solved Hα, OIII (rotated +11°), and SII (rotated −7°) stacks ready for SHO / HOO / Foraxx",
    recommendedPalette: "foraxx",
    creditTitle: "Ionization Front · Narrowband WCS Demo",
    creditData: "Simulated Hα + OIII + SII Narrowband FITS (TAN WCS)",
    buildPlanes: () => {
      const ra0 = 312.5;
      const dec0 = 44.2;
      const stars = Array.from({ length: 90 }, (_, i) => {
        const r = seededNoise(1400 + i);
        return { e: (r() - 0.5) * 420, n: (r() - 0.5) * 280, amp: 120 + r() * 1000 };
      });
      const starField = (e: number, n: number): number => {
        let s = 0;
        for (const st of stars) {
          const d2 = (e - st.e) ** 2 + (n - st.n) ** 2;
          if (d2 < 45) s += st.amp * Math.exp(-d2 / 3.4);
        }
        return s;
      };

      const ha = renderSkyToWcsFrame(
        500, 340, 0.85, 0,
        (e, n) => {
          const ridge = Math.exp(-((n - 28 * Math.sin(e / 55)) ** 2) / 1400) * 320;
          const cloud = 210 * Math.exp(-((e + 40) ** 2 / 9500 + (n - 12) ** 2 / 4800));
          const pillar = 260 * Math.exp(-((e - 52) ** 2 / 650 + (n + 20) ** 2 / 2400));
          return ridge + cloud + pillar + starField(e, n) * 0.5;
        },
        2.5, 404
      );
      const oiii = renderSkyToWcsFrame(
        460, 320, 0.92, 11,
        (e, n) => {
          const core = 380 * Math.exp(-((e - 10) ** 2 / 5200 + (n + 14) ** 2 / 3400));
          const shell = 190 * Math.exp(-((Math.hypot(e, n) - 62) ** 2) / 480);
          return core + shell + starField(e, n) * 0.45;
        },
        2.6, 505
      );
      const sii = renderSkyToWcsFrame(
        480, 330, 0.88, -7,
        (e, n) => {
          const rim = 290 * Math.exp(-((n - 28 * Math.sin(e / 55) + 18) ** 2) / 620);
          const dust = 160 * Math.exp(-((e + 65) ** 2 / 5000 + (n + 28) ** 2 / 3200));
          return rim + dust + starField(e, n) * 0.35;
        },
        2.7, 606
      );

      const bHa = encodeFits2D(500, 340, ha, makeTanHeaders(500, 340, ra0, dec0, 0.85, 0, { OBJECT: "Nebula-Demo", TELESCOP: "Demo 130mm", INSTRUME: "Mono CMOS", FILTER: "Halpha" }));
      const bO3 = encodeFits2D(460, 320, oiii, makeTanHeaders(460, 320, ra0, dec0, 0.92, 11, { OBJECT: "Nebula-Demo", TELESCOP: "Demo 130mm", INSTRUME: "Mono CMOS", FILTER: "OIII" }));
      const bS2 = encodeFits2D(480, 330, sii, makeTanHeaders(480, 330, ra0, dec0, 0.88, -7, { OBJECT: "Nebula-Demo", TELESCOP: "Demo 130mm", INSTRUME: "Mono CMOS", FILTER: "SII" }));

      return [
        parseFitsBuffer(bS2, "nebula_sii_rot-7.fits"),
        parseFitsBuffer(bHa, "nebula_halpha.fits"),
        parseFitsBuffer(bO3, "nebula_oiii_rot11.fits"),
      ];
    },
  },
];
