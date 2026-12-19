/* رواية الـ٧ فصول — service worker
   يخزّن الموقع وكل فصل يفتحه القارئ، عشان يكمّل قراءة من غير نت.
   لو غيّرت أي ملف، غيّر رقم النسخة في CACHE. */
const CACHE = 'seven-chapters-v6';
const CORE = ['./', './index.html', './genres.html', './about.html', './suggest.html',
  './stats.html', './quotes.html', './map.html', './find.html', './manifest.webmanifest',
  './assets/site.css', './assets/site.js', './assets/fonts.css',
  './assets/icon-192.png', './assets/icon-512.png', './assets/icon-maskable-512.png'];

self.addEventListener('install', function (e) {
  e.waitUntil(caches.open(CACHE).then(function (c) {
    return Promise.all(CORE.map(function (u) {
      return c.add(new Request(u, { cache: 'reload' })).catch(function () {});
    }));
  }).then(function () { return self.skipWaiting(); }));
});

self.addEventListener('activate', function (e) {
  e.waitUntil(caches.keys().then(function (ks) {
    return Promise.all(ks.filter(function (k) { return k !== CACHE; }).map(function (k) { return caches.delete(k); }));
  }).then(function () { return self.clients.claim(); }));
});

function pageKey(url) {
  var u = new URL(url);
  return new Request(u.origin + u.pathname);
}

self.addEventListener('fetch', function (e) {
  const req = e.request;
  if (req.method !== 'GET') return;
  if (new URL(req.url).origin !== self.location.origin) return;

  if (req.mode === 'navigate') {
    e.respondWith(fetch(req).then(function (r) {
      if (r && r.ok) {
        var copy = r.clone();
        caches.open(CACHE).then(function (c) { c.put(pageKey(req.url), copy); }).catch(function () {});
      }
      return r;
    }).catch(function () {
      return caches.match(pageKey(req.url), { ignoreSearch: true }).then(function (hit) {
        return hit || caches.match(req, { ignoreSearch: true });
      }).then(function (hit) {
        return hit || caches.match('./index.html');
      });
    }));
    return;
  }

  /* الملفات: بنسلّم اللي في الكاش على طول (سريع وأوفلاين)، وفي نفس الوقت
     بنجيب النسخة الجديدة من الشبكة ونحدّث الكاش — فالملف بيتحدّث مع أول زيارة
     بعد أي تعديل، من غير ما نحتاج نغيّر رقم النسخة كل مرة. */
  e.respondWith(caches.match(req).then(function (hit) {
    var net = fetch(req).then(function (r) {
      if (r && r.ok && r.type === 'basic') {
        var copy = r.clone();
        caches.open(CACHE).then(function (c) { c.put(req, copy); }).catch(function () {});
      }
      return r;
    }).catch(function () { return hit; });
    return hit || net;
  }));
});

