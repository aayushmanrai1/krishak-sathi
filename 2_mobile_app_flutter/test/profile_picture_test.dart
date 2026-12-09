// Profile pictures (Proposed, 4 Dec 2026): ready-made pictures, own photo, remove, and other people's pictures on
// listing cards. Uses its own small pretend backend (no real server, no camera).
import 'dart:convert';
import 'dart:typed_data';

import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:http/http.dart' as http;
import 'package:http/testing.dart';
import 'package:image/image.dart' as img;
import 'package:image_picker/image_picker.dart';
import 'package:krishak_sathi/api/api_client.dart';
import 'package:krishak_sathi/api/models.dart';
import 'package:krishak_sathi/features/listings/listing_widgets.dart';
import 'package:krishak_sathi/features/profile/profile_picture.dart';
import 'package:krishak_sathi/features/profile/profile_screen.dart';
import 'package:krishak_sathi/i18n/strings.dart';
import 'package:krishak_sathi/state/app_state.dart';
import 'package:krishak_sathi/state/remember_store.dart';
import 'package:krishak_sathi/widgets/avatar.dart';
import 'package:krishak_sathi/widgets/avatar_art.dart';
import 'package:krishak_sathi/widgets/avatar_pick.dart';
import 'package:provider/provider.dart';
import 'package:shared_preferences/shared_preferences.dart';

String en(String key, [Map<String, Object?> p = const {}]) => tr('en', key, p);

/// A pretend backend that remembers one person's picture and answers picture lookups.
class AvatarBackend {
  String? avatar;
  int version = 0;
  final calls = <String>[];
  final bodies = <Map<String, dynamic>>[];
  final others = <String, String?>{'f1': 'preset:4', 'f2': null};

  Map<String, dynamic> user() => {
    'id': 'u1',
    'role': 'farmer',
    'full_name': 'Sita Rai',
    'phone': '+9779800000000',
    'email': 's@example.com',
    'language': 'en',
    'status': 'active',
    'created_at': '2026-11-20T00:00:00Z',
    'avatar': avatar,
  };

  http.Response json(Object? body, [int status = 200]) => http.Response.bytes(
    utf8.encode(jsonEncode(body)),
    status,
    headers: {'content-type': 'application/json; charset=utf-8'},
  );

  http.Response handle(http.Request req) {
    final path = req.url.path;
    calls.add('${req.method} $path${req.url.query.isEmpty ? '' : '?${req.url.query}'}');
    if (req.body.isNotEmpty) bodies.add((jsonDecode(req.body) as Map).cast<String, dynamic>());
    switch ('${req.method} $path') {
      case 'PUT /api/me/avatar/preset':
        avatar = 'preset:${bodies.last['preset']}';
        return json(user());
      case 'PUT /api/me/avatar/photo':
        version++;
        avatar = 'photo:$version';
        return json(user());
      case 'DELETE /api/me/avatar':
        avatar = null;
        return json(user());
      case 'GET /api/avatars':
        final ids = req.url.queryParameters['ids']!.split(',');
        return json({
          'items': {for (final id in ids) id: others[id]},
        });
    }
    return json({'detail': 'Not Found'}, 404);
  }
}

Future<(AvatarBackend, AppState)> pumpWithLogin(WidgetTester tester, Widget child) async {
  tester.view.physicalSize = const Size(400, 860); // phone size
  tester.view.devicePixelRatio = 1.0;
  addTearDown(tester.view.reset);
  AvatarLookup.clear();
  SharedPreferences.setMockInitialValues({'language': 'en'});
  final prefs = await SharedPreferences.getInstance();
  final backend = AvatarBackend();
  final api = ApiClient('http://test', client: MockClient((req) async => backend.handle(req)));
  final state = AppState(api, prefs, remember: PrefsRememberStore(prefs));
  await state.signIn(LoginResult(accessToken: 'token', user: User.fromJson(backend.user())));
  await tester.pumpWidget(
    ChangeNotifierProvider.value(
      value: state,
      child: MaterialApp(home: child),
    ),
  );
  await tester.pumpAndSettle();
  return (backend, state);
}

Map<String, dynamic> listing(String id, String farmerId, String name) => {
  'id': id,
  'farmer_id': farmerId,
  'farmer_name': name,
  'crop': 'tomato',
  'variety': null,
  'unit': 'kg',
  'price_per_unit': 60,
  'quantity': 50,
  'quantity_remaining': 45,
  'photo_ids': <String>[],
  'status': 'active',
  'district': 'Ilam',
  'municipality': null,
  'notes': null,
  'ready_date': '2026-11-30',
  'location_is_approximate': true,
};

/// A test picture: smooth colours (like a real photo) or [noisy] (hard to make small).
Uint8List wideJpeg(int width, int height, {bool noisy = false}) {
  final picture = img.Image(width: width, height: height);
  for (var x = 0; x < width; x++) {
    for (var y = 0; y < height; y++) {
      if (noisy) {
        picture.setPixelRgb(x, y, (x * 7 + y) % 256, (y * 3) % 256, (x * y) % 256);
      } else {
        picture.setPixelRgb(x, y, 60 + x * 120 ~/ width, 140 + y * 80 ~/ height, 90);
      }
    }
  }
  return Uint8List.fromList(img.encodeJpg(picture, quality: 95));
}

