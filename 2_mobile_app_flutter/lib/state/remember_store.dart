import 'package:flutter/foundation.dart';
import 'package:flutter_secure_storage/flutter_secure_storage.dart';
import 'package:shared_preferences/shared_preferences.dart';

/// Where the "keep me logged in" token is kept on this device.
///
/// Android and iPhone: the phone's secure storage (Android Keystore / iOS Keychain), added 25 Nov 2026 as the
/// README asked before a release. A token saved by an older version in shared_preferences is moved once.
/// Web: shared_preferences (the browser's storage); secure storage on the web is not really more secure.
abstract class RememberStore {
  Future<String?> read();
  Future<void> write(String token);
  Future<void> delete();

  /// The right store for this platform.
  static RememberStore forPlatform(SharedPreferences prefs) =>
      kIsWeb ? PrefsRememberStore(prefs) : SecureRememberStore(prefs);
}

const _key = 'remember_token';

class PrefsRememberStore implements RememberStore {
  PrefsRememberStore(this._prefs);

  final SharedPreferences _prefs;

  @override
  Future<String?> read() async => _prefs.getString(_key);

  @override
  Future<void> write(String token) => _prefs.setString(_key, token);

  @override
  Future<void> delete() => _prefs.remove(_key);
}

class SecureRememberStore implements RememberStore {
  SecureRememberStore(this._prefs, {FlutterSecureStorage? storage}) : _secure = storage ?? const FlutterSecureStorage();

  final SharedPreferences _prefs;
  final FlutterSecureStorage _secure;

  @override
  Future<String?> read() async {
    final old = _prefs.getString(_key);
    if (old != null) {
      // Saved by an older version of the app: move it into secure storage.
      await _secure.write(key: _key, value: old);
      await _prefs.remove(_key);
      return old;
    }
    return _secure.read(key: _key);
  }

  @override
  Future<void> write(String token) => _secure.write(key: _key, value: token);

  @override
  Future<void> delete() async {
    await _secure.delete(key: _key);
    await _prefs.remove(_key);
  }
}
