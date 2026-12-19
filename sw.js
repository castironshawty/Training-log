/* Offline shell. The page itself is network-first, so an update shows on the next open while you're online;
   offline it falls back to the saved copy. Icons and the manifest are served from cache and refreshed in the background.
   Bump CACHE when you rename or add cached files. */
var CACHE = "trainlog-v3";
var ASSETS = ["./", "index.html", "manifest.webmanifest", "icon-192.png", "icon-512.png", "icon-180.png"];
self.addEventListener("install", function (e) {
  e.waitUntil(caches.open(CACHE).then(function (c) {
    /* cache: "reload" skips the browser's own HTTP cache, so a fresh deploy is never stored as its old self */
    return Promise.all(ASSETS.map(function (a) { return fetch(new Request(a, { cache: "reload" })).then(function (r) { if (r.ok) return c.put(a, r); }); }));
  }).then(function () { return self.skipWaiting(); }));
});
self.addEventListener("activate", function (e) {
  e.waitUntil(caches.keys().then(function (ks) {
    return Promise.all(ks.filter(function (k) { return k !== CACHE; }).map(function (k) { return caches.delete(k); }));
  }).then(function () { return self.clients.claim(); }));
});
self.addEventListener("fetch", function (e) {
  var r = e.request, u = new URL(r.url);
  if (r.method !== "GET" || u.origin !== location.origin) return;
  var isPage = r.mode === "navigate" || /(^|\/)(index\.html)?$/.test(u.pathname);
  if (isPage) {
    e.respondWith(fetch(new Request(r.url, { cache: "no-cache" })).then(function (res) {
      if (res && res.ok) { var cp = res.clone(); caches.open(CACHE).then(function (c) { c.put("index.html", cp); }); }
      return res;
    }).catch(function () { return caches.match("index.html", { ignoreSearch: true }).then(function (h) { return h || caches.match("./", { ignoreSearch: true }); }); }));
    return;
  }
  e.respondWith(caches.match(r, { ignoreSearch: true }).then(function (hit) {
    var net = fetch(r).then(function (res) {
      if (res && res.ok) { var cp = res.clone(); caches.open(CACHE).then(function (c) { c.put(r, cp); }); }
      return res;
    }).catch(function () { return hit; });
    return hit || net;
  }));
});
