import { defineConfig } from "vitest/config";

// Relative base, so the same build works at a GitHub Pages sub-path or at the site root.
// Vitest runs tests/ only: e2e/ holds Playwright tests, which need a browser and servers.
export default defineConfig({ base: "./", build: { target: "es2022" }, test: { include: ["tests/**/*.test.ts"] } });