Finder avatarIn(Finder parent) => find.descendant(of: parent, matching: find.byType(KsAvatar));

void main() {
  final pickBefore = ProfilePictureCard.pick;
  tearDown(() => ProfilePictureCard.pick = pickBefore);

  testWidgets('the four ready-made pictures draw at every size without errors', (tester) async {
    await tester.pumpWidget(
      Directionality(
        textDirection: TextDirection.ltr,
        child: Wrap(
          children: [
            for (final n in avatarPresets) ...[AvatarArt(n, size: 20), AvatarArt(n, size: 64), AvatarArt(n, size: 200)],
            const KsAvatar(name: 'Sita Rai', size: 48),
          ],
        ),
      ),
    );
    expect(tester.takeException(), isNull);
    expect(find.byType(AvatarArt), findsNWidgets(12));
    expect(find.text('SR'), findsOneWidget); // no picture: initials, as before
  });

  testWidgets('profile: choose a ready-made picture, then remove it', (tester) async {
    final (backend, state) = await pumpWithLogin(tester, const ProfileScreen());
    expect(find.text(en('av_title')), findsOneWidget);
    expect(find.text(en('av_none')), findsOneWidget);
    expect(find.text('SR'), findsNWidgets(2)); // header and the picture section
    expect(find.text(en('av_remove')), findsNothing);

    await tester.tap(find.byKey(const ValueKey('avatar_preset_2')));
    await tester.pumpAndSettle();
    expect(backend.calls, contains('PUT /api/me/avatar/preset'));
    expect(backend.bodies.last, {'preset': 2});
    expect(state.user!.avatar, 'preset:2');
    expect(find.text(en('av_saved')), findsOneWidget);
    expect(find.text('SR'), findsNothing);
    // header + section show basket picture 2; the four choices are drawn too
    expect(find.byWidgetPredicate((w) => w is AvatarArt && w.preset == 2), findsNWidgets(3));
    expect(find.byIcon(Icons.check_rounded), findsOneWidget);

    tester.state<ScaffoldMessengerState>(find.byType(ScaffoldMessenger)).hideCurrentSnackBar(); // it covers the button
    await tester.pumpAndSettle();
    await tester.ensureVisible(find.text(en('av_remove')));
    await tester.tap(find.text(en('av_remove')));
    await tester.pumpAndSettle();
    expect(backend.calls.last, 'DELETE /api/me/avatar');
    expect(state.user!.avatar, isNull);
    expect(find.text('SR'), findsNWidgets(2));
    expect(find.text(en('av_removed')), findsOneWidget);
  });

  testWidgets('profile: upload my own photo from the gallery', (tester) async {
    final jpeg = squareAvatarJpeg(wideJpeg(120, 80));
    ImageSource? asked;
    ProfilePictureCard.pick = (source) async {
      asked = source;
      return (base64Encode(jpeg), jpeg);
    };
    final (backend, state) = await pumpWithLogin(tester, const ProfileScreen());
    await tester.ensureVisible(find.text(en('av_upload')));
    await tester.tap(find.text(en('av_upload')));
    await tester.pumpAndSettle();
    expect(find.text(en('av_camera_note')), findsOneWidget); // says the camera opens only on a tap
    await tester.tap(find.text(en('av_gallery')));
    await tester.pumpAndSettle();
    expect(asked, ImageSource.gallery);
    expect(backend.bodies.last['image_b64'], base64Encode(jpeg));
    expect(state.user!.avatar, 'photo:1');
    // shown at once from memory, without downloading it again
    expect(find.byType(Image), findsNWidgets(2));
    expect(backend.calls.where((c) => c.contains('/api/users/')), isEmpty);
  });

  testWidgets('listing cards show each farmer\'s picture, asked for in one call', (tester) async {
    final (backend, _) = await pumpWithLogin(
      tester,
      Scaffold(
        body: ListView(
          children: [
            ListingCard(item: listing('l1', 'f1', 'Ram Thapa')),
            ListingCard(item: listing('l2', 'f1', 'Ram Thapa')),
            ListingCard(item: listing('l3', 'f2', 'Hari Karki')),
          ],
        ),
      ),
    );
    final lookups = backend.calls.where((c) => c.startsWith('GET /api/avatars')).toList();
    expect(lookups, ['GET /api/avatars?ids=f1%2Cf2']);
    expect(find.byWidgetPredicate((w) => w is AvatarArt && w.preset == 4), findsNWidgets(2)); // Ram chose the tractor
    expect(find.text('HK'), findsOneWidget); // Hari has no picture: initials
    expect(avatarIn(find.byType(ListingCard)), findsNWidgets(3));
  });

  test('a profile photo becomes a small 400 x 400 JPEG', () {
    final out = squareAvatarJpeg(wideJpeg(900, 500));
    final decoded = img.decodeJpg(out)!;
    expect((decoded.width, decoded.height), (400, 400));
    expect(out.length, lessThanOrEqualTo(maxAvatarBytes));
    final small = img.decodeJpg(squareAvatarJpeg(wideJpeg(120, 80)))!;
    expect((small.width, small.height), (80, 80)); // never made bigger than it was
    // a picture that is hard to compress is made smaller still, so it always fits the backend's limit
    expect(squareAvatarJpeg(wideJpeg(900, 500, noisy: true)).length, lessThanOrEqualTo(maxAvatarBytes));
  });
}
