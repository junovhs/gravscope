import type { BandRole, BlendMode, CreditConfig, GradeParams, PaletteId, StudioRecipe } from "./types";

export const PROJECT_BUNDLE_SCHEMA = "lightfield.project.v1" as const;
export const CREDIT_SCHEMA = "lightfield.credit.v1" as const;

export type ProjectOverlayKind = "radio" | "xray" | "thermal" | "detail" | "other";
export type ProjectOverlayBlend = "screen" | "add" | "lighten" | "normal-key" | "color" | "overlay" | "normal";

export interface ProjectBaseConfig {
  mode: "rgb-fits";
  r: string;
  g: string;
  b: string;
  detail?: string;
}

export interface ProjectOverlayConfig {
  id: string;
  label: string;
  file: string;
  kind: ProjectOverlayKind;
  blend: ProjectOverlayBlend;
  colormap?: string;
  enabled?: boolean;
  opacity?: number;
  floor?: number;
}

export interface LightfieldCreditV1 {
  schema?: typeof CREDIT_SCHEMA;
  enabled?: boolean;
  title?: string;
  subtitle?: string;
  dataCredit?: string;
  processor?: string;
}

export interface ProjectBundleManifest {
  schema: typeof PROJECT_BUNDLE_SCHEMA;
  id: string;
  name: string;
  subtitle: string;
  base: ProjectBaseConfig;
  overlays: ProjectOverlayConfig[];
  defaultGrade?: Partial<GradeParams>;
  credit?: LightfieldCreditV1;
}

export interface StoredProjectBundle {
  id: string;
  importedAt: string;
  manifest: ProjectBundleManifest;
  files: Record<string, ArrayBuffer>;
  savedRecipe?: StudioRecipe;
}

export type BundleValidationResult =
  | { ok: true; manifest: ProjectBundleManifest }
  | { ok: false; errors: string[] };

export const COLORMAP_CHOICES: Array<{ id: string; label: string; rgb: [number, number, number] }> = [
  { id: "cyan-ice", label: "Cyan Ice (Radio)", rgb: [0.22, 0.76, 1.0] },
  { id: "crimson-xray", label: "Crimson X-Ray", rgb: [0.92, 0.16, 0.26] },
  { id: "thermal-fire", label: "Thermal Fire", rgb: [1.0, 0.48, 0.14] },
  { id: "gold-dust", label: "Gold Dust", rgb: [0.95, 0.78, 0.34] },
  { id: "emerald", label: "Emerald", rgb: [0.24, 0.9, 0.56] },
  { id: "violet", label: "Violet", rgb: [0.68, 0.42, 1.0] },
  { id: "neutral", label: "Neutral Detail", rgb: [0.96, 0.95, 0.92] },
];

const VALID_KINDS = new Set<ProjectOverlayKind>(["radio", "xray", "thermal", "detail", "other"]);
const VALID_BLENDS = new Set<ProjectOverlayBlend>(["screen", "add", "lighten", "normal-key", "color", "overlay", "normal"]);
const VALID_PALETTES = new Set<PaletteId>(["natural", "sho", "hoo", "foraxx", "observatory"]);
const SLUG_RE = /^[a-z0-9][a-z0-9._-]{0,63}$/i;

export function colormapToRgb(colormap: string | undefined, kind: ProjectOverlayKind): [number, number, number] {
  if (colormap) {
    const clean = colormap.trim().toLowerCase();
    if (/^#[0-9a-f]{6}$/.test(clean)) {
      return [
        parseInt(clean.slice(1, 3), 16) / 255,
        parseInt(clean.slice(3, 5), 16) / 255,
        parseInt(clean.slice(5, 7), 16) / 255,
      ];
    }
    const found = COLORMAP_CHOICES.find((c) => c.id === clean);
    if (found) return [...found.rgb] as [number, number, number];
  }
  switch (kind) {
    case "radio": return [0.22, 0.76, 1.0];
    case "xray": return [0.92, 0.16, 0.26];
    case "thermal": return [1.0, 0.48, 0.14];
    case "detail": return [0.96, 0.95, 0.92];
    default: return [0.82, 0.88, 1.0];
  }
}

export function overlayKindToBandRole(kind: ProjectOverlayKind): BandRole {
  switch (kind) {
    case "radio": return "radio";
    case "xray": return "xray";
    case "thermal": return "ir";
    case "detail": return "luminance";
    default: return "unknown";
  }
}

function isSafeRelPath(path: string): boolean {
  return Boolean(path) && !path.startsWith("/") && !path.split("/").includes("..");
}

