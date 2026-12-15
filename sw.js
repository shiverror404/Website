const V = 'jarvis-v68';
const SHELL = ['./', './index.html', './manifest.webmanifest', './badge-96.png?v=3', './icon-192.png?v=3', './icon-512.png?v=3', './logo.png?v=3'];
self.addEventListener('install', (e) => {
  // ek file (jaise logo.png) na mile to bhi install fail na ho
  e.waitUntil(caches.open(V).then((c) => Promise.all(SHELL.map((u) => c.add(u).catch(() => {})))).then(() => self.skipWaiting()));
});
self.addEventListener('activate', (e) => {
  e.waitUntil(caches.keys().then((k) => Promise.all(k.filter((x) => x !== V).map((x) => caches.delete(x)))).then(() => self.clients.claim()));
});
// Sirf same-origin GET. Page: pehle network (taaki update turant dikhe), offline ho to cache.
// Baaki files: cache se turant, peeche se update. API calls ko haath nahi lagate.
self.addEventListener('fetch', (e) => {
  const r = e.request;
  if (r.method !== 'GET' || new URL(r.url).origin !== location.origin) return;
  const keep = (res) => { if (res.ok && res.status === 200) { const cp = res.clone(); caches.open(V).then((c) => c.put(r, cp)); } return res; };
  if (r.mode === 'navigate') {
    e.respondWith(fetch(r).then(keep).catch(() => caches.match(r).then((h) => h || caches.match('./index.html'))));
    return;
  }
  e.respondWith(caches.match(r).then((hit) => {
    const net = fetch(r).then(keep).catch(() => hit);
    return hit || net;
  }));
});
// Admin panel se aayi push notification (app band ho tab bhi chalta hai)
self.addEventListener('push', (e) => {
  let d = {};
  try { d = e.data ? e.data.json() : {}; } catch (_) { try { d = { b: e.data.text() }; } catch (__) {} }
  const title = String(d.t || 'JARVIS').slice(0, 80);
  const opts = {
    body: String(d.b || '').slice(0, 240),
    icon: new URL('icon-192.png?v=3', self.registration.scope).href, badge: new URL('badge-96.png?v=3', self.registration.scope).href,
    image: new URL('notif-banner.png?v=3', self.registration.scope).href,
    tag: d.i ? 'jv-push-' + d.i : 'jv-push', renotify: true,
    vibrate: [120, 60, 120],
    data: { push: 1, id: d.i || '', url: d.u || './index.html', click: d.c || '' }
  };
  e.waitUntil(self.registration.showNotification(title, opts));
});
async function openPushTarget(d) {
  // kitne logon ne notification kholi: server ko batao (fail ho jaye to koi dikkat nahi)
  if (d.click) { try { fetch(d.click, { method: 'POST', mode: 'no-cors', keepalive: true }); } catch (_) {} }
  let u;
  try { u = new URL(d.url || './index.html', self.registration.scope); } catch (_) { u = new URL('./index.html', self.registration.scope); }
  if (u.origin !== self.location.origin && u.protocol !== 'https:') u = new URL('./index.html', self.registration.scope);
  const list = await self.clients.matchAll({ type: 'window', includeUncontrolled: true });
  if (u.origin === self.location.origin) {
    const w = list.find((c) => 'focus' in c);
    if (w) { try { await w.focus(); } catch (_) {} return; }
  }
  if (self.clients.openWindow) await self.clients.openWindow(u.href);
}
// Notification ke buttons: Snooze / Done / open
self.addEventListener('notificationclick', (e) => {
  const n = e.notification, d = n.data || {}, act = e.action || 'open';
  n.close();
  if (d.push) { e.waitUntil(openPushTarget(d)); return; }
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
