import { defineConfig } from "vite";

export default defineConfig({
  base: "./",
  build: {
    outDir: "../docs/lightfield/classic",
    emptyOutDir: true,
    sourcemap: true,
    target: "es2022",
  },
});
