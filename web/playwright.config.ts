import { defineConfig } from "@playwright/test";

// The built app (with its service worker) and a real sync server with an empty database.
const SYNC = "http://127.0.0.1:8765";
// The project's virtualenv locally; plain `python` in CI (set PYTHON=python).
const PYTHON = process.env.PYTHON ?? ".venv/bin/python";
export default defineConfig({
  testDir: "e2e",
  timeout: 60_000,
  // The installed Google Chrome (also present on GitHub runners), so no browser download.
  use: { baseURL: "http://127.0.0.1:4173", browserName: "chromium", channel: "chrome" },
  webServer: [
    {
      command: `VITE_SYNC_URL=${SYNC} npm run build && npx vite preview --host 127.0.0.1 --port 4173 --strictPort`,
      url: "http://127.0.0.1:4173",
      reuseExistingServer: false,
    },
    {
      command: `rm -f /tmp/oap-e2e.sqlite3 && cd .. && OAP_DB=/tmp/oap-e2e.sqlite3 ${PYTHON} -m uvicorn oap.server:create_app --factory --host 127.0.0.1 --port 8765`,
      url: `${SYNC}/api/class/none`,
      reuseExistingServer: false,
    },
  ],
});
