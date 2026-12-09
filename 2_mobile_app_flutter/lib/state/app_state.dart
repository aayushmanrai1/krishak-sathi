import 'dart:async';

import 'package:flutter/widgets.dart';
import 'package:shared_preferences/shared_preferences.dart';

import '../api/api_client.dart';
import '../api/models.dart';
import '../i18n/strings.dart';
import 'remember_store.dart';

/// What the whole app needs to know: chosen language and who is logged in.
///
/// Saved on the device: the language, and the "keep me logged in" token (only if the user ticked it).
/// The login token itself is kept in memory only. The remember token is in the phone's secure storage on
/// Android/iPhone (see remember_store.dart, 25 Nov 2026).
class AppState extends ChangeNotifier {
  AppState(this.api, this._prefs, {RememberStore? remember})
    : language = _prefs.getString(_kLanguage),
      _remember = remember ?? RememberStore.forPlatform(_prefs) {
    api.onUnauthorized = _refused;
  }

  final ApiClient api;
  final SharedPreferences _prefs;
  final RememberStore _remember;

  static const _kLanguage = 'language';
  static const _kSatellite = 'map_satellite';
  static const _kPricePicks = 'price_picks';

  /// The 5 approved crops: everyone's main crops on the price screen until they change the list.
  static const defaultPricePicks = [
    'crop:tomato',
    'crop:potato',
    'crop:cauliflower',
    'crop:cabbage',
    'crop:green_beans',
  ];

  /// The user's own main crops on the price screen (Proposed, 3 Dec 2026): `crop:tomato` or `item:<item_key>`.
  /// Only for following prices, not for selling. Logged in: kept on the account (/api/me/price-picks), so it is the
  /// same on every device. Not logged in: kept on this device.
  List<String> get pricePicks =>
      (_accountPicks ?? _prefs.getStringList(_kPricePicks) ?? defaultPricePicks).take(maxPricePicks).toList();
  List<String>? _accountPicks;

  /// At most 5 main crops (the student's decision, 3 Dec 2026; the server refuses more too). To add another, the
  /// user first removes one. A list saved before the limit shows its first 5.
  static const maxPricePicks = 5;
  bool get pricePicksFull => pricePicks.length >= maxPricePicks;

  bool isPricePick(String pick) => pricePicks.contains(pick);

  /// Saves the new list. On the account, the screen changes at once and goes back if the server refuses.
  Future<void> setPricePicks(List<String> next) async {
    if (!loggedIn) {
      await _prefs.setStringList(_kPricePicks, next);
      notifyListeners();
      return;
    }
    final before = _accountPicks;
    _accountPicks = next;
    notifyListeners();
    try {
      final saved = await api.put('/api/me/price-picks', {'picks': next}) as Map<String, dynamic>;
      _accountPicks = (saved['picks'] as List).cast<String>();
    } on ApiException {
      _accountPicks = before;
      rethrow;
    } finally {
      notifyListeners();
    }
  }

  /// Adds [pick] at the end, or takes it out. Returns false (and changes nothing) when adding to a full list.
  Future<bool> togglePricePick(String pick) async {
    if (isPricePick(pick)) {
      await setPricePicks([...pricePicks]..remove(pick));
      return true;
    }
    if (pricePicksFull) return false;
    await setPricePicks([...pricePicks, pick]);
    return true;
  }

  /// After login: the account's list. A list made on this device before logging in is MOVED to an account that
  /// never had one of its own, then taken off the device, so the next person who logs in on the same phone does not
  /// get it too (found 4 Dec 2026: a shop owner's account got the list a farmer had made on the same browser).
  Future<void> _loadAccountPicks() async {
    try {
      final got = await api.getMap('/api/me/price-picks');
      final picks = got['picks'];
      if (picks is! List) return; // an unexpected answer: keep the device's list
      final device = _prefs.getStringList(_kPricePicks)?.take(maxPricePicks).toList();
      if (got['is_default'] == true && device != null) {
        await setPricePicks(device); // throws if the server refuses: then the device keeps its list
        await _prefs.remove(_kPricePicks);
      } else {
        _accountPicks = picks.cast<String>();
        notifyListeners();
      }
    } catch (_) {
      // server unreachable or refused: keep showing the device's list; the next login tries again
    }
  }

  /// Maps show satellite photos (true, the default since 25 Nov 2026: farmers find their field more easily) or the
  /// street map. Remembered on this device.
  bool get mapSatellite => _prefs.getBool(_kSatellite) ?? true;

  Future<void> setMapSatellite(bool on) async {
    await _prefs.setBool(_kSatellite, on);
    notifyListeners();
  }

