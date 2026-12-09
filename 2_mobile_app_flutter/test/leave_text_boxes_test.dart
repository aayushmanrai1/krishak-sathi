// Logging in or out replaces every screen. A text box that still had the cursor could fire its cursor-blink timer
// once more after it was gone ("Cannot read properties of null (reading 'toString')" in the browser console,
// seen 3 Dec 2026). AppState now takes the cursor out of text boxes first; these tests check that it does.
import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:http/http.dart' as http;
import 'package:http/testing.dart';
import 'package:krishak_sathi/api/api_client.dart';
import 'package:krishak_sathi/api/models.dart';
import 'package:krishak_sathi/state/app_state.dart';
import 'package:krishak_sathi/state/remember_store.dart';
import 'package:shared_preferences/shared_preferences.dart';

const _user = User(id: 'u1', role: 'buyer', fullName: 'Test Shop', phone: '+9779800000000', language: 'en', status: 'active');

Future<(AppState, FocusNode)> _focusedBox(WidgetTester tester) async {
  SharedPreferences.setMockInitialValues({'language': 'en'});
  final prefs = await SharedPreferences.getInstance();
  final api = ApiClient('http://test', client: MockClient((req) async => http.Response('{}', 200)));
  final state = AppState(api, prefs, remember: PrefsRememberStore(prefs));
  final node = FocusNode();
  addTearDown(node.dispose);
  // The box stays on screen whatever AppState does, so the test sees whether the cursor left it.
  await tester.pumpWidget(MaterialApp(home: Scaffold(body: TextField(focusNode: node, autofocus: true))));
  await tester.pump();
  expect(node.hasFocus, isTrue);
  return (state, node);
}

void main() {
  testWidgets('logging in takes the cursor out of the text box first', (tester) async {
    final (state, node) = await _focusedBox(tester);
    await state.signIn(const LoginResult(accessToken: 'token', user: _user));
    await tester.pump();
    expect(state.loggedIn, isTrue);
    expect(node.hasFocus, isFalse);
  });

  testWidgets('logging out takes the cursor out of the text box first', (tester) async {
    final (state, node) = await _focusedBox(tester);
    state.user = _user;
    await state.logout();
    await tester.pump();
    expect(state.loggedIn, isFalse);
    expect(node.hasFocus, isFalse);
  });
}
