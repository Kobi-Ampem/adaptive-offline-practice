// Service worker: precache every file of the build, then serve them from the cache, so the app
// opens and works with no network. scripts/sw-manifest.mjs fills in FILES and VERSION at build.
const VERSION = "__VERSION__";
const FILES = __FILES__;
const CACHE = `oap-${VERSION}`;

self.addEventListener("install", (event) => {
  event.waitUntil(caches.open(CACHE).then((c) => c.addAll(FILES)).then(() => self.skipWaiting()));
});

self.addEventListener("activate", (event) => {
  event.waitUntil(
    caches.keys()
      .then((keys) => Promise.all(keys.filter((k) => k.startsWith("oap-") && k !== CACHE).map((k) => caches.delete(k))))
      .then(() => self.clients.claim()),
  );
});

self.addEventListener("fetch", (event) => {
  const req = event.request;
  // Only this app's own files; answers posted to the sync server always go to the network.
  if (req.method !== "GET" || new URL(req.url).origin !== self.location.origin) return;
  // ignoreVary: servers may answer with "Vary: Origin", and a module script is requested with
  // an Origin header that the precache request did not have, so a strict match finds nothing
  // and the app fails to start offline (docs/LOG.md, 26 Nov).
  if (req.mode === "navigate") {
    event.respondWith(caches.match("./index.html", { ignoreVary: true }).then((hit) => hit || fetch(req)));
    return;
  }
  event.respondWith(caches.match(req, { ignoreVary: true }).then((hit) => hit || fetch(req)));
});
