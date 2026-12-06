export type FitsHeaderValue = string | number | boolean;
export type FitsHeader = Record<string, FitsHeaderValue>;

export type BandRole =
  | "ha"
  | "oiii"
  | "sii"
  | "red"
  | "green"
  | "blue"
  | "ir"
  | "luminance"
  | "radio"
  | "xray"
  | "unknown";

export type BlendMode =
  | "screen"
  | "add"
  | "lighten"
  | "normal-key"
  | "color"
  | "overlay"
  | "normal";

export type PaletteId =
  | "natural"
  | "sho"
  | "hoo"
  | "foraxx"
  | "observatory";

export interface TanWcs {
  crpix1: number; // 1-based FITS pixel X (adjusted for working downsample)
  crpix2: number; // 1-based FITS pixel Y (adjusted for working downsample)
  crval1: number; // Reference RA in degrees
  crval2: number; // Reference Dec in degrees
  cd11: number;   // deg / px
  cd12: number;
  cd21: number;
  cd22: number;
  det: number;
  inv11: number;  // px / deg
  inv12: number;
  inv21: number;
  inv22: number;
  pixelScaleArcsec: number;
  rotationDeg: number;
  hasSip: boolean;
}

export interface FitsMetadata {
  object: string;
  telescope: string;
  instrument: string;
  filter: string;
  dateObs: string;
  exptime: number | null;
}

export interface FitsPlane {
  id: string;
  fileName: string;
  label: string;
  width: number;
  height: number;
  nativeWidth: number;
  nativeHeight: number;
  downsample: number;
  values: Float32Array;
  header: FitsHeader;
  metadata: FitsMetadata;
  wcs: TanWcs | null;
  role: BandRole;
}

export interface LayerStats {
  median: number;
  madSigma: number;
  p01: number;
  p50: number;
  p99: number;
  p999: number;
  min: number;
  max: number;
  validCount: number;
}

export interface AlignmentReport {
  status: "reference" | "wcs-aligned" | "pixel-grid" | "no-overlap";
  overlapFraction: number;
  pixelScaleArcsec: number | null;
  rotationDeg: number | null;
  detail: string;
}

export interface LayerState {
  id: string;
  plane: FitsPlane;
  alignedValues: Float32Array;
  previewValues: Float32Array;
  previewWidth: number;
  previewHeight: number;
  mask?: Float32Array;             // previewWidth * previewHeight, 1 = show, 0 = hide
  maskOpacity?: number;            // 0..1 strength of painted mask
  maskInverted?: boolean;
  stats: LayerStats;
  alignment: AlignmentReport;
  visible: boolean;
  solo: boolean;
  role: BandRole;
  isOverlay?: boolean;
  overlayKind?: "radio" | "xray" | "thermal" | "detail" | "other";
  colormap?: string;
  color: [number, number, number]; // 0..1 RGB tint
  opacity: number;                 // 0..1
  gain: number;                    // 0.1..4.0
  blackOffset: number;             // in sigma units (-3..+6)
  blendMode: BlendMode;
}

export interface GradeParams {
  autoStretch: boolean;   // false preserves pre-balanced FITS without color cast
  palette: PaletteId;
  exposure: number;       // -2.0 .. +2.0 EV
  sky: number;            // -1.0 .. +2.0 (black point shift in sigma)
  faintDetail: number;    // 0 .. 100 (asinh Q strength)
  midtones: number;       // -50 .. +50
  contrast: number;       // -50 .. +50
  highlights: number;     // 0 .. 100 (highlight rolloff protection)
  saturation: number;     // 0 .. 180 (%)
  warmth: number;         // -50 .. +50
  tint: number;           // -50 .. +50
  scnrGreen: number;      // 0 .. 100 (green cast taming for SHO)
  // Universal overlay controls (automatically exposed in tabs when those layer kinds exist)
  thermalFloor: number;       // -2 .. 5
  thermalGamma: number;       // 45 .. 180
  thermalSaturation: number;  // 0 .. 160
  thermalCore: number;        // 0 .. 100
  radioFloor: number;         // -2 .. 5
  radioGamma: number;         // 45 .. 180
  radioSaturation: number;    // 0 .. 160
  radioSpine: number;         // -45 .. 70
  xrayFloor: number;          // -2 .. 5
  xrayGamma: number;          // 45 .. 180
  xraySaturation: number;     // 0 .. 160
  xrayContrast: number;       // -50 .. 50
}

export interface CreditConfig {
  enabled: boolean;
  showPreview?: boolean;
  title: string;
  subtitle: string;
  dataCredit: string;
  processor: string;
}

export interface StudioRecipe {
  schema?: "lightfield.grade.v1";
  version: 1;
  savedAt: string;
  demoId?: string;
  project?: {
    name: string;
    subtitle: string;
    width: number;
    height: number;
  };
  controls?: Record<string, { min: number; max: number; step: number }>;
  grade: GradeParams;
  credit: CreditConfig;
  layers: Array<{
    id?: string;
    fileName?: string;
    label: string;
    role: BandRole;
    overlayKind?: "radio" | "xray" | "thermal" | "detail" | "other";
    colormap?: string;
    visible: boolean;
    solo?: boolean;
    opacity: number;
    gain: number;
    blackOffset: number;
    blendMode: BlendMode;
    color: [number, number, number];
    maskOpacity?: number;
    maskInverted?: boolean;
    stats?: { median: number; madSigma: number; p99: number; p999: number };
  }>;
}
