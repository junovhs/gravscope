import type { StoredProjectBundle } from "./project-bundle";
import type { StudioRecipe } from "./types";

const DB_NAME = "lightfield-projects-v1";
const STORE_NAME = "projects";
const DB_VERSION = 1;

export interface ProjectStore {
  list(): Promise<StoredProjectBundle[]>;
  get(id: string): Promise<StoredProjectBundle | null>;
  put(bundle: StoredProjectBundle): Promise<void>;
  updateRecipe(id: string, recipe: StudioRecipe): Promise<void>;
  delete(id: string): Promise<void>;
}

function openDb(): Promise<IDBDatabase> {
  return new Promise((resolve, reject) => {
    const req = indexedDB.open(DB_NAME, DB_VERSION);
    req.onupgradeneeded = () => {
      const db = req.result;
      if (!db.objectStoreNames.contains(STORE_NAME)) {
        db.createObjectStore(STORE_NAME, { keyPath: "id" });
      }
    };
    req.onsuccess = () => resolve(req.result);
    req.onerror = () => reject(req.error ?? new Error("Failed to open Lightfield IndexedDB."));
  });
}

export class IndexedDbProjectStore implements ProjectStore {
  async list(): Promise<StoredProjectBundle[]> {
    const db = await openDb();
    return new Promise((resolve, reject) => {
      const tx = db.transaction(STORE_NAME, "readonly");
      const req = tx.objectStore(STORE_NAME).getAll();
      req.onsuccess = () => {
        const items = (req.result as StoredProjectBundle[]).sort((a, b) =>
          b.importedAt.localeCompare(a.importedAt)
        );
        resolve(items);
      };
      req.onerror = () => reject(req.error ?? new Error("Failed to list stored projects."));
    });
  }

  async get(id: string): Promise<StoredProjectBundle | null> {
    const db = await openDb();
    return new Promise((resolve, reject) => {
      const tx = db.transaction(STORE_NAME, "readonly");
      const req = tx.objectStore(STORE_NAME).get(id);
      req.onsuccess = () => resolve((req.result as StoredProjectBundle | undefined) ?? null);
      req.onerror = () => reject(req.error ?? new Error("Failed to read stored project."));
    });
  }

  async put(bundle: StoredProjectBundle): Promise<void> {
    const db = await openDb();
    return new Promise((resolve, reject) => {
      const tx = db.transaction(STORE_NAME, "readwrite");
      tx.objectStore(STORE_NAME).put(bundle);
      tx.oncomplete = () => resolve();
      tx.onerror = () => reject(tx.error ?? new Error("Failed to store project bundle."));
    });
  }

  async updateRecipe(id: string, recipe: StudioRecipe): Promise<void> {
    const existing = await this.get(id);
    if (!existing) return;
    await this.put({ ...existing, savedRecipe: recipe });
  }

  async delete(id: string): Promise<void> {
    const db = await openDb();
    return new Promise((resolve, reject) => {
      const tx = db.transaction(STORE_NAME, "readwrite");
      tx.objectStore(STORE_NAME).delete(id);
      tx.oncomplete = () => resolve();
      tx.onerror = () => reject(tx.error ?? new Error("Failed to delete stored project."));
    });
  }
}

export class InMemoryProjectStore implements ProjectStore {
  private map = new Map<string, StoredProjectBundle>();

  async list(): Promise<StoredProjectBundle[]> {
    return [...this.map.values()].sort((a, b) => b.importedAt.localeCompare(a.importedAt));
  }

  async get(id: string): Promise<StoredProjectBundle | null> {
    return this.map.get(id) ?? null;
  }

  async put(bundle: StoredProjectBundle): Promise<void> {
    this.map.set(bundle.id, bundle);
  }

  async updateRecipe(id: string, recipe: StudioRecipe): Promise<void> {
    const existing = this.map.get(id);
    if (!existing) return;
    this.map.set(id, { ...existing, savedRecipe: recipe });
  }

  async delete(id: string): Promise<void> {
    this.map.delete(id);
  }
}

export function createProjectStore(): ProjectStore {
  if (typeof indexedDB !== "undefined") {
    return new IndexedDbProjectStore();
  }
  return new InMemoryProjectStore();
}
