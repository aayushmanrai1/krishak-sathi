// Krishak Sathi: tiny service worker for browser notifications (Proposed, 4 Dec 2026).
//
// Registered by lib/notify/phone_notifications_web.dart with scope "notify/", so it does not replace Flutter's own
// service worker. It controls no pages and stores nothing; it only handles a tap on one of our notifications:
//   * the app is open in a tab: bring that tab to the front and tell it which page to open;
//   * no tab is open: open the app with ?ks_open=<page>.
'use strict';

self.addEventListener('install', () => self.skipWaiting());
self.addEventListener('activate', (event) => event.waitUntil(self.clients.claim()));

self.addEventListener('notificationclick', (event) => {
  event.notification.close();
  const data = event.notification.data || {};
  const route = typeof data.route === 'string' && data.route.startsWith('/') ? data.route : '/home/updates';
  const appUrl = new URL('../', self.registration.scope); // the folder the app is served from
  event.waitUntil(
    (async () => {
      const tabs = await self.clients.matchAll({ type: 'window', includeUncontrolled: true });
      const tab = tabs.find((c) => c.url.startsWith(appUrl.href));
      if (tab) {
        try {
          await tab.focus();
        } catch (e) {
          // some browsers only allow focus right after the tap; the page still gets the message
        }
        tab.postMessage({ krishakRoute: route });
        return;
      }
      const url = new URL(appUrl.href);
      url.searchParams.set('ks_open', route);
      await self.clients.openWindow(url.href);
    })()
  );
});
