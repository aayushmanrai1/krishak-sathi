import 'dart:js_interop';
import 'dart:js_interop_unsafe';

import 'package:web/web.dart' as web;

import 'phone_notifications.dart';

/// Web app: the browser's own notifications (see phone_notifications.dart for what works where).
///
/// Chrome on Android only shows notifications through a service worker, so this registers a tiny one,
/// web/notify/sw.js. It sits in its own folder (scope notify/) so it does not replace Flutter's service worker.
/// When a notification is tapped, sw.js brings the app's tab to the front and tells it which page to open; if the
/// app's tab was closed, it opens the app with `?ks_open=` and the page.
/// The flutter_local_notifications web part is not used: it replaces Flutter's service worker (which makes the
/// page load twice) and does not bring the tab to the front.
PhoneNotifications createPhoneNotifications() => _WebPhoneNotifications();

class _WebPhoneNotifications extends PhoneNotifications {
  web.ServiceWorkerRegistration? _registration;
  bool _setUpDone = false;

  bool get _hasApi => globalContext.has('Notification');
  bool get _hasWorkers => web.window.navigator.has('serviceWorker');

  Future<void> _setUp() async {
    if (_setUpDone) return;
    _setUpDone = true;
    if (!_hasWorkers) return;
    try {
      final workers = web.window.navigator.serviceWorker;
      workers.addEventListener(
        'message',
        ((web.MessageEvent event) {
          final data = event.data.dartify();
          if (data is Map && data['krishakRoute'] is String) onTap?.call(data['krishakRoute'] as String);
        }).toJS,
      );
      workers.startMessages();
      await workers.register('notify/sw.js'.toJS, web.RegistrationOptions(scope: 'notify/')).toDart;
      // Wait until it is running, so showNotification works the first time.
      _registration = await workers.getRegistration('notify/').toDart;
      for (var i = 0; i < 20 && _registration?.active == null; i++) {
        await Future<void>.delayed(const Duration(milliseconds: 100));
      }
    } catch (_) {
      _registration = null; // fall back to a plain Notification below (works on computers)
    }
  }

  PhonePermission _fromBrowser() {
    if (!_hasApi) return PhonePermission.unsupported;
    if (!web.window.isSecureContext) return PhonePermission.needsHttps;
    return switch (web.Notification.permission) {
      'granted' => PhonePermission.granted,
      'denied' => PhonePermission.denied,
      _ => PhonePermission.notAsked,
    };
  }

  @override
  Future<PhonePermission> permission() async {
    final now = _fromBrowser();
    if (now == PhonePermission.granted) await _setUp(); // taps on notifications from an earlier visit
    return now;
  }

  @override
  Future<PhonePermission> ask() async {
    final now = _fromBrowser();
    if (now != PhonePermission.notAsked) return now;
    try {
      await web.Notification.requestPermission().toDart;
    } catch (_) {
      // an old browser: the answer is read below
    }
    final after = _fromBrowser();
    if (after == PhonePermission.granted) await _setUp();
    return after;
  }

  @override
  Future<void> show({
    required int id,
    required String title,
    required String body,
    required String route,
    required String channel,
    required String channelAbout,
  }) async {
    if (_fromBrowser() != PhonePermission.granted) return;
    await _setUp();
    final options = web.NotificationOptions(
      body: body,
      tag: 'krishak-$id',
      icon: 'icons/Icon-192.png',
      data: {'route': route}.jsify(),
    );
    final registration = _registration;
    if (registration != null) {
      try {
        await registration.showNotification(title, options).toDart;
        return;
      } catch (_) {
        // try the plain way below
      }
    }
    try {
      final note = web.Notification(title, options);
      note.onclick = ((web.Event _) {
        web.window.focus();
        onTap?.call(route);
        note.close();
      }).toJS;
    } catch (_) {
      // Chrome on Android refuses this way; nothing more we can do without the service worker
    }
  }

  @override
  Future<String?> takeLaunchRoute() async {
    final uri = Uri.base;
    final route = uri.queryParameters['ks_open'];
    if (route == null || route.isEmpty) return null;
    // Take it out of the address, so reloading the page does not open it again.
    // (Built by hand: uri.replace(queryParameters: null) would keep the old query; found in the browser, 4 Dec 2026.)
    final rest = Map.of(uri.queryParameters)..remove('ks_open');
    final query = rest.isEmpty ? '' : '?${Uri(queryParameters: rest).query}';
    final hash = web.window.location.hash; // the page the app shows now, e.g. #/home
    // Flutter keeps its own note in the history entry (for the Back button), so keep that note.
    web.window.history.replaceState(web.window.history.state, '', '${uri.path}$query$hash');
    return route.startsWith('/') ? route : null;
  }
}
