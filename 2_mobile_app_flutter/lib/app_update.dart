import 'package:flutter/foundation.dart';
import 'package:http/http.dart' as http;
import 'package:url_launcher/url_launcher.dart';

/// Keeps the web app on phones up to date (26 Nov 2026: a phone kept running an old copy in an open tab).
///
/// phone_test.sh builds with --dart-define=KRISHAK_BUILD=(time) and writes the same number to version.txt next to
/// the app. When the app opens, and whenever the person comes back to the tab, it reads version.txt; if the number
/// is different, a newer app is on the server and the page loads again. Does nothing in the installed app or tests.
/// Status: Proposed testing aid, Implemented.
const buildId = String.fromEnvironment('KRISHAK_BUILD');

bool _reloading = false;

Future<void> reloadIfNewVersion() async {
  if (!kIsWeb || buildId.isEmpty || _reloading) return;
  try {
    final now = DateTime.now().millisecondsSinceEpoch;
    final r = await http.get(Uri.base.resolve('version.txt?t=$now')).timeout(const Duration(seconds: 8));
    final latest = r.body.trim();
    if (r.statusCode == 200 && latest.isNotEmpty && latest != buildId) {
      _reloading = true;
      // A new address (?v=...) makes the browser fetch the new app instead of its stored copy.
      final fresh = Uri.base.replace(queryParameters: {'v': latest}, fragment: Uri.base.fragment);
      await launchUrl(fresh, webOnlyWindowName: '_self');
    }
  } catch (_) {
    // offline or no version.txt: keep the app as it is
  }
}
