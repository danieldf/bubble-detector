// Standalone W3C Cache API Service Worker for WebAssembly Market Bubble Detector
// Two-Tier Cache Architecture:
// - CACHE_NAME: app shell & stamped financial JSON datasets (purged on build/data updates)
// - CDN_CACHE_NAME: immutable Pyodide WASM, wheels, and pinned CDN scripts (preserved across minor HTML/data updates)
const CACHE_NAME = 'bubble-detector-wasm-v3.9.3';
const CDN_CACHE_NAME = 'bubble-detector-cdn-v3.9.3-pyodide-0.29.3';

// Core static assets for initial pre-cache (data query stamps aligned at build time into dist/sw.js)
const PRECACHE_ASSETS = [
  './',
  'index.html',
  'market_data_50yr.json',
  'market_data_modern.json',
  'market_data_20yr.json'
];

self.addEventListener('install', (event) => {
  self.skipWaiting();
  event.waitUntil(
    caches.open(CACHE_NAME).then((cache) => {
      return cache.addAll(PRECACHE_ASSETS).catch((err) => {
        console.warn('Pre-caching warning:', err);
      });
    })
  );
});

self.addEventListener('activate', (event) => {
  event.waitUntil(
    caches.keys().then((cacheNames) => {
      return Promise.all(
        cacheNames
          .filter((name) => name !== CACHE_NAME && name !== CDN_CACHE_NAME)
          .map((name) => caches.delete(name))
      );
    }).then(() => self.clients.claim())
  );
});

self.addEventListener('fetch', (event) => {
  const request = event.request;
  if (request.method !== 'GET') {
    return;
  }

  const url = new URL(request.url);

  // 1. Immutable CDN wheels, same-origin ./wheels/*.whl, Pyodide WASM, and CDN scripts: Cache-First
  const isCdnAsset =
    url.hostname.includes('cdn.jsdelivr.net') ||
    url.hostname.includes('cdn.holoviz.org') ||
    url.hostname.includes('cdn.bokeh.org') ||
    url.hostname.includes('cdn.plot.ly') ||
    url.hostname.includes('files.pythonhosted.org') ||
    url.pathname.includes('/wheels/') ||
    url.pathname.endsWith('.whl') ||
    url.pathname.endsWith('.wasm') ||
    url.pathname.endsWith('.data');

  if (isCdnAsset) {
    event.respondWith(
      caches.open(CDN_CACHE_NAME).then((cache) => {
        return cache.match(request).then((cachedResponse) => {
          if (cachedResponse) {
            return cachedResponse;
          }
          return fetch(request).then((networkResponse) => {
            if (networkResponse && networkResponse.ok) {
              cache.put(request, networkResponse.clone());
            }
            return networkResponse;
          });
        });
      })
    );
    return;
  }

  // 2. Financial datasets (.json): Stale-While-Revalidate
  if (url.pathname.endsWith('.json')) {
    event.respondWith(
      caches.open(CACHE_NAME).then((cache) => {
        return cache.match(request).then((cachedResponse) => {
          const fetchPromise = fetch(request).then((networkResponse) => {
            if (networkResponse && networkResponse.ok) {
              cache.put(request, networkResponse.clone());
            }
            return networkResponse;
          }).catch(() => cachedResponse);

          return cachedResponse || fetchPromise;
        });
      })
    );
    return;
  }

  // 3. HTML Document & App Shell: Network-First with Offline Cache Fallback
  if (request.mode === 'navigate' || request.destination === 'document' || url.pathname.endsWith('.html') || url.pathname.endsWith('/')) {
    event.respondWith(
      fetch(request)
        .then((networkResponse) => {
          if (networkResponse && networkResponse.ok) {
            const clone = networkResponse.clone();
            caches.open(CACHE_NAME).then((cache) => cache.put(request, clone));
          }
          return networkResponse;
        })
        .catch(() => {
          return caches.match(request).then((cached) => {
            if (cached) return cached;
            return caches.match('index.html').then((indexCached) => {
              if (indexCached) return indexCached;
              return caches.match('./');
            });
          });
        })
    );
    return;
  }

  // Default: Stale-While-Revalidate
  event.respondWith(
    caches.open(CACHE_NAME).then((cache) => {
      return cache.match(request).then((cachedResponse) => {
        const fetchPromise = fetch(request).then((networkResponse) => {
          if (networkResponse && networkResponse.ok) {
            cache.put(request, networkResponse.clone());
          }
          return networkResponse;
        }).catch(() => cachedResponse);

        return cachedResponse || fetchPromise;
      });
    })
  );
});
