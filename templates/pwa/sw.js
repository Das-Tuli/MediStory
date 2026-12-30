{% load static %}/* MediStory service worker.
   Caches only the offline page and public static files. Pages, API responses, uploaded media and
   anything personal (messages, credentials, profiles) are NEVER stored, so logging out leaves nothing behind. */
const VERSION = 'medistory-v1';
const STATIC_CACHE = VERSION + '-static';
const OFFLINE_URL = '{% url "offline" %}';
const PRECACHE = [
  OFFLINE_URL,
  '{% static "css/theme.css" %}',
  '{% static "icons/icon-192.png" %}',
  '{% static "icons/icon-512.png" %}'
];
const CDN_HOSTS = ['cdn.tailwindcss.com', 'unpkg.com', 'cdn.jsdelivr.net', 'fonts.googleapis.com', 'fonts.gstatic.com'];

self.addEventListener('install', (event) => {
  event.waitUntil(caches.open(STATIC_CACHE).then((cache) => cache.addAll(PRECACHE)).then(() => self.skipWaiting()));
});

self.addEventListener('activate', (event) => {
  event.waitUntil(
    caches.keys()
      .then((keys) => Promise.all(keys.filter((k) => !k.startsWith(VERSION)).map((k) => caches.delete(k))))
      .then(() => self.clients.claim())
  );
});

function staleWhileRevalidate(request) {
  return caches.open(STATIC_CACHE).then((cache) =>
    cache.match(request).then((cached) => {
      const network = fetch(request).then((response) => {
        if (response && (response.ok || response.type === 'opaque')) cache.put(request, response.clone());
        return response;
      }).catch(() => cached);
      return cached || network;
    })
  );
}

self.addEventListener('fetch', (event) => {
  const request = event.request;
  if (request.method !== 'GET') return;
  const url = new URL(request.url);

  // Page loads: always try the network (fresh, permission-checked) and show the offline page if it fails.
  if (request.mode === 'navigate') {
    event.respondWith(fetch(request).catch(() => caches.match(OFFLINE_URL)));
    return;
  }
  // Public static files and the CDN libraries: fast from cache, refreshed in the background.
  if ((url.origin === self.location.origin && url.pathname.startsWith('/static/')) || CDN_HOSTS.includes(url.hostname)) {
    event.respondWith(staleWhileRevalidate(request));
  }
  // Everything else (API, media, messages) goes straight to the network.
});
