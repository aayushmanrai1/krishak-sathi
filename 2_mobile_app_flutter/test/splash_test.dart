import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:http/http.dart' as http;
import 'package:http/testing.dart';
import 'package:krishak_sathi/api/api_client.dart';
import 'package:krishak_sathi/state/app_state.dart';
import 'package:krishak_sathi/state/remember_store.dart';
import 'package:krishak_sathi/widgets/splash.dart';
import 'package:provider/provider.dart';
import 'package:shared_preferences/shared_preferences.dart';

/// The opening animation (lib/widgets/splash.dart): it waits for the app to be ready, then leaves.
Future<void> pumpSplash(WidgetTester tester, {required bool ready, required VoidCallback onDone}) async {
  SharedPreferences.setMockInitialValues({'language': 'en'});
  final prefs = await SharedPreferences.getInstance();
  final api = ApiClient('http://test', client: MockClient((req) async => http.Response('{}', 200)));
  await tester.pumpWidget(ChangeNotifierProvider(
    create: (_) => AppState(api, prefs, remember: PrefsRememberStore(prefs)),
    child: Directionality(
      textDirection: TextDirection.ltr,
      child: KsSplash(ready: ready, onDone: onDone),
    ),
  ));
}

void main() {
  testWidgets('shows the name and tagline, then leaves once the app is ready', (tester) async {
    var done = false;
    await pumpSplash(tester, ready: true, onDone: () => done = true);
    await tester.pump(const Duration(milliseconds: 2600));
    expect(find.text('Krishak Sathi'), findsOneWidget);
    expect(find.text('कृषक साथी'), findsOneWidget);
    expect(find.text('Fair prices and direct buyers for small farmers'), findsOneWidget);
    expect(done, isFalse);
    await tester.pumpAndSettle();
    expect(done, isTrue);
  });

  testWidgets('waits (with a spinner) while the app is not ready', (tester) async {
    var done = false;
    await pumpSplash(tester, ready: false, onDone: () => done = true);
    await tester.pump(const Duration(seconds: 5));
    expect(done, isFalse);
    expect(find.byType(CircularProgressIndicator), findsOneWidget);
  });

  testWidgets('a tap skips the animation', (tester) async {
    var done = false;
    await pumpSplash(tester, ready: true, onDone: () => done = true);
    await tester.pump(const Duration(milliseconds: 200));
    await tester.tap(find.byType(KsSplash));
    await tester.pump(); // the fade-out starts on this frame
    await tester.pump(const Duration(milliseconds: 800)); // and is finished after its 0.75 s
    expect(done, isTrue);
  });
}
