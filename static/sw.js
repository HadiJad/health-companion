/* =====================================================================
   Health Companion — Service Worker (PWA)
   قابلیت اصلی: با قطع کامل اینترنت هم اپلیکیشن (ورود و داشبورد) باز می‌شود.
   استراتژی‌ها:
   - فایل‌های استاتیک: cache-first (stale-while-revalidate)
   - صفحات HTML: network-first با fallback به آخرین نسخه کش‌شده
   - داده‌ی چارت (/data.json): network-first با fallback به آخرین داده
   ===================================================================== */

const CACHE_VERSION = 'health-companion-v5';

const PRECACHE_URLS = [
  '/',
  '/accounts/login/',
  '/offline/',
  '/static/css/app.css',
  '/static/css/datetime-picker.css',
  '/static/js/app.js',
  '/static/js/biorhythm.js',
  '/static/js/clock.js',
  '/static/js/theme.js',
  '/static/js/jalali_picker.js',
  '/static/css/theme.css',
  '/static/vendor/css/bootstrap.rtl.min.css',
  '/static/vendor/css/bootstrap.min.css',
  '/static/vendor/js/bootstrap.bundle.min.js',
  '/static/vendor/js/chart.umd.min.js',
  '/static/vendor/js/htmx.min.js',
  '/static/vendor/fonts/Vazirmatn-Regular.woff2',
  '/static/vendor/fonts/Vazirmatn-Bold.woff2',
  '/static/images/icons/icon-192.png',
  '/static/images/icons/icon-512.png',
  '/static/images/icons/icon-maskable-512.png',
];

/** نصب: پیش‌کشی پوسته اپلیکیشن (app shell) */
self.addEventListener('install', (event) => {
  event.waitUntil((async () => {
    const cache = await caches.open(CACHE_VERSION);
    await Promise.all(PRECACHE_URLS.map(async (url) => {
      try {
        const response = await fetch(url, {credentials: 'same-origin', redirect: 'follow'});
        if (response && response.ok) await cache.put(url, response);
      } catch (err) { /* اگر یکی از فایل‌ها موقتاً در دسترس نبود، ادامه نصب */ }
    }));
  })());
});

/** فعال‌سازی: پاک‌سازی کش‌های قدیمی */
self.addEventListener('activate', (event) => {
  event.waitUntil((async () => {
    const keys = await caches.keys();
    await Promise.all(keys.filter((key) => key !== CACHE_VERSION).map((key) => caches.delete(key)));
    await self.clients.claim();
  })());
});

async function cacheFirst(request) {
  const cache = await caches.open(CACHE_VERSION);
  const cached = await cache.match(request, {ignoreVary: true});
  if (cached) {
    // به‌روزرسانی پس‌زمینه‌ای (stale-while-revalidate)
    fetch(request).then((fresh) => {
      if (fresh && fresh.ok) cache.put(request, fresh.clone());
    }).catch(() => {});
    return cached;
  }
  try {
    const fresh = await fetch(request);
    if (fresh && (fresh.ok || fresh.type === 'opaque')) cache.put(request, fresh.clone());
    return fresh;
  } catch (err) {
    const offline = await cache.match('/offline/', {ignoreVary: true});
    return offline || Response.error();
  }
}

async function networkFirst(htmlResp) {
  const cache = await caches.open(CACHE_VERSION);
  try {
    const fresh = await fetch(htmlResp);
    if (fresh && fresh.ok) cache.put(htmlResp, fresh.clone());
    return fresh;
  } catch (err) {
    const cached = await cache.match(htmlResp, {ignoreVary: true});
    if (cached) return cached;
    const offline = await cache.match('/offline/', {ignoreVary: true});
    return offline || new Response(
        '<!doctype html><html lang="fa" dir="rtl"><head><meta charset="utf-8">' +
        '<meta name="viewport" content="width=device-width, initial-scale=1"><title>آفلاین</title></head>' +
        '<body style="font-family:sans-serif;text-align:center;padding:3rem;">' +
        '<h1>🔌 آفلاین هستید</h1><p>این صفحه به‌صورت کش ذخیره نشده است. دوباره تلاش کنید.</p>' +
        '</body></html>',
        {status: 503, headers: {'Content-Type': 'text/html; charset=utf-8'}});
  }
}

self.addEventListener('fetch', (event) => {
  const {request} = event;
  if (request.method !== 'GET') return;

  const url = new URL(request.url);
  if (url.origin !== location.origin) return; // هرگز منابع خارجی را دست نمی‌زنیم (چون وجود ندارند)

  // ۱) فایل‌های استاتیک و منیفست
  if (url.pathname.startsWith('/static/') || url.pathname === '/sw.js') {
    event.respondWith(cacheFirst(request));
    return;
  }

  // ۲) داده JSON نمودارها: شبکه اول، در نبود شبکه آخرین داده کش‌شده
  if (url.pathname.endsWith('/data.json')) {
    event.respondWith(networkFirst(request));
    return;
  }

  // ۳) صفحات HTML: شبکه اول با fallback به کش — در قطع کامل اینترنت،
  //    صفحه ورود و آخرین نسخه داشبورد از کش باز می‌شود
  const accept = (request.headers && request.headers.get('accept')) || '';
  if (request.destination === 'document' || accept.includes('text/html')) {
    event.respondWith(networkFirst(request));
  }
});
