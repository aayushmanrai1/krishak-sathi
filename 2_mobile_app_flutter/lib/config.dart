import 'package:flutter/foundation.dart';

/// Backend address chosen at build time:
///   flutter run --dart-define=KRISHAK_API=http://192.168.1.20:8000
const String _apiFromBuild = String.fromEnvironment('KRISHAK_API');

/// Where the FastAPI backend is.
///
/// Without KRISHAK_API:
/// - Android emulator: 10.0.2.2 is the emulator's name for your Mac.
/// - Web over https: the same address as the page (the backend serves both).
/// - Web over http: the same computer that served the page, port 8000. So a phone that opened
///   `http://(Mac's Wi-Fi address):5050` finds the backend at `http://(same address):8000`, even after
///   the Mac moves to another Wi-Fi network (added 24 Nov 2026).
/// - iOS simulator and desktop: 127.0.0.1 (the same computer).
/// A real phone running the installed app needs your Mac's Wi-Fi address via KRISHAK_API.
String apiBaseUrl() {
  if (_apiFromBuild.isNotEmpty) {
    return _apiFromBuild.endsWith('/') ? _apiFromBuild.substring(0, _apiFromBuild.length - 1) : _apiFromBuild;
  }
  if (kIsWeb) {
    // The https phone link (phone_test.sh, 25 Nov 2026) serves the app and the API from one address, so the phone
    // accepts the test certificate once. Phone browsers allow "My location" only on https.
    if (Uri.base.scheme == 'https') return Uri.base.origin;
    final host = Uri.base.host.isEmpty ? '127.0.0.1' : Uri.base.host;
    return 'http://$host:8000';
  }
  if (defaultTargetPlatform == TargetPlatform.android) {
    return 'http://10.0.2.2:8000';
  }
  return 'http://127.0.0.1:8000';
}
