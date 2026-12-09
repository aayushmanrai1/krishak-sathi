import 'dart:convert';

import 'package:flutter_test/flutter_test.dart';
import 'package:http/http.dart' as http;
import 'package:http/testing.dart';
import 'package:krishak_sathi/api/api_client.dart';

http.Response jsonResponse(Object body, int status) => http.Response.bytes(
      utf8.encode(jsonEncode(body)),
      status,
      headers: {'content-type': 'application/json; charset=utf-8'},
    );

void main() {
  test('reads the backend error text', () {
    expect(ApiClient.errorDetail({'detail': 'Wrong phone/email or password.'}), 'Wrong phone/email or password.');
    expect(
      ApiClient.errorDetail({
        'detail': [
          {'msg': 'Value error, price_min cannot be greater than price_max'},
          {'msg': 'Field required'},
        ]
      }),
      'price_min cannot be greater than price_max\nField required',
    );
    expect(ApiClient.errorDetail('not json'), isNull);
    expect(ApiClient.errorDetail({'other': 1}), isNull);
  });

  test('wrong password becomes an ApiException with the message', () async {
    final api = ApiClient('http://x', client: MockClient((req) async {
      expect(req.url.path, '/api/auth/login');
      expect(jsonDecode(req.body), {'identifier': '9800000000', 'password': 'bad', 'remember': false});
      return jsonResponse({'detail': 'Wrong phone/email or password.'}, 401);
    }));
    expect(
      () => api.login('9800000000', 'bad'),
      throwsA(isA<ApiException>()
          .having((e) => e.statusCode, 'status', 401)
          .having((e) => e.message, 'message', 'Wrong phone/email or password.')),
    );
  });

  test('no connection becomes a network ApiException', () async {
    final api = ApiClient('http://x', client: MockClient((_) async => throw http.ClientException('down')));
    expect(() => api.latestPrices(), throwsA(isA<ApiException>().having((e) => e.isNetwork, 'isNetwork', true)));
  });

  test('sends the login token and reads Nepali text as UTF-8', () async {
    final api = ApiClient('http://x', client: MockClient((req) async {
      expect(req.headers['Authorization'], 'Bearer abc');
      return jsonResponse({
        'price_date_bs': '2083-08-05',
        'is_stale': false,
        'items': [
          {'item_key': 'अदुवा', 'item_name_ne': 'अदुवा', 'unit': 'kg', 'price_min': 80, 'price_max': 100, 'price_avg': 90},
        ],
      }, 200);
    }))
      ..accessToken = 'abc';
    final prices = await api.latestPrices();
    expect(prices.dateBs, '2083-08-05');
    expect(prices.items.single.nameNe, 'अदुवा');
    expect(prices.items.single.avg, 90);
  });
}
