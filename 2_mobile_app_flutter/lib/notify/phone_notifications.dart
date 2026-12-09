import 'phone_notifications_native.dart' if (dart.library.js_interop) 'phone_notifications_web.dart' as impl;

/// Notifications in the phone's own notification area (Proposed, 4 Dec 2026, the student's request; needs
/// supervisor approval).
///
/// What this is: the app itself shows a notification when it finds a new update (lib/notify/update_watcher.dart asks
/// the server every minute). It is NOT push: nothing arrives while the app is closed.
/// * Android app: flutter_local_notifications. Works while the app is open, and for a while after the person
///   switches to another app, until Android stops the app.
/// * iPhone app: flutter_local_notifications. iOS pauses an app seconds after it leaves the screen, so in practice
///   only while the app is open.
/// * Web app: the browser's notifications (phone_notifications_web.dart). Needs the person's permission and an https
///   address (phone_test.sh prints one); the plain http link cannot show them. On an iPhone, Safari only allows
///   them for a site added to the Home Screen.
/// Real push while the app is closed (Firebase Cloud Messaging) is not built: it needs a Firebase project, server
/// keys and backend changes, and is a separate decision.
///
/// Tapping a notification opens the page of that update (the route from lib/features/home/update_targets.dart).

enum PhonePermission {
  /// Allowed: notifications will show.
  granted,

  /// Not asked yet (or Android has them off and may still ask).
  notAsked,

  /// The person blocked them; only the phone or browser settings can change that.
  denied,

  /// This device or browser cannot show them from the app.
  unsupported,

  /// A browser on a plain http address: browsers only allow notifications on https.
  needsHttps,
}

abstract class PhoneNotifications {
  /// Called with the page address when the person taps one of our notifications while the app is running.
  void Function(String route)? onTap;

  Future<PhonePermission> permission();

  /// Asks the person. Call only after they pressed a button (browsers refuse otherwise).
  Future<PhonePermission> ask();

  /// [channel] and [channelAbout] name the group of notifications in Android's settings.
  Future<void> show({
    required int id,
    required String title,
    required String body,
    required String route,
    required String channel,
    required String channelAbout,
  });

  /// The page address of the notification that started the app, if one did (only once).
  Future<String?> takeLaunchRoute();
}

/// The one used by the app. Screen tests put a pretend one here.
PhoneNotifications phoneNotifications = impl.createPhoneNotifications();