function normalizePath(p: string): string {
  return p.replace(/\\/g, "/").replace(/^\.\//, "").trim();
}

export function validateProjectManifest(raw: unknown, availableFiles: Set<string>): BundleValidationResult {
  const errors: string[] = [];
  if (!raw || typeof raw !== "object" || Array.isArray(raw)) {
    return { ok: false, errors: ["lightfield-project.json must contain a JSON object."] };
  }

  const obj = raw as Record<string, unknown>;
  if (obj.schema !== PROJECT_BUNDLE_SCHEMA) {
    errors.push(`Invalid or missing "schema": expected "${PROJECT_BUNDLE_SCHEMA}".`);
  }
  if (typeof obj.id !== "string" || !SLUG_RE.test(obj.id.trim())) {
    errors.push('Field "id" is required and must be a URL-safe slug (e.g. "mrc-0600-399").');
  }
  if (typeof obj.name !== "string" || !obj.name.trim()) {
    errors.push('Field "name" is required and must be a non-empty string.');
  }
  if (typeof obj.subtitle !== "string") {
    errors.push('Field "subtitle" is required (use a short framing/instrument summary string).');
  }

  // Validate base
  const baseRaw = obj.base as Record<string, unknown> | undefined;
  let base: ProjectBaseConfig = { mode: "rgb-fits", r: "", g: "", b: "" };
  if (!baseRaw || typeof baseRaw !== "object" || Array.isArray(baseRaw)) {
    errors.push('Field "base" is required and must be an object.');
  } else {
    if (baseRaw.mode !== "rgb-fits") {
      errors.push('Field "base.mode" must be "rgb-fits".');
    }
    const r = typeof baseRaw.r === "string" ? normalizePath(baseRaw.r) : "";
    const g = typeof baseRaw.g === "string" ? normalizePath(baseRaw.g) : "";
    const b = typeof baseRaw.b === "string" ? normalizePath(baseRaw.b) : "";
    const detail = typeof baseRaw.detail === "string" && baseRaw.detail.trim() ? normalizePath(baseRaw.detail) : undefined;

    for (const [channel, file] of [["base.r", r], ["base.g", g], ["base.b", b]] as const) {
      if (!file || !isSafeRelPath(file)) {
        errors.push(`Field "${channel}" must be a valid relative FITS filename.`);
      } else if (!availableFiles.has(file)) {
        errors.push(`Missing base FITS file "${file}" referenced by "${channel}".`);
      }
    }
    if (detail !== undefined) {
      if (!isSafeRelPath(detail)) {
        errors.push('Field "base.detail" must be a valid relative FITS filename.');
      } else if (!availableFiles.has(detail)) {
        errors.push(`Missing detail FITS file "${detail}" referenced by "base.detail".`);
      }
    }
    base = { mode: "rgb-fits", r, g, b, ...(detail ? { detail } : {}) };
  }

  // Validate overlays
  const overlays: ProjectOverlayConfig[] = [];
  if (!Array.isArray(obj.overlays)) {
    errors.push('Field "overlays" is required and must be an array (use [] if none).');
  } else {
    const seenIds = new Set<string>();
    obj.overlays.forEach((entry, idx) => {
      if (!entry || typeof entry !== "object" || Array.isArray(entry)) {
        errors.push(`overlays[${idx}] must be an object.`);
        return;
      }
      const o = entry as Record<string, unknown>;
      const oid = typeof o.id === "string" ? o.id.trim() : "";
      const label = typeof o.label === "string" ? o.label.trim() : "";
      const file = typeof o.file === "string" ? normalizePath(o.file) : "";
      const kind = o.kind as ProjectOverlayKind;
      const blend = o.blend as ProjectOverlayBlend;

      if (!oid) errors.push(`overlays[${idx}].id is required.`);
      else if (seenIds.has(oid)) errors.push(`Duplicate overlay id "${oid}".`);
      else seenIds.add(oid);

      if (!label) errors.push(`overlays[${idx}].label is required.`);
      if (!file || !isSafeRelPath(file)) {
        errors.push(`overlays[${idx}].file must be a valid relative FITS filename.`);
      } else if (!availableFiles.has(file)) {
        errors.push(`Missing overlay FITS file "${file}" referenced by overlays[${idx}] ("${label || oid}").`);
      }
      if (!VALID_KINDS.has(kind)) {
        errors.push(`overlays[${idx}].kind must be one of radio | xray | thermal | detail | other.`);
      }
      if (!VALID_BLENDS.has(blend)) {
        errors.push(`overlays[${idx}].blend must be one of screen | add | lighten | normal-key | color | overlay | normal.`);
      }

      const opacity = typeof o.opacity === "number" && Number.isFinite(o.opacity) ? Math.max(0, Math.min(1, o.opacity)) : 0.85;
      const floor = typeof o.floor === "number" && Number.isFinite(o.floor) ? Math.max(-3, Math.min(6, o.floor)) : 1.0;
      const enabled = typeof o.enabled === "boolean" ? o.enabled : true;
      const colormap = typeof o.colormap === "string" && o.colormap.trim() ? o.colormap.trim() : undefined;

      overlays.push({ id: oid, label, file, kind, blend, colormap, enabled, opacity, floor });
    });
  }

  // Optional defaultGrade
  let defaultGrade: Partial<GradeParams> | undefined;
  if (obj.defaultGrade !== undefined) {
    if (!obj.defaultGrade || typeof obj.defaultGrade !== "object" || Array.isArray(obj.defaultGrade)) {
      errors.push('Field "defaultGrade" must be an object if provided.');
    } else {
      const dg = obj.defaultGrade as Record<string, unknown>;
      defaultGrade = {};
      if (typeof dg.autoStretch === "boolean") defaultGrade.autoStretch = dg.autoStretch;
      if (typeof dg.palette === "string" && VALID_PALETTES.has(dg.palette as PaletteId)) {
        defaultGrade.palette = dg.palette as PaletteId;
      }
      const numKeys = ["exposure", "sky", "faintDetail", "midtones", "contrast", "highlights", "saturation", "warmth", "tint", "scnrGreen"] as const;
      for (const k of numKeys) {
        if (typeof dg[k] === "number" && Number.isFinite(dg[k])) {
          (defaultGrade as Record<string, number>)[k] = dg[k];
        }
      }
    }
  }

  // Optional credit (lightfield.credit.v1)
  let credit: LightfieldCreditV1 | undefined;
  if (obj.credit !== undefined) {
    if (!obj.credit || typeof obj.credit !== "object" || Array.isArray(obj.credit)) {
      errors.push('Field "credit" must be an object if provided.');
    } else {
      const c = obj.credit as Record<string, unknown>;
      if (c.schema !== undefined && c.schema !== CREDIT_SCHEMA) {
        errors.push(`Field "credit.schema" must be "${CREDIT_SCHEMA}" if specified.`);
      }
      credit = {
        schema: CREDIT_SCHEMA,
        enabled: typeof c.enabled === "boolean" ? c.enabled : true,
        title: typeof c.title === "string" ? c.title.trim() : undefined,
        subtitle: typeof c.subtitle === "string" ? c.subtitle.trim() : undefined,
        dataCredit: typeof c.dataCredit === "string" ? c.dataCredit.trim() : undefined,
        processor: typeof c.processor === "string" ? c.processor.trim() : undefined,
      };
    }
  }

  if (errors.length > 0) {
    return { ok: false, errors };
  }

  return {
    ok: true,
    manifest: {
      schema: PROJECT_BUNDLE_SCHEMA,
      id: (obj.id as string).trim(),
      name: (obj.name as string).trim(),
      subtitle: (obj.subtitle as string).trim(),
      base,
      overlays,
      ...(defaultGrade ? { defaultGrade } : {}),
      ...(credit ? { credit } : {}),
    },
  };
}

export function manifestCreditToConfig(manifest: ProjectBundleManifest): CreditConfig {
  const c = manifest.credit;
  return {
    enabled: c?.enabled ?? true,
    title: c?.title || manifest.name,
    subtitle: c?.subtitle || manifest.subtitle,
    dataCredit: c?.dataCredit || "Public FITS Archive Data",
    processor: c?.processor || "Processed in Lightfield",
  };
}

export function requiredManifestFiles(manifest: ProjectBundleManifest): string[] {
  const files = [manifest.base.r, manifest.base.g, manifest.base.b];
  if (manifest.base.detail) files.push(manifest.base.detail);
  for (const o of manifest.overlays) files.push(o.file);
  return [...new Set(files)];
}

/**
 * Validate a folder's file map and pack all referenced FITS blobs into a StoredProjectBundle.
 */
export async function buildBundleFromFileMap(
  fileMap: Map<string, { text: () => Promise<string>; arrayBuffer: () => Promise<ArrayBuffer> }>
): Promise<{ ok: true; bundle: StoredProjectBundle } | { ok: false; errors: string[] }> {
  const manifestFile = fileMap.get("lightfield-project.json");
  if (!manifestFile) {
    return {
      ok: false,
      errors: ['Missing "lightfield-project.json" at the root of the dropped project folder.'],
    };
  }

  let parsedJson: unknown;
  try {
    parsedJson = JSON.parse(await manifestFile.text());
  } catch (err) {
    return {
      ok: false,
      errors: [`Invalid JSON in lightfield-project.json: ${err instanceof Error ? err.message : String(err)}`],
    };
  }

  const available = new Set(fileMap.keys());
  const validation = validateProjectManifest(parsedJson, available);
  if (!validation.ok) return validation;

  const { manifest } = validation;
  const files: Record<string, ArrayBuffer> = {};
  for (const relPath of requiredManifestFiles(manifest)) {
    const handle = fileMap.get(relPath);
    if (!handle) {
      return { ok: false, errors: [`Missing referenced FITS file "${relPath}".`] };
    }
    files[relPath] = await handle.arrayBuffer();
  }

  return {
    ok: true,
    bundle: {
      id: manifest.id,
      importedAt: new Date().toISOString(),
      manifest,
      files,
    },
  };
}

/**
 * Normalize an `<input webkitdirectory>` FileList into a root-relative Map<path, File>.
 */
export function collectFolderFilesFromInput(fileList: FileList | File[]): Map<string, File> {
  const map = new Map<string, File>();
  const list = [...fileList];
  for (const f of list) {
    const rawRel = (f as File & { webkitRelativePath?: string }).webkitRelativePath || f.name;
    const parts = rawRel.replace(/\\/g, "/").split("/").filter(Boolean);
    const rel = parts.length > 1 ? parts.slice(1).join("/") : parts[0] || f.name;
    map.set(normalizePath(rel), f);
  }
  return map;
}

interface WebkitEntryLike {
  isFile: boolean;
  isDirectory: boolean;
  name: string;
  file?: (cb: (f: File) => void, err?: (e: unknown) => void) => void;
  createReader?: () => { readEntries: (cb: (entries: WebkitEntryLike[]) => void, err?: (e: unknown) => void) => void };
}

async function readAllDirEntries(dir: WebkitEntryLike): Promise<WebkitEntryLike[]> {
  if (!dir.createReader) return [];
  const reader = dir.createReader();
  const out: WebkitEntryLike[] = [];
  while (true) {
    const batch = await new Promise<WebkitEntryLike[]>((resolve, reject) => {
      reader.readEntries(resolve, reject);
    });
    if (batch.length === 0) break;
    out.push(...batch);
  }
  return out;
}

async function walkEntry(entry: WebkitEntryLike, prefix: string, out: Map<string, File>): Promise<void> {
  if (entry.isFile && entry.file) {
    const f = await new Promise<File>((resolve, reject) => entry.file!(resolve, reject));
    const rel = prefix ? `${prefix}/${entry.name}` : entry.name;
    out.set(normalizePath(rel), f);
    return;
  }
  if (entry.isDirectory) {
    const children = await readAllDirEntries(entry);
    const nextPrefix = prefix ? `${prefix}/${entry.name}` : entry.name;
    for (const child of children) {
      await walkEntry(child, nextPrefix, out);
    }
  }
}

/**
 * Detect whether a DragEvent DataTransfer contains a dropped directory (or project manifest)
 * and recursively collect its root-relative files via webkitGetAsEntry().
 */
export async function collectFolderFilesFromDrop(dataTransfer: DataTransfer): Promise<Map<string, File> | null> {
  const items = dataTransfer.items ? [...dataTransfer.items] : [];
  const entries: WebkitEntryLike[] = [];
  for (const item of items) {
    const raw = (item as DataTransferItem & { webkitGetAsEntry?: () => unknown }).webkitGetAsEntry?.();
    if (raw && typeof raw === "object") {
      entries.push(raw as WebkitEntryLike);
    }
  }

  const dirEntry = entries.find((e) => e.isDirectory);
  if (dirEntry) {
    const map = new Map<string, File>();
    const children = await readAllDirEntries(dirEntry);
    for (const child of children) {
      await walkEntry(child, "", map);
    }
    return map;
  }

  // Also support dropping the loose contents of a project folder together (if lightfield-project.json is included)
  const files = [...dataTransfer.files];
  if (files.some((f) => f.name === "lightfield-project.json")) {
    const map = new Map<string, File>();
    for (const f of files) {
      map.set(normalizePath(f.name), f);
    }
    return map;
  }

  return null;
}

export function asBlendMode(b: ProjectOverlayBlend): BlendMode {
  return b;
}
