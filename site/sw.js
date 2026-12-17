const CACHE = 'cards-eb67d685';
const SHELL = ["./", "index.html", "app.webmanifest", "icon-180.png", "icon-192.png", "spire/thumb.jpg", "mrgc/thumb.jpg", "sheetrisk/thumb.jpg", "gclevel/thumb.jpg", "surgency/thumb.jpg", "recon/thumb.jpg", "dealmap/thumb.jpg", "unit561/thumb.jpg"];
self.addEventListener('install', e => { e.waitUntil(caches.open(CACHE).then(c => c.addAll(SHELL))); self.skipWaiting(); });
self.addEventListener('activate', e => { e.waitUntil(caches.keys().then(ks => Promise.all(ks.filter(k => k !== CACHE).map(k => caches.delete(k))))); self.clients.claim(); });
self.addEventListener('fetch', e => {
  if (e.request.method !== 'GET') return;
  e.respondWith(fetch(e.request).then(r => {
    if (r.ok) { const copy = r.clone(); caches.open(CACHE).then(c => c.put(e.request, copy)); }
    return r;
  }).catch(() => caches.match(e.request, { ignoreSearch: true })));
});
