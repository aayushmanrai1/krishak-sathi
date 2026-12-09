import 'package:flutter_secure_storage/flutter_secure_storage.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:krishak_sathi/state/remember_store.dart';
import 'package:shared_preferences/shared_preferences.dart';

// The "keep me logged in" token moves out of plain storage into secure storage on phones (25 Nov 2026).
void main() {
  TestWidgetsFlutterBinding.ensureInitialized();

  test('a token saved by an older version is moved into secure storage once', () async {
    SharedPreferences.setMockInitialValues({'remember_token': 'old-token'});
    FlutterSecureStorage.setMockInitialValues({});
    final prefs = await SharedPreferences.getInstance();
    final store = SecureRememberStore(prefs);
    expect(await store.read(), 'old-token');
    expect(prefs.getString('remember_token'), isNull); // gone from plain storage
    expect(await store.read(), 'old-token'); // now read from secure storage
    await store.write('new-token');
    expect(await store.read(), 'new-token');
    await store.delete();
    expect(await store.read(), isNull);
  });

  test('the web keeps using the browser storage', () async {
    SharedPreferences.setMockInitialValues({});
    final prefs = await SharedPreferences.getInstance();
    final store = PrefsRememberStore(prefs);
    await store.write('t1');
    expect(prefs.getString('remember_token'), 't1');
    await store.delete();
    expect(await store.read(), isNull);
  });
}
