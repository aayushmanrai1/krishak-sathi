import 'dart:async';
import 'dart:convert';
import 'dart:typed_data';

import 'package:http/http.dart' as http;

import 'models.dart';

/// A failed call. [statusCode] is null when the server could not be reached at all.
class ApiException implements Exception {
  const ApiException(this.message, {this.statusCode, this.accountStatus});

  /// The backend's own message ("detail"), or null when there is none to show.
  final String? message;
  final int? statusCode;

  /// "suspended" when the backend says the account is suspended (header X-Account-Status).
  final String? accountStatus;

  bool get isNetwork => statusCode == null;
  bool get isSuspended => accountStatus == 'suspended';

  @override
  String toString() => 'ApiException($statusCode, $message)';
}

/// Talks to the FastAPI backend. One instance for the whole app.
class ApiClient {
  ApiClient(this.baseUrl, {http.Client? client}) : _http = client ?? http.Client();

  final String baseUrl;
  final http.Client _http;

  /// Login token; sent as "Authorization: Bearer ..." on every call once set.
  String? accessToken;

  /// Called when a logged-in call is refused (401): the login ended or the account was suspended.
  void Function(ApiException error)? onUnauthorized;

  static const _timeout = Duration(seconds: 20);

  /// A list value is sent as the same name repeated (?pick=a&pick=b); an empty list as ?pick= (3 Dec 2026).
  Uri _uri(String path, Map<String, Object?>? query) {
    final clean = <String, Object>{
      for (final e in (query ?? const <String, Object?>{}).entries)
        if (e.value is Iterable)
          e.key: (e.value as Iterable).isEmpty ? [''] : [for (final v in e.value as Iterable) '$v']
        else if (e.value != null && '${e.value}' != '')
          e.key: '${e.value}',
    };
    final uri = Uri.parse('$baseUrl$path');
    return clean.isEmpty ? uri : uri.replace(queryParameters: clean);
  }

  Future<http.Response> _raw(String method, String path, {Object? body, Map<String, Object?>? query}) async {
    final headers = <String, String>{
      'Accept': 'application/json',
      if (body != null) 'Content-Type': 'application/json',
      if (accessToken != null) 'Authorization': 'Bearer $accessToken',
    };
    try {
      final request = http.Request(method, _uri(path, query))..headers.addAll(headers);
      if (body != null) request.body = jsonEncode(body);
      return await http.Response.fromStream(await _http.send(request).timeout(_timeout));
    } on TimeoutException {
      throw const ApiException(null);
    } on http.ClientException {
      throw const ApiException(null);
    }
  }

  /// Any call; returns the decoded JSON (a Map, a List, or null for an empty answer).
  Future<dynamic> request(String method, String path, {Object? body, Map<String, Object?>? query}) async {
    final hadToken = accessToken != null;
    final response = await _raw(method, path, body: body, query: query);
    final text = utf8.decode(response.bodyBytes); // Nepali text must be read as UTF-8
    Object? data;
    try {
      data = text.isEmpty ? null : jsonDecode(text);
    } on FormatException {
      data = null;
    }
    if (response.statusCode >= 200 && response.statusCode < 300) return data;
    final error = ApiException(
      errorDetail(data),
      statusCode: response.statusCode,
      accountStatus: response.headers['x-account-status'],
    );
    if (response.statusCode == 401 && hadToken) onUnauthorized?.call(error);
    throw error;
  }

  Future<dynamic> get(String path, {Map<String, Object?>? query}) => request('GET', path, query: query);
  Future<dynamic> post(String path, [Object? body]) => request('POST', path, body: body ?? const {});
  Future<dynamic> put(String path, Object body) => request('PUT', path, body: body);
  Future<dynamic> patch(String path, Object body) => request('PATCH', path, body: body);
  Future<dynamic> delete(String path) => request('DELETE', path);

  /// A Map answer (most endpoints).
  Future<Map<String, dynamic>> getMap(String path, {Map<String, Object?>? query}) async =>
      _asMap(await get(path, query: query));

  /// A List answer (for example the payments of an order).
  Future<List<dynamic>> getList(String path, {Map<String, Object?>? query}) async {
    final data = await get(path, query: query);
    return data is List ? data : const [];
  }

  static Map<String, dynamic> _asMap(Object? data) => data is Map<String, dynamic> ? data : <String, dynamic>{};

  Future<Map<String, dynamic>> _send(String method, String path, {Object? body}) async =>
      _asMap(await request(method, path, body: body));

  /// A file such as a listing photo, or null when it cannot be fetched.
  Future<Uint8List?> getBytes(String path) async {
    try {
      final response = await _raw('GET', path);
      return response.statusCode == 200 ? response.bodyBytes : null;
    } on ApiException {
      return null;
    }
  }

  /// Turns FastAPI's error body into one readable line.
  /// {"detail": "text"} → text; {"detail": [{"msg": ...}, ...]} (form errors) → the messages joined.
  static String? errorDetail(Object? data) {
    if (data is! Map) return null;
    final detail = data['detail'];
    if (detail is String) return detail;
    if (detail is List) {
      final messages = [
        for (final d in detail)
          if (d is Map && d['msg'] is String) (d['msg'] as String).replaceFirst('Value error, ', ''),
      ];
      return messages.isEmpty ? null : messages.join('\n');
    }
    return null;
  }

  // ---------- login ----------
  Future<LoginResult> login(String identifier, String password, {bool remember = false}) async => LoginResult.fromJson(
    await _send(
      'POST',
      '/api/auth/login',
      body: {'identifier': identifier, 'password': password, 'remember': remember},
    ),
  );

  Future<LoginResult> verifyLoginCode(String challengeToken, String code, {bool remember = false}) async =>
      LoginResult.fromJson(
        await _send(
          'POST',
          '/api/auth/login/verify',
          body: {'challenge_token': challengeToken, 'code': code, 'remember': remember},
        ),
      );

  Future<LoginResult> useRememberToken(String rememberToken) async =>
      LoginResult.fromJson(await _send('POST', '/api/auth/remember', body: {'remember_token': rememberToken}));

  /// Sign-up and forgot password: a 6-digit code to an email (sign-up) or phone/email (reset).
  Future<Map<String, dynamic>> requestCode(String purpose, String identifier) =>
      _send('POST', '/api/auth/otp/request', body: {'purpose': purpose, 'identifier': identifier});

  /// Returns the one-time proof token.
  Future<String> verifyCode(String purpose, String identifier, String code) async =>
      (await _send(
            'POST',
            '/api/auth/otp/verify',
            body: {'purpose': purpose, 'identifier': identifier, 'code': code},
          ))['proof_token']
          as String;

  Future<LoginResult> register(Map<String, Object?> fields) async =>
      LoginResult.fromJson(await _send('POST', '/api/auth/register', body: fields));

  Future<void> resetPassword(String proofToken, String newPassword) async {
    await _send('POST', '/api/auth/password/reset', body: {'proof_token': proofToken, 'new_password': newPassword});
  }

  Future<void> logout(String rememberToken) async {
    await _send('POST', '/api/auth/logout', body: {'remember_token': rememberToken});
  }

  Future<User> me() async => User.fromJson(await _send('GET', '/api/me'));

  // ---------- prices ----------
  Future<LatestPrices> latestPrices() async => LatestPrices.fromJson(await _send('GET', '/api/prices/latest'));
}