  /// null until the user picks a language on the first screen.
  String? language;
  User? user;

  /// Shown once on the login screen: why the person was logged out (suspended, or the login ended).
  String? loginNotice;

  /// Orders the farmer rated in this session, so "Rate this buyer" is not offered again.
  final Set<String> ratedOrders = {};

  /// Items worked out by the input calculator, waiting to be sent to a shop as an input request (25 Nov 2026).
  List<Map<String, Object>>? inputDraft;

  void setInputDraft(List<Map<String, Object>>? items) {
    inputDraft = items;
    notifyListeners();
  }

  /// Goes up by one when something outside the Orders page makes a new order (an agreed price offer), so the
  /// Orders page reloads even when it was opened before, from another tab (found in the browser, 3 Dec 2026).
  int ordersRound = 0;

  void ordersChanged() {
    ordersRound++;
    notifyListeners();
  }

  bool get loggedIn => user != null;
  String get role => user?.role ?? 'farmer';

  String t(String key, [Map<String, Object?> params = const {}]) => tr(language ?? 'ne', key, params);

  /// 'kg' → "kg" / "केजी" (keys unit_kg, unit_dozen, ... in tool/texts/i18n*.py).
  /// A unit with no text of its own is shown as the backend sent it.
  String unitLabel(String unit) {
    final key = 'unit_$unit';
    final label = t(key);
    return label == key ? unit : label;
  }

  /// Text for [key] if it exists, otherwise [fallback] (for codes coming from the backend).
  String tOr(String key, String fallback) {
    final text = t(key);
    return text == key ? fallback : text;
  }

  Future<void> setLanguage(String lang) async {
    language = lang;
    await _prefs.setString(_kLanguage, lang);
    notifyListeners();
  }

  /// At app start: log in again with the saved remember token, if there is one.
  Future<void> restoreLogin() async {
    final saved = await _remember.read();
    if (saved == null) return;
    try {
      await _finishLogin(await api.useRememberToken(saved), remember: true);
    } on ApiException catch (e) {
      // Only forget the token when the server refused it, not when the server was unreachable.
      if (!e.isNetwork) await _remember.delete();
      if (e.isSuspended) loginNotice = t('acct_suspended');
    }
  }

  /// Step 1: phone/email + password. Returns the result so the screen can ask for the emailed code.
  Future<LoginResult> login(String identifier, String password, {required bool remember}) async {
    final result = await api.login(identifier, password, remember: remember);
    if (!result.twoStepRequired) await _finishLogin(result, remember: remember);
    return result;
  }

  /// Step 2: the 6-digit code from the email.
  Future<void> verifyCode(String challengeToken, String code, {required bool remember}) async {
    await _finishLogin(await api.verifyLoginCode(challengeToken, code, remember: remember), remember: remember);
  }

  /// After sign-up the backend answers with a finished login.
  Future<void> signIn(LoginResult result) => _finishLogin(result, remember: false);

  Future<void> _finishLogin(LoginResult result, {required bool remember}) async {
    if (result.accessToken == null || result.user == null) {
      throw const ApiException(null, statusCode: 500);
    }
    api.accessToken = result.accessToken;
    user = result.user;
    loginNotice = null;
    if (remember && result.rememberToken != null) {
      await _remember.write(result.rememberToken!);
    }
    _leaveTextBoxes();
    notifyListeners();
    unawaited(_loadAccountPicks());
  }

  /// After the phone number or email was changed on Profile.
  void updateUser(User next) {
    user = next;
    notifyListeners();
  }

  void _refused(ApiException error) {
    if (user == null) return;
    _clearLogin();
    loginNotice = error.isSuspended ? t('acct_suspended') : t('session_ended');
    _leaveTextBoxes();
    notifyListeners();
  }

  /// Takes the cursor out of any text box before logging in or out. Logging in or out replaces every screen
  /// (main.dart); a box that still had the cursor could fire its cursor-blink timer once more after it was gone,
  /// which showed as "Cannot read properties of null (reading 'toString')" in the browser console (seen
  /// 3 Dec 2026 right after login). Unfocusing first lets the box stop blinking while it is still on screen.
  void _leaveTextBoxes() => FocusManager.instance.primaryFocus?.unfocus();

  void _clearLogin() {
    api.accessToken = null;
    user = null;
    _accountPicks = null;
    ratedOrders.clear();
  }

  Future<void> logout() async {
    final saved = await _remember.read();
    if (saved != null) {
      try {
        await api.logout(saved); // cancels the token on the server too
      } on ApiException {
        // still log out on this device
      }
      await _remember.delete();
    }
    _clearLogin();
    _leaveTextBoxes();
    notifyListeners();
  }
}
