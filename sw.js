const V = 'jarvis-v38';
const SHELL = ['./', './index.html', './manifest.webmanifest', './icon-192.png', './icon-512.png', './logo.png'];
self.addEventListener('install', (e) => {
  e.waitUntil(caches.open(V).then((c) => c.addAll(SHELL)).then(() => self.skipWaiting()));
});
self.addEventListener('activate', (e) => {
  e.waitUntil(caches.keys().then((k) => Promise.all(k.filter((x) => x !== V).map((x) => caches.delete(x)))).then(() => self.clients.claim()));
});
// Sirf same-origin GET. Page: pehle network (taaki update turant dikhe), offline ho to cache.
// Baaki files: cache se turant, peeche se update. API calls ko haath nahi lagate.
self.addEventListener('fetch', (e) => {
  const r = e.request;
  if (r.method !== 'GET' || new URL(r.url).origin !== location.origin) return;
  const keep = (res) => { if (res.ok) { const cp = res.clone(); caches.open(V).then((c) => c.put(r, cp)); } return res; };
  if (r.mode === 'navigate') {
    e.respondWith(fetch(r).then(keep).catch(() => caches.match(r).then((h) => h || caches.match('./index.html'))));
    return;
  }
  e.respondWith(caches.match(r).then((hit) => {
    const net = fetch(r).then(keep).catch(() => hit);
    return hit || net;
  }));
});
// Reminder notification ke buttons: Snooze / Done / open
self.addEventListener('notificationclick', (e) => {
  const n = e.notification, d = n.data || {}, act = e.action || 'open';
  n.close();
  e.waitUntil((async () => {
    const list = await self.clients.matchAll({ type: 'window', includeUncontrolled: true });
    list.forEach((c) => { try { c.postMessage({ type: 'rm-action', id: d.id, action: act }); } catch (_) {} });
    if (act === 'done') return;
    if (act === 'snooze') {
      if (!list.length && self.clients.openWindow) await self.clients.openWindow('./index.html?rm=snooze&id=' + encodeURIComponent(d.id || ''));
      return;
    }
    const w = list.find((c) => 'focus' in c);
    if (w) { try { await w.focus(); } catch (_) {} return; }
    if (self.clients.openWindow) await self.clients.openWindow('./index.html');
  })());
});
