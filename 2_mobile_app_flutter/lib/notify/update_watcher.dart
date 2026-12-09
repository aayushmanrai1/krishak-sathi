import 'dart:async';

import 'package:flutter/material.dart';
import 'package:provider/provider.dart';
import 'package:shared_preferences/shared_preferences.dart';

import '../features/home/home_screen.dart';
import '../features/home/update_targets.dart';
import '../state/app_state.dart';
import 'phone_notifications.dart';

/// Checks for new updates while the app runs and shows each one as a phone notification (Proposed, 4 Dec 2026, the
/// student's request; needs supervisor approval). What works on which phone: see phone_notifications.dart.
///
/// How it works, step by step:
/// 1. The person turns it on from the Updates page (the phone or browser asks them first). Saved on this device.
/// 2. Every minute, and whenever the app comes back to the screen, it reads /api/notifications (the same list as the
///    bell), for farmers and buyers only.
/// 3. Anything newer than the last update it saw becomes a notification (up to 3; more become one "N new updates").
///    The first check on a phone only remembers where the list is, so old updates are not shown again.
/// 4. Tapping a notification opens the update's page (update_targets.dart).
/// Status: Implemented. Tested with screen tests (pretend notifications) and in a desktop browser; not yet on a real
/// Android phone or iPhone.
class UpdateWatcher extends ChangeNotifier with WidgetsBindingObserver {
  UpdateWatcher(this.state, this.notifications, {required this.open, this.every = const Duration(minutes: 1)});

  final AppState state;
  final PhoneNotifications notifications;

  /// Opens a page address (the router's `go`).
  final void Function(String route) open;
  final Duration every;

  static const _kOn = 'phone_notifs_on';
  static const _maxSeparate = 3;

  SharedPreferences? _prefs;
  Timer? _timer;
  bool _checking = false;
  bool _disposed = false;

  /// null while it is still being read.
  PhonePermission? permission;

  bool get forThisRole => state.loggedIn && (state.role == 'farmer' || state.role == 'buyer');
  bool get turnedOn => _prefs?.getBool(_kOn) ?? false;
  bool get running => forThisRole && turnedOn && permission == PhonePermission.granted;
  String get _uptoKey => 'phone_notifs_upto_${state.user?.id}';

  Future<void> start() async {
    notifications.onTap = open;
    if (!forThisRole) return;
    _prefs = await SharedPreferences.getInstance();
    final launched = await notifications.takeLaunchRoute(); // the app was started by tapping a notification
    if (_disposed) return;
    if (launched != null) open(launched);
    permission = await notifications.permission();
    if (_disposed) return;
    WidgetsBinding.instance.addObserver(this);
    _schedule();
    notifyListeners();
  }

  void _schedule() {
    _timer?.cancel();
    _timer = null;
    if (!running) return;
    unawaited(check());
    _timer = Timer.periodic(every, (_) => check());
  }

  @override
  void didChangeAppLifecycleState(AppLifecycleState state) {
    if (state == AppLifecycleState.resumed) {
      // Back on the screen: the person may have allowed notifications in Settings meanwhile.
      notifications.permission().then((p) {
        if (_disposed) return;
        final changed = p != permission;
        permission = p;
        if (changed) {
          _schedule();
          notifyListeners();
        } else if (running) {
          unawaited(check());
        }
      });
    }
  }

  /// "Turn on" on the Updates page. Asks the person first.
  Future<PhonePermission> turnOn() async {
    _prefs ??= await SharedPreferences.getInstance();
    final answer = await notifications.ask();
    permission = answer;
    if (answer == PhonePermission.granted) {
      await _prefs!.setBool(_kOn, true);
      await _prefs!.remove(_uptoKey); // start from now: do not repeat what is already in the list
      _schedule();
    }
    if (!_disposed) notifyListeners();
    return answer;
  }

  Future<void> turnOff() async {
    _prefs ??= await SharedPreferences.getInstance();
    await _prefs!.setBool(_kOn, false);
    _schedule();
    if (!_disposed) notifyListeners();
  }

  /// One look at the list. Errors (no internet, server down) are ignored; the next minute tries again.
  Future<void> check() async {
    if (!running || _checking) return;
    _checking = true;
    try {
      final data = await state.api.getMap('/api/notifications');
      if (_disposed || !running) return;
      final items = (data['items'] as List).cast<Map<String, dynamic>>();
      DateTime? at(Map<String, dynamic> item) => DateTime.tryParse('${item['at']}');
      final upto = DateTime.tryParse(_prefs!.getString(_uptoKey) ?? '');
      DateTime? newest;
      for (final item in items) {
        final t = at(item);
        if (t != null && (newest == null || t.isAfter(newest))) newest = t;
      }
      if (newest != null) await _prefs!.setString(_uptoKey, newest.toUtc().toIso8601String());
      if (upto == null) return; // first look on this phone: only remember where the list is
      final fresh = [
        for (final item in items.reversed) // oldest first, so the newest ends up on top
          if (at(item)?.isAfter(upto) ?? false) item,
      ];
      if (fresh.isEmpty) return;
      final title = state.t('pn_title');
      final channel = state.t('pn_channel');
      final about = state.t('pn_channel_about');
      if (fresh.length > _maxSeparate) {
        await notifications.show(
          id: 1,
          title: title,
          body: state.t('pn_many', {'n': fresh.length}),
          route: '/home/updates',
          channel: channel,
          channelAbout: about,
        );
        return;
      }
      for (final item in fresh) {
        await notifications.show(
          // the same update always gets the same number, so it is never shown twice side by side
          id: '${item['kind']}|${item['order_id']}|${item['at']}'.hashCode & 0x7fffffff,
          title: title,
          body: updateText(state, item, UpdatesScreen.kinds),
          route: updateRoute(item, state.role) ?? '/home/updates', // no page of its own: the Updates list
          channel: channel,
          channelAbout: about,
        );
      }
    } catch (_) {
      // try again at the next check
    } finally {
      _checking = false;
    }
  }

  @override
  void dispose() {
    _disposed = true;
    _timer?.cancel();
    WidgetsBinding.instance.removeObserver(this);
    if (notifications.onTap == open) notifications.onTap = null;
    super.dispose();
  }
}

/// Puts one [UpdateWatcher] around the logged-in app (main.dart), so the Updates page can turn it on or off.
/// A new one is made after every login or logout, because main.dart rebuilds the app for each stage.
class UpdateWatcherLayer extends StatefulWidget {
  const UpdateWatcherLayer({super.key, required this.open, required this.child});

  final void Function(String route) open;
  final Widget child;

  @override
  State<UpdateWatcherLayer> createState() => _UpdateWatcherLayerState();
}

class _UpdateWatcherLayerState extends State<UpdateWatcherLayer> {
  late final UpdateWatcher _watcher = UpdateWatcher(context.read<AppState>(), phoneNotifications, open: widget.open);

  @override
  void initState() {
    super.initState();
    unawaited(_watcher.start());
  }

  @override
  void dispose() {
    _watcher.dispose();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) => ChangeNotifierProvider.value(value: _watcher, child: widget.child);
}
