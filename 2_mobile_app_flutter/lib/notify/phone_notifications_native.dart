import 'dart:io';

import 'package:flutter_local_notifications/flutter_local_notifications.dart';

import 'phone_notifications.dart';

/// Android and iPhone: flutter_local_notifications (see phone_notifications.dart for what works where).
/// Elsewhere (a computer running the app, screen tests) it reports "unsupported" and touches nothing.
PhoneNotifications createPhoneNotifications() => _NativePhoneNotifications();

class _NativePhoneNotifications extends PhoneNotifications {
  final _plugin = FlutterLocalNotificationsPlugin();
  bool _ready = false;

  bool get _supported => Platform.isAndroid || Platform.isIOS;

  Future<void> _setUp() async {
    if (_ready) return;
    await _plugin.initialize(
      settings: const InitializationSettings(
        android: AndroidInitializationSettings('@mipmap/ic_launcher'),
        // Ask only when the person presses "Turn on" (ask below), not when the app starts.
        iOS: DarwinInitializationSettings(
          requestAlertPermission: false,
          requestBadgePermission: false,
          requestSoundPermission: false,
        ),
      ),
      onDidReceiveNotificationResponse: (response) {
        final route = response.payload;
        if (route != null && route.isNotEmpty) onTap?.call(route);
      },
    );
    _ready = true;
  }

  @override
  Future<PhonePermission> permission() async {
    if (!_supported) return PhonePermission.unsupported;
    await _setUp();
    final bool? on;
    if (Platform.isAndroid) {
      on = await _plugin
          .resolvePlatformSpecificImplementation<AndroidFlutterLocalNotificationsPlugin>()
          ?.areNotificationsEnabled();
    } else {
      final options = await _plugin
          .resolvePlatformSpecificImplementation<IOSFlutterLocalNotificationsPlugin>()
          ?.checkPermissions();
      on = options?.isEnabled;
    }
    return on == true ? PhonePermission.granted : PhonePermission.notAsked;
  }

  @override
  Future<PhonePermission> ask() async {
    if (!_supported) return PhonePermission.unsupported;
    await _setUp();
    final bool? granted;
    if (Platform.isAndroid) {
      // Android 13 and newer show a question; older Android allows them already.
      granted = await _plugin
          .resolvePlatformSpecificImplementation<AndroidFlutterLocalNotificationsPlugin>()
          ?.requestNotificationsPermission();
    } else {
      granted = await _plugin
          .resolvePlatformSpecificImplementation<IOSFlutterLocalNotificationsPlugin>()
          ?.requestPermissions(alert: true, sound: true);
    }
    // Asked and refused: the phone will not ask again, so the person must change it in Settings.
    return granted == true ? PhonePermission.granted : PhonePermission.denied;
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
    if (!_supported) return;
    await _setUp();
    await _plugin.show(
      id: id,
      title: title,
      body: body,
      payload: route,
      notificationDetails: NotificationDetails(
        android: AndroidNotificationDetails(
          'updates',
          channel,
          channelDescription: channelAbout,
          importance: Importance.high,
          priority: Priority.high,
          styleInformation: BigTextStyleInformation(body), // long Nepali text is not cut off
        ),
        iOS: const DarwinNotificationDetails(presentAlert: true, presentBanner: true, presentList: true),
      ),
    );
  }

  bool _launchTaken = false;

  @override
  Future<String?> takeLaunchRoute() async {
    if (!_supported || _launchTaken) return null;
    _launchTaken = true;
    await _setUp();
    final details = await _plugin.getNotificationAppLaunchDetails();
    if (details?.didNotificationLaunchApp != true) return null;
    final route = details?.notificationResponse?.payload;
    return route == null || route.isEmpty ? null : route;
  }
}
