import { defineConfig } from "vite";

// Relative base, so the same build works at a GitHub Pages sub-path or at the site root.
export default defineConfig({ base: "./", build: { target: "es2022" } });
