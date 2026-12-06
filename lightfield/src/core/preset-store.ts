import type { FitsPlane, StudioRecipe } from "./types";

const STORAGE_KEY = "lightfield:saved-presets:v1";
const MAX_PRESETS = 25;

export interface SavedPreset {
  id: string;
  name: string;
  sourceFile: string;
  savedAt: string;
  recipe: StudioRecipe;
}

export interface StorageLike {
  getItem(key: string): string | null;
  setItem(key: string, value: string): void;
}

function getDefaultStorage(): StorageLike | null {
  try {
    return typeof window !== "undefined" && window.localStorage ? window.localStorage : null;
  } catch {
    return null;
  }
}

export function makePresetId(name: string, sourceFile: string): string {
  const base = (name || sourceFile || "preset").toLowerCase().replace(/[^a-z0-9]+/g, "-").replace(/^-|-$/g, "");
  return `preset:${base || "saved"}`;
}

export function loadSavedPresets(storage: StorageLike | null = getDefaultStorage()): SavedPreset[] {
  if (!storage) return [];
  try {
    const raw = storage.getItem(STORAGE_KEY);
    if (!raw) return [];
    const parsed = JSON.parse(raw);
    if (!Array.isArray(parsed)) return [];
    return parsed.filter(
      (p): p is SavedPreset =>
        Boolean(p && typeof p.id === "string" && typeof p.name === "string" && p.recipe && p.recipe.version === 1)
    );
  } catch {
    return [];
  }
}

export function savePresetFromRecipe(
  recipe: StudioRecipe,
  sourceFile: string,
  storage: StorageLike | null = getDefaultStorage()
): SavedPreset {
  const cleanFile = sourceFile.replace(/\.(png|json)$/i, "");
  const name = (recipe.credit?.title || cleanFile || "Saved Grade").trim();
  const id = makePresetId(name, sourceFile);
  const entry: SavedPreset = {
    id,
    name,
    sourceFile,
    savedAt: new Date().toISOString(),
    recipe,
  };

  if (storage) {
    const existing = loadSavedPresets(storage).filter((p) => p.id !== id);
    const next = [entry, ...existing].slice(0, MAX_PRESETS);
    try {
      storage.setItem(STORAGE_KEY, JSON.stringify(next));
    } catch {
      // Ignore quota errors cleanly
    }
  }

  return entry;
}

/**
 * Determine whether the currently loaded FITS planes satisfy a saved preset's source files.
 * Built-in demos are always reconnectable without user files.
 */
export function isPresetConnected(preset: SavedPreset, loadedPlanes: FitsPlane[]): boolean {
  if (preset.recipe.demoId) return true;
  const requiredFiles = preset.recipe.layers
    .map((l) => l.fileName)
    .filter((f): f is string => Boolean(f));
  if (requiredFiles.length === 0) return loadedPlanes.length > 0;
  const loadedNames = new Set(loadedPlanes.map((p) => p.fileName));
  return requiredFiles.every((f) => loadedNames.has(f));
}
