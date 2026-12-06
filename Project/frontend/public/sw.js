// Read-only offline cache for the app shell and GET responses of the Overview, Dashboard and Map views.
// POST responses (for example projection runs and questions) are never cached.
const CACHE = "bhuvistara-shell-v1";
const SHELL = ["/", "/dashboard", "/map", "/manifest.json", "/icons/icon-192.png", "/icons/icon-512.png"];
const CACHEABLE_API = ["/api/v1/dashboard/", "/api/v1/geo/", "/api/v1/indicators", "/api/v1/search/related", "/api/v1/projections/models", "/api/v1/health"];

self.addEventListener("install", (event) => {
  event.waitUntil(caches.open(CACHE).then((cache) => cache.addAll(SHELL)).then(() => self.skipWaiting()));
});

self.addEventListener("activate", (event) => {
  event.waitUntil(
    caches.keys().then((keys) => Promise.all(keys.filter((k) => k !== CACHE).map((k) => caches.delete(k)))).then(() => self.clients.claim()),
  );
});

function isCacheableApi(pathname) {
  return CACHEABLE_API.some((prefix) => pathname.startsWith(prefix));
}

self.addEventListener("fetch", (event) => {
  const req = event.request;
  if (req.method !== "GET") return;
  const url = new URL(req.url);
  if (url.origin !== self.location.origin) return;

  if (url.pathname.startsWith("/_next/static/")) {
    event.respondWith(
      caches.match(req).then((hit) => hit || fetch(req).then((res) => {
        const copy = res.clone();
        caches.open(CACHE).then((c) => c.put(req, copy));
        return res;
      })),
    );
    return;
  }

  const shouldCache = req.mode === "navigate" || isCacheableApi(url.pathname) || SHELL.includes(url.pathname);
  if (!shouldCache) return;

  event.respondWith(
    fetch(req)
      .then((res) => {
        if (res.ok) {
          const copy = res.clone();
          caches.open(CACHE).then((c) => c.put(req, copy));
        }
        return res;
      })
      .catch(() =>
        caches.match(req).then((hit) => hit || (req.mode === "navigate" ? caches.match("/") : Response.error())),
      ),
  );
});
