import 'dart:convert';

import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:http/http.dart' as http;
import 'package:http/testing.dart';
import 'package:latlong2/latlong.dart';
import 'package:krishak_sathi/api/api_client.dart';
import 'package:krishak_sathi/features/calls/call_media.dart';
import 'package:krishak_sathi/features/calls/in_app_call.dart';
import 'package:krishak_sathi/features/listings/listings_screens.dart';
import 'package:krishak_sathi/features/map/map_picker.dart';
import 'package:krishak_sathi/features/offers/trust_widgets.dart';
import 'package:krishak_sathi/features/prices/price_dashboard.dart';
import 'package:krishak_sathi/features/shop/shop_screens.dart';
import 'package:krishak_sathi/i18n/strings.dart';
import 'package:krishak_sathi/main.dart';
import 'package:krishak_sathi/navigation/screens.dart';
import 'package:krishak_sathi/notify/phone_notifications.dart';
import 'package:krishak_sathi/state/app_state.dart';
import 'package:krishak_sathi/state/remember_store.dart';
import 'package:provider/provider.dart';
import 'package:shared_preferences/shared_preferences.dart';

String en(String key, [Map<String, Object?> p = const {}]) => tr('en', key, p);

const now = '2026-11-24T04:40:00+00:00';

Map<String, dynamic> listing({String status = 'active', bool photos = false}) => {
  'id': 'l1',
  'farmer_id': 'f1',
  'farmer_stars': 4.5,
  'farmer_ratings': 12,
  if (photos)
    'photos': [
      {'id': 'p1', 'added_at': DateTime.now().toUtc().subtract(const Duration(days: 2, hours: 1)).toIso8601String()},
      {'id': 'p2', 'added_at': DateTime.now().toUtc().toIso8601String()},
    ],
  'crop': 'tomato',
  'variety': null,
  'unit': 'kg',
  'price_per_unit': 60,
  'quantity': 50,
  'quantity_remaining': 45,
  'quantity_reserved': 5,
  'quantity_sold': 0,
  'farmer_name': 'Sita Rai',
  'district': 'Ilam',
  'municipality': null,
  'notes': null,
  'photo_ids': photos ? ['p1', 'p2'] : <String>[],
  'status': status,
  'ready_date': '2026-11-30',
  'location_is_approximate': true,
  'latitude': null,
  'longitude': null,
};

Map<String, dynamic> order(String status) => {
  'id': 'o1',
  'code': 'KS1043',
  'crop': 'tomato',
  'unit': 'kg',
  'quantity': 5,
  'price_per_unit': 40,
  'amount_due': 200,
  'paid': 0,
  'balance': 200,
  'awaiting_confirmation': 0,
  'payment_status': 'not_applicable',
  'status': status,
  'buyer_name': 'Green Basket',
  'farmer_name': 'Sita Rai',
  'buyer_id': 'b1',
  'farmer_id': 'f1',
  'farmer_phone': null,
  'buyer_phone': null,
  'needed_by': null,
  'note': null,
  'reason': null,
  'delivered_quantity': null,
  'delivery': null,
  'history': [
    {'at': now, 'status': 'requested', 'by_role': 'buyer', 'note': null},
  ],
};

/// A pretend backend for one user (a farmer unless [role] says otherwise). Every call is recorded in [calls].
class FakeBackend {
  FakeBackend(this.role);

  final String role;
  final calls = <String>[];
  final historyQueries = <Map<String, String>>[];

  /// Bodies of POST /api/listings (new harvests), with their `photos` (4 Dec 2026).
  final newListings = <Map<String, dynamic>>[];

  /// The main crops saved on the pretend account (null: never changed, so the 5 crops), and the pick lists the
  /// dashboard was asked for (3 Dec 2026).
  List<String>? savedPicks;
  final dashboardPicks = <List<String>?>[];

  static const defaultPicks = ['crop:tomato', 'crop:potato', 'crop:cauliflower', 'crop:cabbage', 'crop:green_beans'];

  /// Two of Kalimati's real tomato varieties: each keeps its own price (no combined crop price).
  static final tomatoItems = <Map<String, dynamic>>[
    {
      'item_key': 'गोलभेडाठूलो(नेपाली)',
      'item_name_ne': 'गोलभेडा ठूलो(नेपाली)',
      'item_name_en': 'Tomato Big(Nepali)',
      'crop_group': 'tomato',
      'unit': 'kg',
      'price_min': 60,
      'price_max': 70,
      'price_avg': 65,
      'price_date_bs': '2083-08-05',
      'previous_date_bs': '2083-08-04',
      'previous_avg': 63.4,
      'change_vs_previous_pct': 2.5,
    },
    {
      'item_key': 'गोलभेडासानो(लोकल)',
      'item_name_ne': 'गोलभेडा सानो(लोकल)',
      'item_name_en': 'Tomato Small(Local)',
      'crop_group': 'tomato',
      'unit': 'kg',
      'price_min': 15,
      'price_max': 25,
      'price_avg': 19.17,
      'price_date_bs': '2083-08-05',
      'previous_date_bs': '2083-08-04',
      'previous_avg': 20,
      'change_vs_previous_pct': -4.1,
    },
  ];

  /// Ginger (outside the 5 crops, same price as the day before) and an item Kalimati's English page has not named
  /// yet, sold for the first time (nothing to compare with).
  static final otherItems = <Map<String, dynamic>>[
    {
      'item_key': 'अदुवा',
      'item_name_ne': 'अदुवा',
      'item_name_en': 'Ginger',
      'crop_group': null,
      'unit': 'kg',
      'price_min': 80,
      'price_max': 100,
      'price_avg': 90,
      'price_date_bs': '2083-08-05',
      'previous_date_bs': '2083-08-04',
      'previous_avg': 90,
      'change_vs_previous_pct': 0.0,
    },
    {
      'item_key': 'नयाँतरकारी',
      'item_name_ne': 'नयाँ तरकारी',
      'crop_group': null,
      'unit': 'kg',
      'price_min': 10,
      'price_max': 20,
      'price_avg': 15,
      'price_date_bs': '2083-08-05',
      'previous_date_bs': null,
      'previous_avg': null,
      'change_vs_previous_pct': null,
    },
  ];

  /// Like GET /api/prices/dashboard: one card per pick, and every item of the day with its own change.
  Map<String, dynamic> dashboard(List<String>? asked) {
    final picks = asked == null ? defaultPicks : asked.where((p) => p.isNotEmpty).toList();
    final all = [...otherItems, ...tomatoItems];
    Map<String, dynamic> card(String pick) {
      if (pick == 'crop:tomato') {
        return {
          'pick': pick,
          'kind': 'crop',
          'crop': 'tomato',
          'status': 'ok',
          'unit': 'kg',
          'low': 15,
          'high': 70,
          'price_date_bs': '2083-08-05',
          'varieties': 2,
          'items': tomatoItems,
        };
      }
      if (pick.startsWith('crop:')) {
        return {'pick': pick, 'kind': 'crop', 'crop': pick.substring(5), 'status': 'no_data'};
      }
      final key = pick.substring(5);
      final row = all.where((i) => i['item_key'] == key);
      if (row.isEmpty) {
        return {'pick': pick, 'kind': 'item', 'item_key': key, 'status': 'no_data'};
      }
      final i = row.first;
      return {
        'pick': pick,
        'kind': 'item',
        'crop': i['crop_group'],
        'item_key': key,
        'item_name_ne': i['item_name_ne'],
        'item_name_en': i['item_name_en'],
        'status': 'ok',
        'unit': 'kg',
        'low': i['price_min'],
        'high': i['price_max'],
        'price_date_bs': '2083-08-05',
        'varieties': 1,
        'items': [i],
      };
    }

    return {
      'includes_demo_data': false,
      'is_stale': false,
      'picks': picks,
      'crops': [for (final p in picks) card(p)],
      'price_date_bs': '2083-08-05',
      'all_items': all,
    };
  }

  /// Status of the one pretend order; null means "requested" for a farmer and "accepted" for a buyer.
  String? orderStatus;
  bool listingPhotos = false;
  List<Map<String, dynamic>> updates = [];

  /// Calls inside the app (Proposed, 3-4 Dec 2026): a call ringing for me, and the status of call k1.
  Map<String, dynamic>? ringing;
  String callStatus = 'ringing';
  bool iAmCaller = true;
  Map<String, dynamic> callOut() => {
    'id': 'k1',
    'order_id': 'o1',
    'order_code': 'KS1043',
    'crop': 'tomato',
    'other_name': 'Ram Thapa',
    'i_am_caller': iAmCaller,
    'status': callStatus,
    'sdp': callStatus == 'ringing' && !iAmCaller
        ? 'v=0 their-offer'
        : (callStatus == 'answered' && iAmCaller ? 'v=0 their-answer' : null),
    'created_at': now,
  };

  /// Messages on the pretend order o1 (Proposed, 3 Dec 2026); the farmer's ready-made "ready" is already there.
  List<Map<String, dynamic>> orderMessages = [
    {'id': 'm1', 'by_role': 'farmer', 'by_name': 'Ram Thapa', 'quick': 'ready', 'text': null, 'at': now, 'mine': false},
  ];

  /// One price offer (3 Dec 2026): the buyer offered Rs 45 for 10 kg of a Rs 60 listing; the farmer's turn.
  Map<String, dynamic> offer() => {
    'id': 'of1',
    'code': 'OF1001',
    'listing_id': 'l1',
    'farmer_id': 'f1',
    'farmer_name': 'Sita Rai',
    'buyer_id': 'b1',
    'buyer_name': 'Green Basket',
    'crop': 'tomato',
    'variety': null,
    'unit': 'kg',
    'quantity': 10,
    'listed_price': 60,
    'moves': [
      {'by': 'buyer', 'price': 45, 'note': 'I can collect today', 'at': now},
    ],
    'price_on_table': 45,
    'status': 'open',
    'turn': 'farmer',
    'my_side': role == 'admin' ? null : role,
    'my_offers_left': role == 'farmer' ? 3 : 2,
    'can_answer': role == 'farmer',
    'expires_at': '2026-11-26T04:40:00+00:00',
    'order_id': null,
    'order_code': null,
    'ended_by': null,
    'end_note': null,
    'created_at': now,
    'updated_at': now,
  };

  Map<String, dynamic> complaint() => {
    'id': 'c1',
    'code': 'CP1001',
    'target_type': 'user',
    'target_id': 'b1',
    'target_name': 'Green Basket',
    'target_role': 'buyer',
    'reason': 'did_not_pay',
    'note': 'Not paid for 2 weeks',
    'order_code': 'KS1043',
    'order_id': 'o1',
    'status': 'open',
    'created_at': now,
    'resolved_at': null,
    'reporter_name': 'Sita Rai',
    'reporter_role': 'farmer',
    'target_user_id': 'b1',
    'target_user_status': 'active',
    'open_about_same': 2,
    'admin_name': null,
    'admin_reason': null,
  };
  Map<String, dynamic>? lastBody;
  bool published = true;
  bool rowsPublished = true; // false: the admin's book table still has unpublished rows
  Map<String, String> lastMapQuery = const {};
  Map<String, dynamic> farm = {
    'district': 'Ilam',
    'municipality': 'Suryodaya',
    'latitude': 26.91,
    'longitude': 87.93,
    'altitude_m': 1232,
    'altitude_source': 'lookup',
    'zone': 'mid_hills',
    'zone_source': 'altitude',
    'saved': true,
    'limits': {'terai_max_m': 800, 'mid_max_m': 1800, 'source': 'diary'},
  };

  late final List<Map<String, dynamic>> farms = [
    {...farm, 'id': 'f1', 'name': 'Upper field', 'is_main': true},
  ];

  Map<String, dynamic> farmList() => {
    'items': farms,
    'main_id': farms.where((f) => f['is_main'] == true).map((f) => f['id']).firstOrNull,
    'max_farms': 10,
    'limits': farm['limits'],
  };

  /// The buyer's shops (several per buyer, 4 Dec 2026). Empty at first, so Home and the map ask for a shop.
  final List<Map<String, dynamic>> shops = [];
  int _shopIds = 0;
  Map<String, String> lastNearbyQuery = const {};

  Map<String, dynamic>? get mainShop => shops.where((x) => x['is_main'] == true).firstOrNull;

  Map<String, dynamic> shopList() => {
    'items': [...shops.where((x) => x['is_main'] == true), ...shops.where((x) => x['is_main'] != true)],
    'main_id': mainShop?['id'],
    'max_shops': 10,
  };

  /// Diseases and pests (2 Dec 2026): one real row from the Krishi Diary (T8, page 224) with its three medicines.
  bool problemPublished = true;
  bool problemChecked = true;

  Map<String, dynamic> medicine(
    String option,
    String ne,
    String en,
    String dose,
    String amount,
    String unit,
    String litres,
    String registered,
    String pages,
    String level,
    bool held,
    String? note,
  ) => {
    'option': option,
    'name_ne': ne,
    'name_en': en,
    'dose_as_printed': dose,
    'amount': amount,
    'unit': unit,
    'per_litres': litres,
    'when_as_printed': null,
    'registered': registered,
    'list_pages': pages,
    'who_class': null,
    'hazard': null,
    'hazard_level': level,
    'held': held,
    'page': '224',
    'check_note': note,
  };

  Map<String, dynamic> problem() => {
    'id': 'tomato-T8',
    'crop': 'tomato',
    'ref': 'T8',
    'kind': 'pest',
    'name_ne': 'गोलभेंडाको पात खन्ने कीरा',
    'name_en': 'Tomato leaf miner (Tuta absoluta)',
    'symptoms_ne': 'यसले कलिलो फल बढी नष्ट गर्छ।',
    'symptoms_en': 'It mostly destroys young fruit.',
    'cause_en': 'Larvae of the insect Tuta absoluta (Meyrick).',
    'damage_en': 'Young fruit destroyed.',
    'care_ne': null,
    'care_en': 'Use a light trap, or a TLM-lure pheromone trap, one per ropani.',
    'biological_ne': null,
    'page': '224',
    'pdf_page': '235',
    'source': 'Krishi Diary 2083',
    'book_table': null,
    'check_note': role == 'admin' ? "The book prints 'Tomato leaf minor'." : null,
    'verified': problemChecked,
    'published': problemPublished,
    'medicines': [
      if (role == 'admin')
        medicine(
          '1',
          'ब्यासिलस थुरिन्जीनेसीस कुस्टाकी (बीटी) १% डब्लुपी',
          'Bacillus thuringiensis kurstaki (Bt) 1% WP',
          '१–२ ग्राम प्रति लि. पानीमा',
          '1-2',
          'g',
          '1',
          'strength differs',
          '111',
          'slight',
          true,
          'Book says 1% WP.',
        ),
      medicine(
        '2',
        'क्लोरएन्ट्रानिलिप्रोल १८.५% एससी',
        'Chlorantraniliprole 18.5% SC',
        '३ मिली प्रति १०लि. पानीमा राखी',
        '3',
        'ml',
        '10',
        'yes',
        '30-31',
        'unlikely',
        false,
        null,
      ),
    ],
  };

  Map<String, dynamic> practice() => {
    'id': 'p1',
    'crop': 'tomato',
    'group_ne': 'गोलभेंडा होचोजात',
    'varieties': 'रोमा',
    'timing': {'terai': 'भदौ-कात्तिक', 'mid_hills': 'फागुन/भदौ', 'high_hills': 'बैशाख-जेठ'},
    'months': {
      'terai': [5, 6, 7],
      'mid_hills': [5, 11],
      'high_hills': [1, 2],
    },
    'per_ropani': {
      'compost': {'text': '1500-2000', 'min': 1500, 'max': 2000},
      'urea': {'text': '8', 'min': 8, 'max': 8},
      'dap': {'text': '7', 'min': 7, 'max': 7},
      'mop': {'text': '5', 'min': 5, 'max': 5},
    },
    'row_cm': '75',
    'plant_cm': '45',
    'seed': {'text': '7-10 ग्राम', 'min': 7, 'max': 10, 'unit': 'g', 'seedlings': null},
    'days_to_harvest': null,
    'notes': null,
    'source': 'Koshi diary',
    'page': 164,
    'check_note': null,
    'verified': true,
    'published': rowsPublished,
  };

  Map<String, dynamic> inputOrder({String status = 'requested'}) => {
    'id': 'i1',
    'code': 'IN1001',
    'farmer_id': 'u1',
    'farmer_name': 'Sita Rai',
    'farmer_phone': role == 'admin' ? '+9779800000000' : null,
    'shop_id': 's1',
    'shop_name': 'Ilam Agrovet',
    'shop_district': 'Ilam',
    'shop_phone': '+9779800000099',
    'items': [
      {'name': 'Compost', 'quantity': 50, 'unit': 'kg'},
    ],
    'pickup_by': null,
    'note': null,
    'status': status,
    'status_note': null,
    'history': [
      {'status': 'requested', 'at': now, 'by': 'farmer', 'note': null},
    ],
    'created_at': now,
    'updated_at': now,
  };

  http.Response json(Object? body, [int status = 200]) => http.Response.bytes(
    utf8.encode(jsonEncode(body)),
    status,
    headers: {'content-type': 'application/json; charset=utf-8'},
  );

  http.Response handle(http.Request req) {
    calls.add('${req.method} ${req.url.path}');
    final user = {
      'id': 'u1',
      'role': role,
      'full_name': 'Sita Rai',
      'phone': '+9779800000000',
      'email': 's@example.com',
      'language': 'en',
      'status': 'active',
      'created_at': '2026-11-20T00:00:00Z',
    };
    final path = req.url.path;
    if (req.method != 'GET') {
      switch (path) {
        case '/api/listings': // a new harvest; photos come with it since 4 Dec 2026
          final body = (jsonDecode(req.body) as Map).cast<String, dynamic>();
          newListings.add(body);
          final photos = (body['photos'] as List? ?? const []);
          if (body['publish'] == true && photos.isEmpty) {
            return json({'detail': 'Add at least one photo of the harvest before publishing.'}, 422);
          }
          return json({
            ...listing(status: body['publish'] == true ? 'active' : 'draft'),
            'photo_ids': [for (var i = 0; i < photos.length; i++) 'np$i'],
          }, 201);
        case '/api/me/price-picks':
          savedPicks = ((jsonDecode(req.body) as Map)['picks'] as List).cast<String>();
          return json({'picks': savedPicks, 'is_default': false});
        case '/api/auth/login':
          final body = jsonDecode(req.body) as Map;
          if (body['password'] != 'right-password') {
            return json({'detail': 'Wrong phone/email or password.'}, 401);
          }
          return json({'two_step_required': true, 'challenge_token': 'c' * 30, 'sent_to': 's***@example.com'});
        case '/api/auth/login/verify':
          final body = jsonDecode(req.body) as Map;
          if (body['code'] != '123456') {
            return json({'detail': 'Wrong code.'}, 400);
          }
          return json({'access_token': 'token', 'user': user});
        case '/api/auth/otp/verify':
          final body = jsonDecode(req.body) as Map;
          if (body['code'] != '123456') {
            return json({'detail': 'The code is wrong or has expired.'}, 400);
          }
          return json({'proof_token': 'p' * 30, 'expires_in_minutes': 15});
        case '/api/auth/password/reset':
          return json({'message': 'ok'});
        case '/api/orders':
          return json({'code': 'KS1044', 'amount_due': 120});
        case '/api/orders/o1/rating':
          return json({'detail': 'You have already rated this order.'}, 409);
        case '/api/orders/o1/calls':
          lastBody = jsonDecode(req.body) as Map<String, dynamic>;
          iAmCaller = true;
          callStatus = 'ringing';
          return json(callOut(), 201);
        case '/api/calls/k1/answer':
          lastBody = jsonDecode(req.body) as Map<String, dynamic>;
          callStatus = 'answered';
          ringing = null;
          return json(callOut());
        case '/api/calls/k1/decline':
        case '/api/calls/k1/end':
          callStatus = callStatus == 'ringing' ? (path.endsWith('decline') ? 'declined' : 'cancelled') : 'ended';
          ringing = null;
          return json(callOut());
        case '/api/orders/o1/messages':
          lastBody = jsonDecode(req.body) as Map<String, dynamic>;
          final m = {
            'id': 'm${orderMessages.length + 1}',
            'by_role': role,
            'by_name': 'Sita Rai',
            'quick': lastBody!['quick'],
            'text': lastBody!['text'],
            'at': now,
            'mine': true,
          };
          orderMessages.add(m);
          return json(m, 201);
        case '/api/offers':
          lastBody = jsonDecode(req.body) as Map<String, dynamic>;
          return json({...offer(), 'code': 'OF1002'}, 201);
        case '/api/offers/of1/accept':
          return json({...offer(), 'status': 'agreed', 'order_id': 'o9', 'order_code': 'KS1050'});
        case '/api/offers/of1/counter':
        case '/api/offers/of1/decline':
        case '/api/offers/of1/withdraw':
        case '/api/complaints':
        case '/api/admin/complaints/c1/action':
          lastBody = jsonDecode(req.body) as Map<String, dynamic>;
          return json(
            path == '/api/complaints'
                ? {...complaint(), 'code': 'CP1002'}
                : (path.contains('complaints') ? complaint() : offer()),
          );
        case '/api/input-orders':
          lastBody = jsonDecode(req.body) as Map<String, dynamic>;
          return json(inputOrder(), 201);
        case '/api/admin/problems/load-book':
          return json({'added': 8, 'replaced': 0, 'unchanged': 0, 'changed_not_replaced': 0, 'errors': []});
        case '/api/admin/problems/tomato-T8/publish':
          lastBody = jsonDecode(req.body) as Map<String, dynamic>;
          if (lastBody!['published'] == true && lastBody!['verified'] != true) {
            return json({'detail': 'Check this item against the book page first, then publish it.'}, 422);
          }
          problemPublished = lastBody!['published'] == true;
          problemChecked = lastBody!['verified'] == true;
          return json(problem());
        case '/api/practices/p1/amounts':
          lastBody = jsonDecode(req.body) as Map<String, dynamic>;
          return json({
            'ropani': 2,
            'fertilizer_kg': {
              'compost': {'min': 3000, 'max': 4000},
              'urea': {'min': 16, 'max': 16},
              'dap': {'min': 14, 'max': 14},
              'mop': {'min': 10, 'max': 10},
            },
            'seed': {'min': 14, 'max': 20, 'unit': 'g'},
            'seedlings': null,
            'source': 'Koshi diary',
            'page': 164,
          });
        case '/api/admin/input-orders/i1/status':
          lastBody = jsonDecode(req.body) as Map<String, dynamic>;
          return json(inputOrder(status: lastBody!['status'] as String));
        case '/api/me/farm':
          lastBody = jsonDecode(req.body) as Map<String, dynamic>;
          return json({...farm, ...lastBody!});
        case '/api/admin/practices/publish-all':
          lastBody = jsonDecode(req.body) as Map<String, dynamic>;
          return json({'published': 1});
        case '/api/me/farms':
          lastBody = jsonDecode(req.body) as Map<String, dynamic>;
          farms.add({
            ...farm,
            ...lastBody!,
            'id': 'f${farms.length + 1}',
            'name': lastBody!['name'] ?? 'Farm 2',
            'is_main': false,
          });
          return json(farms.last, 201);
        case '/api/me/farms/f2/main':
          for (final f in farms) {
            f['is_main'] = f['id'] == 'f2';
          }
          return json(farmList());
        case '/api/me/shops':
          lastBody = jsonDecode(req.body) as Map<String, dynamic>;
          shops.add({
            ...lastBody!,
            'id': 'sh${++_shopIds}',
            'is_main': shops.isEmpty,
            'updated_at': '2026-12-04T00:00:00Z',
          });
          return json(shops.last, 201);
      }
      if (path.startsWith('/api/me/shops/')) {
        final id = path.split('/')[4];
        final shop = shops.where((x) => x['id'] == id).firstOrNull;
        if (shop == null) return json({'detail': 'Shop not found.'}, 404);
        if (path.endsWith('/main')) {
          for (final x in shops) {
            x['is_main'] = x['id'] == id;
          }
          return json(shopList());
        }
        if (req.method == 'PUT') {
          lastBody = jsonDecode(req.body) as Map<String, dynamic>;
          shop.addAll(lastBody!);
          return json(shop);
        }
        if (req.method == 'DELETE') {
          shops.remove(shop);
          if (shop['is_main'] == true && shops.isNotEmpty) shops.first['is_main'] = true;
          return json(shopList());
        }
      }
      if (path.startsWith('/api/me/farms/') && req.method == 'PUT') {
        lastBody = jsonDecode(req.body) as Map<String, dynamic>;
        return json({...farm, ...lastBody!, 'id': path.split('/').last});
      }
      if (path.startsWith('/api/me/farms/') && req.method == 'DELETE') {
        farms.removeWhere((f) => f['id'] == path.split('/').last);
        return json(farmList());
      }
      return json({});
    }
    switch (path) {
      case '/api/prices/latest':
        return json({'price_date_bs': '2083-08-05', 'is_stale': false, 'items': otherItems});
      case '/api/prices/dashboard':
        final asked = req.url.queryParametersAll['pick'];
        dashboardPicks.add(asked);
        return json(dashboard(asked));
      case '/api/me/price-picks':
        return json({'picks': savedPicks ?? defaultPicks, 'is_default': savedPicks == null});
      case '/api/prices/history':
        historyQueries.add(req.url.queryParameters);
        return json({
          'points': [
            {'price_date_bs': '2083-08-04', 'low': 60, 'avg': 63.5, 'high': 68, 'varieties': 1},
            {'price_date_bs': '2083-08-05', 'low': 60, 'avg': 65, 'high': 70, 'varieties': 1},
          ],
        });
      case '/api/notifications':
        return json({'items': updates, 'unread': updates.length});
      case '/api/offers':
        return json({
          'total': 1,
          'limit': 30,
          'skip': 0,
          'waiting_for_me': role == 'farmer' ? 1 : 0,
          'items': [offer()],
        });
      case '/api/admin/complaints':
        return json({
          'total': 1,
          'limit': 30,
          'skip': 0,
          'items': [complaint()],
        });
      case '/api/farmers/f1/reputation':
        return json({
          'farmer_id': 'f1',
          'farmer_name': 'Sita Rai',
          'average_stars': 4.5,
          'ratings_count': 12,
          'orders_completed': 20,
          'recent_comments': [
            {'stars': 5, 'comment': 'Fresh and on time', 'created_at': now},
          ],
        });
      case '/api/orders/summary':
        return json({
          'orders_by_status': {'requested': 1},
          'total_due': 200,
          'total_paid': 0,
          'total_balance': 200,
        });
      case '/api/orders':
        return json({
          'items': [order(orderStatus ?? (role == 'buyer' ? 'accepted' : 'requested'))],
          'total': 1,
        });
      case '/api/listings':
      case '/api/listings/mine':
        return json({
          'items': [listing(photos: listingPhotos)],
          'total': 1,
        });
      case '/api/me/shop':
        return mainShop == null ? json({'detail': 'No shop yet.'}, 404) : json(mainShop);
      case '/api/me/shops':
        return json(shopList());
      case '/api/nearby/listings':
        lastNearbyQuery = req.url.queryParameters;
        return json({
          'origin_latitude': double.parse(lastNearbyQuery['latitude'] ?? '26.91'),
          'origin_longitude': double.parse(lastNearbyQuery['longitude'] ?? '87.93'),
          'radius_km': 25,
          'total': 0,
          'items': [],
        });
      // Pages an update opens (4 Dec 2026)
      case '/api/orders/o1':
        return json(order(orderStatus ?? (role == 'buyer' ? 'accepted' : 'requested')));
      case '/api/offers/of1':
        return json(offer());
      case '/api/complaints/mine':
        return json({
          'total': 1,
          'limit': 50,
          'skip': 0,
          'items': [
            {...complaint(), 'status': 'dismissed', 'resolved_at': now},
          ],
        });
      case '/api/orders/o1/handover-code':
        return json({'code': '179067'});
      case '/api/calls/config':
        return json({'ice_servers': [], 'ring_seconds': 40, 'check_in_seconds': 3});
      case '/api/calls/incoming':
        return json({'call': ringing});
      case '/api/calls/k1':
        return json(callOut());
      case '/api/orders/o1/messages':
        final status = orderStatus ?? (role == 'buyer' ? 'accepted' : 'requested');
        return json({
          'items': orderMessages,
          'can_write': role != 'admin' && const ['accepted', 'delivered'].contains(status),
          'quick_replies': role == 'admin'
              ? <String>[]
              : role == 'farmer'
              ? ['ready', 'bringing_now', 'late', 'where_meet', 'call_me', 'ok', 'thanks']
              : ['coming_now', 'late', 'where_meet', 'call_me', 'ok', 'thanks'],
          'max_messages': 100,
          'text_max': 200,
        });
      case '/api/orders/o1/payments':
        return json([]);
      case '/api/guides':
        return json([]);
      case '/api/me/farm':
        return json(farm);
      case '/api/me/farms':
        return json(farmList());
      case '/api/scan/status':
        return json({
          'ready': true,
          'reason': null,
          'crops': ['beans', 'brinjal', 'tomato'],
        });
      case '/api/problems':
        final all = role == 'admin' && req.url.queryParameters['all'] == 'true';
        return json({
          'items': [if (all || problemPublished) problem()],
          'note': 'From the Koshi Province Agriculture Diary 2083.',
        });
      case '/api/problems/tomato-T8':
        if (role != 'admin' && !problemPublished) {
          return json({'detail': 'This advice is not published yet.'}, 404);
        }
        return json(problem());
      case '/api/practices':
        final zone =
            req.url.queryParameters['zone'] ?? (req.url.queryParameters['all_zones'] == 'true' ? null : farm['zone']);
        return json({
          'zone': zone,
          'current_month': 8,
          'month_is_exact': true,
          'items': [if (published) practice()],
        });
      case '/api/map':
        lastMapQuery = req.url.queryParameters;
        return json({
          'role': role,
          'radius_km': 30,
          'center': {'latitude': 26.91, 'longitude': 87.93},
          'me': role == 'farmer'
              ? {
                  'kind': 'farm',
                  'latitude': 26.91,
                  'longitude': 87.93,
                  'label': 'Suryodaya',
                  'zone': 'mid_hills',
                  'altitude_m': 1232,
                }
              : null,
          'listings': [
            if (role != 'farmer')
              {...listing(), 'latitude': 26.92, 'longitude': 87.95, 'distance_km': 2.1, 'mine': false},
          ],
          'buyer_shops': [
            if (role != 'buyer')
              {
                'shop_name': 'Green Basket',
                'district': 'Ilam',
                'municipality': 'Ilam',
                'latitude': 26.93,
                'longitude': 87.92,
                'distance_km': 2.4,
              },
          ],
          'input_shops': [
            if (role != 'buyer')
              {
                'id': 's1',
                'name': 'Ilam Agrovet',
                'district': 'Ilam',
                'municipality': 'Ilam',
                'products': 'seeds, compost',
                'phone': '+9779800000099',
                'latitude': 26.9,
                'longitude': 87.94,
                'distance_km': 1.5,
              },
          ],
          'note': 'about 1 km',
        });
      case '/api/places/search':
        return json({
          'items': [
            {'name': 'Suryodaya, Ilam, Koshi Province', 'latitude': 26.92, 'longitude': 88.01},
          ],
        });
      case '/api/input-shops':
        return json({
          'total': 1,
          'items': [
            {
              'id': 's1',
              'name': 'Ilam Agrovet',
              'district': 'Ilam',
              'products': 'seeds, compost',
              'phone': '+9779800000099',
              'active': true,
            },
          ],
        });
      case '/api/input-orders':
        return json({
          'total': 1,
          'items': [inputOrder()],
        });
      case '/api/admin/stats':
        return json({
          'suspended_users': 0,
          'deliveries_disputed': 0,
          'orders_with_unpaid_balance': 1,
          'total_outstanding': 550,
          'users_by_role': {'farmer': 3, 'buyer': 2},
          'listings_by_status': {'active': 4},
          'orders_by_status': {'requested': 1},
        });
      case '/api/admin/users':
        return json({
          'items': [
            {'id': 'b1', 'full_name': 'Green Basket', 'phone': '+9779800000001', 'role': 'buyer', 'status': 'active'},
          ],
          'total': 1,
        });
      case '/api/crop-reports':
        return json({'items': [], 'total': 0});
      case '/api/admin/orders':
        return json({'items': [], 'total': 0});
    }
    if (path.startsWith('/api/guides/')) {
      return json({'detail': 'Not published.'}, 404);
    }
    return json({'detail': 'Not Found'}, 404);
  }
}

Future<FakeBackend> pumpApp(WidgetTester tester, Map<String, Object> saved, {String role = 'farmer'}) async {
  SharedPreferences.setMockInitialValues(saved);
  final prefs = await SharedPreferences.getInstance();
  final backend = FakeBackend(role);
  final api = ApiClient('http://test', client: MockClient((req) async => backend.handle(req)));
  await tester.pumpWidget(
    ChangeNotifierProvider(
      create: (_) => AppState(api, prefs, remember: PrefsRememberStore(prefs)),
      child: const KrishakApp(),
    ),
  );
  await tester.pumpAndSettle();
  return backend;
}

/// Logs in with the pretend backend as [role] and returns once the home screen is shown.
Future<FakeBackend> logInAs(WidgetTester tester, String role) async {
  final backend = await pumpApp(tester, {'language': 'en'}, role: role);
  await tester.enterText(find.widgetWithText(TextFormField, en('phone_or_email')), '9800000000');
  await tester.enterText(find.widgetWithText(TextFormField, en('password')), 'right-password');
  await tester.tap(find.widgetWithText(FilledButton, en('login')));
  await tester.pumpAndSettle();
  await tester.enterText(find.byType(TextField), '123456');
  await tester.tap(find.widgetWithText(FilledButton, en('sec_verify')));
  await tester.pumpAndSettle();
  return backend;
}

Finder tabLabel(String text) => find.descendant(of: find.byType(NavigationBar), matching: find.text(text));

/// Admin "To do" tab (4 Dec 2026): open it and pick one of its lists (orders, complaints, crops, inputs).
Future<void> openTodo(WidgetTester tester, String list) async {
  await tester.tap(tabLabel(en('tab_todo')));
  await tester.pumpAndSettle();
  final tab = find.descendant(of: find.byType(TabBar), matching: find.text(en('adm_todo_$list')));
  await tester.ensureVisible(tab);
  await tester.pumpAndSettle();
  await tester.tap(tab);
  await tester.pumpAndSettle();
}

Future<void> phoneSize(WidgetTester tester) async {
  tester.view.physicalSize = const Size(400, 860);
  tester.view.devicePixelRatio = 1.0;
  addTearDown(tester.view.reset);
}

/// Calls in screen tests: no microphone, so this stands in for WebRTC (lib/features/calls/call_media.dart).
class FakeCallMedia extends CallMedia {
  FakeCallMedia({this.fail});

  static FakeCallMedia? last;
  static String? failNext; // a CallMediaException key the next call should fail with
  final String? fail;
  String? accepted;
  String? offerSeen;
  bool muted = false;
  bool closed = false;

  @override
  Future<String> createOffer(List<Map<String, dynamic>> iceServers) async {
    last = this;
    if (fail != null) throw CallMediaException(fail!);
    return 'v=0 my-offer';
  }

  @override
  Future<String> answerOffer(String offer, List<Map<String, dynamic>> iceServers) async {
    last = this;
    if (fail != null) throw CallMediaException(fail!);
    offerSeen = offer;
    Future.microtask(() => onState?.call('connected'));
    return 'v=0 my-answer';
  }

  @override
  Future<void> acceptAnswer(String answer) async {
    accepted = answer;
    onState?.call('connected');
  }

  @override
  Future<void> setMuted(bool muted) async => this.muted = muted;

  bool speaker = false; // the Loudspeaker button

  @override
  Future<void> setSpeaker(bool on) async => speaker = on;

  @override
  Future<void> close() async => closed = true;

  int resumed = 0; // taps on "Tap here to hear the other person"

  @override
  Future<bool> resumeSound() async {
    resumed++;
    return true;
  }
}

/// Phone notifications in screen tests (lib/notify/phone_notifications.dart): records what would be shown.
class FakePhoneNotifications extends PhoneNotifications {
  PhonePermission answer = PhonePermission.granted;
  PhonePermission now = PhonePermission.notAsked;
  bool asked = false;
  final shown = <({int id, String body, String route})>[];

  @override
  Future<PhonePermission> permission() async => now;

  @override
  Future<PhonePermission> ask() async {
    asked = true;
    return now = answer;
  }

  @override
  Future<void> show({
    required int id,
    required String title,
    required String body,
    required String route,
    required String channel,
    required String channelAbout,
  }) async => shown.add((id: id, body: body, route: route));

  @override
  Future<String?> takeLaunchRoute() async => null;
}

/// One item of /api/notifications, as app/feed.py makes it.
Map<String, dynamic> upd(
  String kind,
  String id,
  String code, {
  String crop = 'tomato',
  String who = 'Green Basket',
  String at = now,
  String? note,
  num? amount,
  String? unit,
}) => {
  'kind': kind,
  'at': at,
  'order_id': id,
  'order_code': code,
  'crop': crop,
  'other_name': who,
  'by_role': null,
  'note': note,
  'amount': amount,
  'unit': unit,
};

Future<void> openUpdates(WidgetTester tester) async {
  await tester.tap(tabLabel(en('tab_home')));
  await tester.pumpAndSettle();
  await tester.tap(find.byIcon(Icons.notifications_none_rounded));
  await tester.pumpAndSettle();
}

void main() {
  setUp(() => phoneNotifications = FakePhoneNotifications());

  createCallMedia = () {
    final fail = FakeCallMedia.failNext;
    FakeCallMedia.failNext = null;
    return FakeCallMedia(fail: fail);
  };

  testWidgets('first start asks for the language, then shows login in that language', (tester) async {
    await pumpApp(tester, {});
    expect(find.text('नेपाली'), findsOneWidget);
    expect(find.text('English'), findsOneWidget);

    await tester.tap(find.text('नेपाली'));
    await tester.pumpAndSettle();
    expect(find.widgetWithText(FilledButton, 'लगइन'), findsOneWidget);
  });

  testWidgets('wrong password shows the backend message; sign-up and forgot password are offered', (tester) async {
    await pumpApp(tester, {'language': 'en'});
    expect(find.text(en('register')), findsOneWidget);
    expect(find.text(en('sec_forgot_link')), findsOneWidget);
    await tester.enterText(find.widgetWithText(TextFormField, en('phone_or_email')), '9800000000');
    await tester.enterText(find.widgetWithText(TextFormField, en('password')), 'bad');
    await tester.tap(find.widgetWithText(FilledButton, en('login')));
    await tester.pumpAndSettle();
    expect(find.text('Wrong phone/email or password.'), findsOneWidget);
  });

  testWidgets('the eye button shows and hides the password', (tester) async {
    await pumpApp(tester, {'language': 'en'});
    final box = find.widgetWithText(TextField, en('password'));
    await tester.enterText(box, 'my-secret');
    expect(tester.widget<TextField>(box).obscureText, isTrue);
    await tester.tap(find.byTooltip(en('pw_show')));
    await tester.pump();
    expect(tester.widget<TextField>(box).obscureText, isFalse);
    await tester.tap(find.byTooltip(en('pw_hide')));
    await tester.pump();
    expect(tester.widget<TextField>(box).obscureText, isTrue);
  });

  testWidgets('sign-up screen asks for the details, then the emailed code', (tester) async {
    await phoneSize(tester);
    final backend = await pumpApp(tester, {'language': 'en'});
    await tester.tap(find.text(en('register')));
    await tester.pumpAndSettle();
    await tester.enterText(find.widgetWithText(TextField, en('full_name')), 'Ram Rai');
    await tester.enterText(find.widgetWithText(TextField, en('phone')), '9800000002');
    await tester.enterText(find.widgetWithText(TextField, en('sec_email')), 'ram@example.test');
    await tester.enterText(find.widgetWithText(TextField, en('password')), 'long-password');
    // the details page has no code box
    expect(find.text(en('sec_code')), findsNothing);
    await tester.tap(find.widgetWithText(FilledButton, en('sec_continue')));
    await tester.pumpAndSettle();
    expect(backend.calls, contains('POST /api/auth/otp/request'));
    // step 2 is its own page: the code, and none of the detail boxes
    expect(find.text(en('sec_reg_title')), findsOneWidget);
    expect(find.widgetWithText(TextField, en('sec_code')), findsOneWidget);
    expect(find.widgetWithText(TextField, en('full_name')), findsNothing);
    // the back arrow returns to the details with what was typed kept
    await tester.tap(find.byIcon(Icons.arrow_back));
    await tester.pumpAndSettle();
    expect(find.text('Ram Rai'), findsOneWidget);
    expect(find.widgetWithText(FilledButton, en('sec_continue')), findsOneWidget);
  });

  testWidgets('sign-up says which details are missing', (tester) async {
    await phoneSize(tester);
    final backend = await pumpApp(tester, {'language': 'en'});
    await tester.tap(find.text(en('register')));
    await tester.pumpAndSettle();
    await tester.enterText(find.widgetWithText(TextField, en('password')), 'abc123');
    await tester.tap(find.widgetWithText(FilledButton, en('sec_continue')));
    await tester.pumpAndSettle();
    expect(find.text(en('sec_fill_all')), findsOneWidget);
    expect(backend.calls, isNot(contains('POST /api/auth/otp/request')));
  });

  testWidgets('forgot password: the new password appears only after the code is verified', (tester) async {
    await phoneSize(tester);
    final backend = await pumpApp(tester, {'language': 'en'});
    await tester.tap(find.text(en('sec_forgot_link')));
    await tester.pumpAndSettle();
    await tester.enterText(find.widgetWithText(TextField, en('sec_forgot_id')), 's@example.com');
    await tester.tap(find.widgetWithText(FilledButton, en('sec_send_code')));
    await tester.pumpAndSettle();

    // step 2: only the code and Verify, no password boxes yet
    expect(find.widgetWithText(FilledButton, en('sec_verify')), findsOneWidget);
    expect(find.widgetWithText(TextField, en('sec_new_password')), findsNothing);
    expect(find.widgetWithText(FilledButton, en('sec_reset_btn')), findsNothing);

    // a wrong code keeps the person on step 2
    await tester.enterText(find.byType(TextField).first, '111111');
    await tester.tap(find.widgetWithText(FilledButton, en('sec_verify')));
    await tester.pumpAndSettle();
    expect(find.text('The code is wrong or has expired.'), findsOneWidget);
    expect(find.widgetWithText(TextField, en('sec_new_password')), findsNothing);

    // the right code opens step 3
    await tester.enterText(find.byType(TextField).first, '123456');
    await tester.tap(find.widgetWithText(FilledButton, en('sec_verify')));
    await tester.pumpAndSettle();
    expect(find.text(en('sec_code_ok_new_password')), findsOneWidget);
    expect(find.widgetWithText(FilledButton, en('sec_verify')), findsNothing);

    // too short is refused before anything is sent
    await tester.enterText(find.widgetWithText(TextField, en('sec_new_password')), 'abc12');
    await tester.enterText(find.widgetWithText(TextField, en('sec_confirm_password')), 'abc12');
    await tester.tap(find.widgetWithText(FilledButton, en('sec_reset_btn')));
    await tester.pumpAndSettle();
    expect(backend.calls, isNot(contains('POST /api/auth/password/reset')));

    await tester.enterText(find.widgetWithText(TextField, en('sec_new_password')), 'abc123');
    await tester.enterText(find.widgetWithText(TextField, en('sec_confirm_password')), 'abc123');
    await tester.tap(find.widgetWithText(FilledButton, en('sec_reset_btn')));
    await tester.pumpAndSettle();
    expect(backend.calls, contains('POST /api/auth/password/reset'));
  });

  testWidgets('farmer: home, my listings, accept an order, log out', (tester) async {
    await phoneSize(tester);
    final backend = await logInAs(tester, 'farmer');
    expect(find.text(en('home_hello', {'name': 'Sita Rai'})), findsOneWidget);
    expect(find.text('Rs 15–70'), findsOneWidget); // tomato card: Kalimati's exact lowest–highest, no made-up average
    for (final tab in ['home', 'sell', 'orders', 'guide', 'profile']) {
      expect(tabLabel(en('tab_$tab')), findsOneWidget, reason: tab);
    }

    await tester.tap(tabLabel(en('tab_sell')));
    await tester.pumpAndSettle();
    expect(find.text(en('my_listings_title')), findsOneWidget);
    expect(find.text(en('act_pause')), findsOneWidget);

    await tester.tap(tabLabel(en('tab_orders')));
    await tester.pumpAndSettle();
    expect(find.textContaining('KS1043'), findsOneWidget);
    await tester.tap(find.widgetWithText(FilledButton, en('ord_accept')));
    await tester.pumpAndSettle();
    expect(backend.calls, contains('POST /api/orders/o1/accept'));
    expect(find.text(en('ord_done')), findsOneWidget);

    // The Refresh button (for mouse users) loads the orders again.
    final before = backend.calls.length;
    await tester.tap(find.byIcon(Icons.refresh));
    await tester.pumpAndSettle();
    expect(backend.calls.skip(before).where((c) => c.startsWith('GET /api/orders')), isNotEmpty);

    await tester.tap(tabLabel(en('tab_profile')));
    await tester.pumpAndSettle();
    // the Profile page is longer since profile pictures (4 Dec 2026): scroll the button itself into view
    await tester.ensureVisible(find.text(en('logout')));
    await tester.pumpAndSettle();
    await tester.tap(find.text(en('logout')));
    await tester.pumpAndSettle();
    expect(find.widgetWithText(FilledButton, en('login')), findsOneWidget);
  });

  testWidgets('rating an order that was already rated elsewhere closes the form without an error', (tester) async {
    await phoneSize(tester);
    final backend = await logInAs(tester, 'farmer');
    backend.orderStatus = 'completed';
    await tester.tap(tabLabel(en('tab_orders')));
    await tester.pumpAndSettle();
    await tester.tap(find.text(en('rate_title')).first);
    await tester.pumpAndSettle();
    await tester.tap(find.text(en('rate_btn')));
    await tester.pumpAndSettle();
    expect(backend.calls, contains('POST /api/orders/o1/rating'));
    expect(find.text('You have already rated this order.'), findsOneWidget);
    expect(find.text(en('rate_btn')), findsNothing); // the form closed
    expect(find.text(en('rate_title')), findsNothing); // the card now says it was rated
  });

  testWidgets('farmer: handover box takes numbers only and explains where the code comes from', (tester) async {
    await phoneSize(tester);
    final backend = await logInAs(tester, 'farmer');
    backend.orderStatus = 'accepted';
    await tester.tap(tabLabel(en('tab_orders')));
    await tester.pumpAndSettle();
    final codeBox = find.widgetWithText(TextField, en('ho_input'));
    expect(codeBox, findsOneWidget);
    expect(find.text(en('ho_input_help', {'code': 'KS1043'})), findsOneWidget);
    await tester.enterText(codeBox, 'KS1043');
    expect(tester.widget<TextField>(codeBox).controller!.text, '1043'); // letters are dropped
    await tester.enterText(codeBox, '12345678');
    expect(tester.widget<TextField>(codeBox).controller!.text, '123456'); // at most 6 numbers
    await tester.enterText(codeBox, '123');
    await tester.ensureVisible(find.widgetWithText(FilledButton, en('ord_deliver_btn')));
    await tester.pumpAndSettle();
    await tester.tap(find.widgetWithText(FilledButton, en('ord_deliver_btn')));
    await tester.pumpAndSettle();
    expect(find.text(en('sec_handover_bad')), findsOneWidget);
    expect(backend.calls, isNot(contains('POST /api/orders/o1/deliver')));
    // the Price offers button at the top of Orders (3 Dec 2026) moved the screen down: scroll to the line first
    await tester.ensureVisible(find.text(en('ho_how_title')));
    await tester.pumpAndSettle();
    await tester.tap(find.text(en('ho_how_title')));
    await tester.pumpAndSettle();
    expect(find.text(en('ho_step2')), findsOneWidget);
  });

  testWidgets('prices: market summary, crop table, and choosing a crop from the table', (tester) async {
    await phoneSize(tester);
    final backend = await logInAs(tester, 'farmer');
    await tester.tap(find.text(en('tile_prices')));
    await tester.pumpAndSettle();
    expect(find.text(en('pd_summary_title')), findsOneWidget);
    expect(find.text(en('prices_note')), findsOneWidget); // wholesale, not farm-gate
    expect(find.text('+2.5%'), findsWidgets); // the first variety's own change: badge, variety list and table
    expect(find.text('Rs 65'), findsOneWidget); // its exact Kalimati average, as on Kalimati's page
    expect(find.text(en('pd_change_over', {'pct': '+2.4%', 'n': 2})), findsOneWidget); // 63.5 -> 65 in the history
    expect(backend.historyQueries.last['item'], 'गोलभेडाठूलो(नेपाली)'); // the chart is for that one variety
    final page = find.byWidgetPredicate((w) => w is Scrollable && w.axisDirection == AxisDirection.down).first;
    await tester.scrollUntilVisible(find.text(en('pd_all_crops')), 200, scrollable: page);
    await tester.pumpAndSettle();
    final potatoRow = find.descendant(of: find.byType(InkWell), matching: find.textContaining(en('crop_potato')));
    await tester.tap(potatoRow.last);
    await tester.pumpAndSettle();
    expect(find.text(en('no_data')), findsOneWidget); // potato has no prices in the pretend backend
  });

  testWidgets('prices: Up, Down, Same and No data count ALL Kalimati items; tapping one lists and shows them', (
    tester,
  ) async {
    await phoneSize(tester);
    final backend = await logInAs(tester, 'farmer');
    await tester.tap(find.text(en('tile_prices')));
    await tester.pumpAndSettle();
    // 4 items in the pretend Kalimati list: 2 tomatoes, ginger and a new item
    expect(find.text(en('pd_counted_by_variety', {'n': 4})), findsOneWidget);
    final sheet = find.byType(BottomSheet);
    Future<void> closeList() async {
      await tester.tapAt(const Offset(10, 10));
      await tester.pumpAndSettle();
    }

    // Up: only Tomato Big(Nepali), +2.5%.
    await tester.tap(find.text(en('pd_up')));
    await tester.pumpAndSettle();
    expect(find.text(en('pd_list_up', {'n': 1})), findsOneWidget);
    expect(find.descendant(of: sheet, matching: find.text('Tomato Big(Nepali)')), findsOneWidget);
    expect(find.descendant(of: sheet, matching: find.text('+2.5%')), findsOneWidget);
    expect(find.descendant(of: sheet, matching: find.textContaining(en('prices_note'))), findsOneWidget);
    await closeList();
    // Same: ginger, an item outside the 5 crops. Tapping it shows ginger on its own, with its own chart.
    await tester.tap(find.text(en('pd_same')));
    await tester.pumpAndSettle();
    expect(find.text(en('pd_list_same', {'n': 1})), findsOneWidget);
    await tester.tap(find.descendant(of: sheet, matching: find.text('Ginger')));
    await tester.pumpAndSettle();
    expect(find.byType(BottomSheet), findsNothing);
    expect(find.text('Rs 90'), findsOneWidget);
    expect(backend.historyQueries.last['item'], 'अदुवा');
    expect(backend.historyQueries.last.containsKey('crop'), isFalse); // any Kalimati item, no crop needed
    // Down: only Tomato Small(Local), -4.1%; tapping it shows it inside the tomato card.
    final page = find.byWidgetPredicate((w) => w is Scrollable && w.axisDirection == AxisDirection.down).first;
    await tester.fling(page, const Offset(0, 3000), 3000); // back to the top of the page
    await tester.pumpAndSettle();
    await tester.tap(find.text(en('pd_down')));
    await tester.pumpAndSettle();
    expect(find.text(en('pd_list_down', {'n': 1})), findsOneWidget);
    await tester.tap(find.descendant(of: sheet, matching: find.text('Tomato Small(Local)')));
    await tester.pumpAndSettle();
    expect(find.text('Rs 19.17'), findsOneWidget);
    expect(backend.historyQueries.last['item'], 'गोलभेडासानो(लोकल)');
    // No data: the new item has no earlier market day to compare with.
    await tester.fling(page, const Offset(0, 3000), 3000);
    await tester.pumpAndSettle();
    await tester.tap(find.text(en('pd_no_data')).first); // the summary box (crop cards say it too)
    await tester.pumpAndSettle();
    expect(find.text(en('pd_list_none', {'n': 1})), findsOneWidget);
    expect(find.descendant(of: sheet, matching: find.text('नयाँ तरकारी')), findsOneWidget);
    expect(find.descendant(of: sheet, matching: find.text(en('pd_list_no_prev'))), findsOneWidget);
  });

  testWidgets('prices: my main crops: at most 5; remove a crop, then add any Kalimati item; kept on the account', (
    tester,
  ) async {
    await phoneSize(tester);
    final backend = await logInAs(tester, 'farmer');
    await tester.tap(find.text(en('tile_prices')));
    await tester.pumpAndSettle();
    expect(backend.dashboardPicks.last, FakeBackend.defaultPicks); // the 5 crops until the user changes them
    await tester.tap(find.text(en('pd_edit_picks')).first);
    await tester.pumpAndSettle();
    expect(find.text(en('pd_edit_title')), findsOneWidget);
    final sheet = find.byType(BottomSheet);
    expect(find.text(en('pd_my_crops_n', {'n': 5, 'max': 5})), findsOneWidget);
    expect(find.text(en('pd_picks_full', {'n': 5})), findsOneWidget); // the 5 crops fill the list
    // Ginger cannot be added while 5 are kept: a message says to remove one first; nothing is saved.
    await tester.enterText(find.descendant(of: sheet, matching: find.byType(TextField)), 'gin');
    await tester.pumpAndSettle();
    Finder gingerStar() => find.descendant(
      of: find.ancestor(of: find.text('Ginger'), matching: find.byType(ListTile)),
      matching: find.byTooltip(en('pd_pick_add')),
    );
    await tester.tap(gingerStar());
    await tester.pumpAndSettle();
    expect(find.text(en('pd_picks_full_title', {'n': 5})), findsOneWidget);
    expect(backend.savedPicks, isNull);
    await tester.tap(find.text(en('act_close')));
    await tester.pumpAndSettle();
    // Remove potato first: clear the search, tap the star on the Potato line among my main crops.
    await tester.enterText(find.descendant(of: sheet, matching: find.byType(TextField)), '');
    await tester.pumpAndSettle();
    final potatoLine = find.ancestor(of: find.text(en('crop_potato')), matching: find.byType(ListTile)).first;
    await tester.tap(find.descendant(of: potatoLine, matching: find.byTooltip(en('pd_pick_remove'))));
    await tester.pumpAndSettle();
    expect(backend.savedPicks, ['crop:tomato', 'crop:cauliflower', 'crop:cabbage', 'crop:green_beans']);
    expect(find.text(en('pd_my_crops_n', {'n': 4, 'max': 5})), findsOneWidget);
    // Now ginger can be added.
    await tester.enterText(find.descendant(of: sheet, matching: find.byType(TextField)), 'gin');
    await tester.pumpAndSettle();
    await tester.tap(gingerStar());
    await tester.pumpAndSettle();
    expect(backend.savedPicks, ['crop:tomato', 'crop:cauliflower', 'crop:cabbage', 'crop:green_beans', 'item:अदुवा']);
    // close the sheet like the phone's back button (it is tall on a phone, so there is no free space to tap)
    Navigator.of(tester.element(find.text(en('pd_edit_title')))).pop();
    await tester.pumpAndSettle();
    expect(find.byType(BottomSheet), findsNothing);
    // The dashboard was asked again with the new list, and shows a Ginger card; potato is gone.
    expect(backend.dashboardPicks.last, backend.savedPicks);
    final strip = find.byType(CropPriceStrip);
    expect(find.descendant(of: strip, matching: find.text(en('crop_potato'))), findsNothing);
    // The cards scroll sideways on a phone; ginger is the 5th card.
    final sideways = find.descendant(of: strip, matching: find.byType(Scrollable));
    final gingerCard = find.descendant(of: strip, matching: find.text('Ginger'));
    await tester.scrollUntilVisible(gingerCard, 150, scrollable: sideways);
    await tester.drag(sideways, const Offset(-300, 0)); // to the end of the row, so the whole card is on screen
    await tester.pumpAndSettle();
    expect(gingerCard, findsOneWidget);
    // Ginger's card shows Kalimati's price and opens ginger's own chart.
    await tester.tap(gingerCard);
    await tester.pumpAndSettle();
    expect(find.text('Rs 90'), findsOneWidget);
    expect(backend.historyQueries.last['item'], 'अदुवा');
  });

  // The student's request (4 Dec 2026): photos are added WITH the new harvest, not after publishing.
  testWidgets('new harvest: photos are added on the form; publishing needs one; a draft can be saved without', (
    tester,
  ) async {
    await phoneSize(tester);
    final backend = await logInAs(tester, 'farmer');
    // A real 1 x 1 pixel PNG stands in for the camera (the server gets whatever the picker gives).
    const pixel = 'iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mNkYPhfDwAChwGA60e6kgAAAABJRU5ErkJggg==';
    pickHarvestPhoto = (context, s) async => pixel;
    addTearDown(() => pickHarvestPhoto = choosePhoto);
    await tester.tap(find.text(en('tile_sell')));
    await tester.pumpAndSettle();
    // The form has the photo part before the review button.
    expect(find.text(en('new_photos_title')), findsOneWidget);
    await tester.ensureVisible(find.text(en('listing_review_btn')));
    await tester.pumpAndSettle();
    await tester.tap(find.text(en('listing_review_btn')));
    await tester.pumpAndSettle();
    // Review without a photo: Publish is off and says why; Save as draft still works.
    expect(find.text(en('new_photos_needed')), findsOneWidget);
    final publish = find.widgetWithText(FilledButton, en('listing_publish'));
    expect(tester.widget<FilledButton>(publish).onPressed, isNull);
    // Add two photos right here, remove one: one is left and Publish turns on.
    final add = find.widgetWithText(OutlinedButton, en('photos_btn', {'n': 0}));
    await tester.tap(add);
    await tester.pumpAndSettle();
    await tester.tap(find.widgetWithText(OutlinedButton, en('photos_btn', {'n': 1})));
    await tester.pumpAndSettle();
    expect(find.byTooltip(en('photo_remove')), findsNWidgets(2));
    await tester.tap(find.byTooltip(en('photo_remove')).first);
    await tester.pumpAndSettle();
    expect(find.byTooltip(en('photo_remove')), findsOneWidget);
    expect(find.text(en('new_photos_needed')), findsNothing);
    expect(tester.widget<FilledButton>(publish).onPressed, isNotNull);
    await tester.tap(publish);
    await tester.pumpAndSettle();
    // The harvest and its photo went in ONE request.
    expect(backend.newListings, hasLength(1));
    expect(backend.newListings.single['publish'], isTrue);
    expect(backend.newListings.single['photos'], [pixel]);
  });

  testWidgets('new harvest: a draft can be saved without a photo', (tester) async {
    await phoneSize(tester);
    final backend = await logInAs(tester, 'farmer');
    await tester.tap(find.text(en('tile_sell')));
    await tester.pumpAndSettle();
    await tester.ensureVisible(find.text(en('listing_review_btn')));
    await tester.pumpAndSettle();
    await tester.tap(find.text(en('listing_review_btn')));
    await tester.pumpAndSettle();
    await tester.ensureVisible(find.text(en('listing_draft_btn')));
    await tester.pumpAndSettle();
    await tester.tap(find.text(en('listing_draft_btn')));
    await tester.pumpAndSettle();
    expect(backend.newListings.single['publish'], isFalse);
    expect(backend.newListings.single['photos'], isEmpty);
  });

  // Found by hand on 4 Dec 2026: a list made before logging in was copied into EVERY new account that logged in on the
  // same browser (a shop owner got the farmer's list). It is now moved to the first account only.
  testWidgets('main crops made before logging in go to the first account only, not to the next one on the phone', (
    tester,
  ) async {
    await phoneSize(tester);
    const device = ['crop:tomato', 'item:अदुवा'];
    final backend = await pumpApp(tester, {'language': 'en', 'price_picks': device});
    Future<void> logIn() async {
      await tester.enterText(find.widgetWithText(TextFormField, en('phone_or_email')), '9800000000');
      await tester.enterText(find.widgetWithText(TextFormField, en('password')), 'right-password');
      await tester.tap(find.widgetWithText(FilledButton, en('login')));
      await tester.pumpAndSettle();
      await tester.enterText(find.byType(TextField), '123456');
      await tester.tap(find.widgetWithText(FilledButton, en('sec_verify')));
      await tester.pumpAndSettle();
    }

    await logIn();
    expect(backend.savedPicks, device); // moved to the first account
    final prefs = await SharedPreferences.getInstance();
    expect(prefs.getStringList('price_picks'), isNull); // and taken off the device
    // Log out; the next person on this phone has an account that never saved a list.
    await tester.tap(tabLabel(en('tab_profile')));
    await tester.pumpAndSettle();
    // the Profile page is longer since profile pictures (4 Dec 2026): scroll the button itself into view
    await tester.ensureVisible(find.text(en('logout')));
    await tester.pumpAndSettle();
    await tester.tap(find.text(en('logout')));
    await tester.pumpAndSettle();
    backend.savedPicks = null;
    await logIn();
    expect(backend.savedPicks, isNull); // nothing copied into the second account
  });

  // All 3 kinds of account (4 Dec 2026): farmer and buyer (shop owner) open prices from Home; the admin from the Prices
  // tab, which now has All items too (it had only the Main crops dashboard before).
  for (final role in ['farmer', 'buyer', 'admin']) {
    testWidgets('prices ($role): tapping any item on All items opens the same detail as a main crop', (tester) async {
      await phoneSize(tester);
      final backend = await logInAs(tester, role);
      if (role == 'admin') {
        await tester.tap(tabLabel(en('tab_prices')));
        await tester.pumpAndSettle();
        expect(find.text(en('adm_price_form')), findsOneWidget); // the admin keeps "enter a price by hand"
      } else {
        await tester.tap(find.text(en('tile_prices')).last);
      }
      await tester.pumpAndSettle();
      await tester.tap(find.text(en('price_all_items_tab')));
      await tester.pumpAndSettle();
      await tester.tap(find.text('Ginger'));
      await tester.pumpAndSettle();
      // Ginger's own page: Kalimati average, change, previous day, lowest / highest, star and its own chart.
      expect(find.text('Rs 90'), findsWidgets); // the big Kalimati average (and the highest)
      expect(find.text(en('pd_kalimati_avg').toUpperCase()), findsOneWidget);
      expect(find.textContaining(en('pd_prev_avg', {'avg': '90', 'date': '2083-08-04'})), findsOneWidget);
      expect(find.text(en('lowest')), findsOneWidget);
      expect(find.text(en('highest')), findsOneWidget);
      expect(find.text(en('pd_chart_title')), findsOneWidget);
      expect(find.byTooltip(en('pd_pick_add')), findsOneWidget);
      expect(find.text(en('prices_note')), findsOneWidget); // wholesale, not farm-gate
      expect(backend.historyQueries.last['item'], 'अदुवा');
      expect(backend.historyQueries.last.containsKey('crop'), isFalse);
      // Back to the list.
      await tester.pageBack();
      await tester.pumpAndSettle();
      expect(find.text(en('pd_items_count', {'n': 2})), findsOneWidget);
    });
  }

  testWidgets('prices: All items has a star on every item; with 5 main crops it asks to remove one first', (
    tester,
  ) async {
    await phoneSize(tester);
    final backend = await logInAs(tester, 'buyer');
    await tester.tap(find.text(en('tile_prices')).last);
    await tester.pumpAndSettle();
    await tester.tap(find.text(en('price_all_items_tab')));
    await tester.pumpAndSettle();
    expect(find.text('0.0%'), findsOneWidget); // ginger's own change is listed
    // The 5 crops already fill the main crops: the star says to remove one first, and nothing is saved.
    await tester.tap(find.byTooltip(en('pd_pick_add')).last); // the new item (last row)
    await tester.pumpAndSettle();
    expect(find.text(en('pd_picks_full', {'n': 5})), findsOneWidget);
    expect(backend.savedPicks, isNull);
    expect(find.byTooltip(en('pd_pick_remove')), findsNothing);
  });

  testWidgets('prices: every variety shows its own Kalimati price, and tapping one shows it', (tester) async {
    await phoneSize(tester);
    final backend = await logInAs(tester, 'farmer');
    await tester.tap(find.text(en('tile_prices')));
    await tester.pumpAndSettle();
    expect(find.text('Rs 43.2'), findsNothing); // no combined crop price anywhere
    expect(find.text('19.17'), findsWidgets); // the second variety's exact Kalimati average is listed too
    expect(find.text('गोलभेडा सानो(लोकल)'), findsNothing); // English app: Kalimati's English names
    await tester.ensureVisible(find.text('Tomato Small(Local)').first);
    await tester.pumpAndSettle();
    await tester.tap(find.text('Tomato Small(Local)').first);
    await tester.pumpAndSettle();
    expect(find.text('Rs 19.17'), findsOneWidget); // now the big price is that variety's
    expect(find.text('-4.1%'), findsWidgets); // and its own change
    expect(find.textContaining(en('pd_prev_avg', {'avg': '20', 'date': '2083-08-04'})), findsOneWidget);
    expect(backend.historyQueries.last['item'], 'गोलभेडासानो(लोकल)');
  });

  testWidgets('prices in Nepali: item names in Nepali; an item with no English name stays Nepali in English', (
    tester,
  ) async {
    await phoneSize(tester);
    await pumpApp(tester, {'language': 'ne'});
    await tester.tap(find.text(tr('ne', 'home_go_prices')));
    await tester.pumpAndSettle();
    expect(find.text('गोलभेडा सानो(लोकल)'), findsWidgets);
    expect(find.text('Tomato Small(Local)'), findsNothing);
    await tester.tap(find.text(tr('ne', 'price_all_items_tab')));
    await tester.pumpAndSettle();
    expect(find.text('अदुवा'), findsOneWidget); // the All items tab in Nepali
    expect(find.text('Ginger'), findsNothing);
  });

  testWidgets('prices in English: All items shows Kalimati\'s English names, Nepali when there is none', (
    tester,
  ) async {
    await phoneSize(tester);
    await pumpApp(tester, {'language': 'en'});
    await tester.tap(find.text(en('home_go_prices')));
    await tester.pumpAndSettle();
    await tester.tap(find.text(en('price_all_items_tab')));
    await tester.pumpAndSettle();
    expect(find.text('Ginger'), findsOneWidget);
    expect(find.text('अदुवा'), findsNothing);
    expect(find.text('नयाँ तरकारी'), findsOneWidget);
    await tester.enterText(find.byType(TextField), 'अदु'); // a Nepali search still finds it in English
    await tester.pumpAndSettle();
    expect(find.text('Ginger'), findsOneWidget);
  });

  testWidgets('input request: farmer sends one from a shop; admin passes it on', (tester) async {
    await phoneSize(tester);
    final backend = await logInAs(tester, 'farmer');
    await tester.tap(tabLabel(en('tab_guide')));
    await tester.pumpAndSettle();
    await tester.tap(find.text(en('guide_shops')));
    await tester.pumpAndSettle();
    await tester.tap(find.text(en('inp_request_btn')));
    await tester.pumpAndSettle();
    await tester.tap(find.text(en('inp_send')));
    await tester.pumpAndSettle();
    expect(find.text(en('inp_need_item')), findsOneWidget); // nothing filled in yet
    await tester.enterText(find.widgetWithText(TextField, en('inp_item_name')), 'Compost');
    await tester.enterText(find.widgetWithText(TextField, en('inp_qty')), '50');
    await tester.tap(find.text(en('inp_send')));
    await tester.pumpAndSettle();
    expect(backend.calls, contains('POST /api/input-orders'));
    expect((backend.lastBody!['items'] as List).single, {'name': 'Compost', 'quantity': 50.0, 'unit': 'kg'});
    expect(find.text(en('inp_my_title')), findsOneWidget); // opened My input requests
    expect(find.text('IN1001'), findsOneWidget);
    expect(find.text(en('inp_cancel')), findsOneWidget);

    await tester.pumpWidget(const SizedBox());
    final admin = await logInAs(tester, 'admin');
    // the Home tile opens the To do tab on its Input requests list (4 Dec 2026)
    await tester.ensureVisible(find.text(en('adm_more_inputs')));
    await tester.pumpAndSettle();
    await tester.tap(find.text(en('adm_more_inputs')));
    await tester.pumpAndSettle();
    expect(find.descendant(of: find.byType(AppBar), matching: find.text(en('adm_todo_title'))), findsOneWidget);
    expect(find.textContaining('+9779800000000'), findsOneWidget); // the admin sees whom to call
    await tester.tap(find.widgetWithText(FilledButton, en('inp_set_forwarded')));
    await tester.pumpAndSettle();
    expect(admin.lastBody, {'status': 'forwarded', 'note': null});
  });

  testWidgets('zone guide: area banner, plant now, crop page with the book row, calculator to a shop request', (
    tester,
  ) async {
    await phoneSize(tester);
    final backend = await logInAs(tester, 'farmer');
    await tester.tap(tabLabel(en('tab_guide')));
    await tester.pumpAndSettle();
    expect(find.textContaining(en('zone_mid_hills')), findsWidgets); // banner: advice for mid-hills
    expect(find.text(en('gz_plant_next', {'month': en('month_9')})), findsOneWidget);
    await tester.tap(find.text(en('guide_pick')));
    await tester.pumpAndSettle();
    expect(find.text(en('gz_count', {'n': 1})), findsOneWidget); // one tomato row for this area
    await tester.tap(find.text(en('guide_open')).first);
    await tester.pumpAndSettle();
    expect(find.text('रोमा'), findsOneWidget);
    expect(find.text(en('gz_source', {'source': 'Koshi diary', 'page': 164})), findsOneWidget);
    await tester.ensureVisible(find.text(en('gz_calc_btn')).first);
    await tester.pumpAndSettle();
    await tester.tap(find.text(en('gz_calc_btn')).first);
    await tester.pumpAndSettle();
    await tester.enterText(find.widgetWithText(TextField, en('calc_area')), '2');
    await tester.tap(find.widgetWithText(FilledButton, en('calc_btn')));
    await tester.pumpAndSettle();
    expect(backend.lastBody, {'area': 2.0, 'unit': 'ropani'});
    expect(find.text('3,000–4,000 kg'), findsOneWidget);
    await tester.ensureVisible(find.text(en('calc2_request')));
    await tester.pumpAndSettle();
    await tester.tap(find.text(en('calc2_request')));
    await tester.pumpAndSettle();
    expect(find.text(en('calc2_draft_ready')), findsOneWidget); // the list waits on the input-shop screen
    await tester.ensureVisible(find.text(en('inp_request_btn')));
    await tester.pumpAndSettle();
    await tester.tap(find.text(en('inp_request_btn')));
    await tester.pumpAndSettle();
    // The form is filled from the calculator: compost up to 4000 kg, urea 16 kg, ... and the seed in grams.
    Finder box(String text) => find.byWidgetPredicate((w) => w is TextField && w.controller?.text == text);
    expect(box(en('gz_compost')), findsOneWidget);
    expect(box('4000'), findsOneWidget);
    expect(box('16'), findsOneWidget);
  });

  testWidgets('zone guide: nothing shown before the admin publishes', (tester) async {
    await phoneSize(tester);
    final backend = await logInAs(tester, 'farmer');
    backend.published = false;
    await tester.tap(tabLabel(en('tab_guide')));
    await tester.pumpAndSettle();
    await tester.tap(find.text(en('guide_calc')));
    await tester.pumpAndSettle();
    expect(find.text(en('calc2_no_practice')), findsOneWidget);
  });

  testWidgets('diseases: crop page to the book list, one pest with its medicines; held medicine not shown', (
    tester,
  ) async {
    await phoneSize(tester);
    await logInAs(tester, 'farmer');
    openScreen(tester.element(find.byType(NavigationBar)), 'guide_detail', params: {'crop': 'tomato'});
    await tester.pumpAndSettle();
    await tester.ensureVisible(find.text(en('pb_open_btn')));
    await tester.pumpAndSettle();
    await tester.tap(find.text(en('pb_open_btn')));
    await tester.pumpAndSettle();
    expect(find.text(en('pb_count', {'n': 1})), findsOneWidget);
    expect(find.text('Tomato leaf miner (Tuta absoluta)'), findsOneWidget);
    await tester.tap(find.text(en('guide_open')).first);
    await tester.pumpAndSettle();
    expect(find.text(en('pb_cause')), findsOneWidget);
    expect(find.text('Larvae of the insect Tuta absoluta (Meyrick).'), findsOneWidget);
    await tester.scrollUntilVisible(find.text(en('pb_medicines_or')), 300);
    await tester.pumpAndSettle();
    expect(find.text('${en('pb_dose')}: ३ मिली प्रति १०लि. पानीमा राखी'), findsOneWidget); // exactly as printed
    expect(find.text(en('pb_dose_numbers', {'amount': '3', 'unit': 'ml', 'litres': '10'})), findsOneWidget);
    expect(find.text(en('pb_hazard_unlikely')), findsOneWidget);
    expect(find.text(en('pb_registered', {'pages': '30-31'})), findsOneWidget);
    expect(find.textContaining('Bacillus'), findsNothing); // the held Bt dose is for the admin only
  });

  testWidgets('scan: the crop starts on Tomato, so the tomato-only model answers (3 Dec 2026)', (tester) async {
    await phoneSize(tester);
    await logInAs(tester, 'farmer');
    openScreen(tester.element(find.byType(NavigationBar)), 'scan');
    await tester.pumpAndSettle();
    expect(find.text(en('scan_crop')), findsOneWidget);
    expect(find.text('Tomato'), findsOneWidget); // chosen at the start, not "I do not know"
    expect(find.text(en('scan_crop_unknown')), findsNothing);
    expect(find.text(en('scan_limit')), findsOneWidget); // the limitation notice shows before any photo
  });

  testWidgets('scan: only Tomato is offered, even when the server knows more crops (8 Dec 2026)', (tester) async {
    await phoneSize(tester);
    await logInAs(tester, 'farmer');
    openScreen(tester.element(find.byType(NavigationBar)), 'scan');
    await tester.pumpAndSettle();
    await tester.tap(find.text('Tomato'));
    await tester.pumpAndSettle();
    expect(find.text(en('scrop_brinjal')), findsNothing); // the pretend server reports brinjal and beans too
    expect(find.text(en('scan_crop_unknown')), findsNothing);
  });

  testWidgets('diseases: a farmer cannot open advice the admin has not published', (tester) async {
    await phoneSize(tester);
    final backend = await logInAs(tester, 'farmer');
    backend.problemPublished = false;
    openScreen(tester.element(find.byType(NavigationBar)), 'problem', params: {'id': 'tomato-T8'});
    await tester.pumpAndSettle();
    expect(find.text('This advice is not published yet.'), findsOneWidget); // drafts stay hidden from farmers
  });

  testWidgets('diseases: admin loads the book rows, sees the held medicine, cannot publish before checking', (
    tester,
  ) async {
    await phoneSize(tester);
    final backend = await logInAs(tester, 'admin');
    backend.problemPublished = false;
    backend.problemChecked = false;
    openScreen(tester.element(find.byType(NavigationBar)), 'guidance');
    await tester.pumpAndSettle();
    await tester.tap(find.text(en('gadm_tab_problems')));
    await tester.pumpAndSettle();
    expect(find.text(en('pb_adm_summary', {'n': 1, 'checked': 0, 'published': 0})), findsOneWidget);
    expect(find.textContaining('Bacillus thuringiensis'), findsOneWidget); // held, shown to the admin with the reason
    await tester.tap(find.text(en('pb_adm_load')));
    await tester.pumpAndSettle();
    expect(find.text(en('pb_adm_loaded', {'added': 8, 'unchanged': 0, 'changed': 0})), findsOneWidget);
    await tester.pump(const Duration(seconds: 6)); // let the message bar close so it does not cover the switches
    await tester.pumpAndSettle();
    final switches = find.byType(Switch);
    await tester.ensureVisible(switches.last);
    await tester.pumpAndSettle();
    await tester.tap(switches.last); // Published, while not checked yet
    await tester.pumpAndSettle();
    expect(find.text(en('pb_adm_needs_check')), findsOneWidget);
    expect(backend.problemPublished, isFalse);
    await tester.pump(const Duration(seconds: 6));
    await tester.pumpAndSettle();
    await tester.ensureVisible(switches.first);
    await tester.pumpAndSettle();
    await tester.tap(switches.first); // Checked
    await tester.pumpAndSettle();
    expect(backend.lastBody, {'published': false, 'verified': true});
    await tester.pump(const Duration(seconds: 6));
    await tester.pumpAndSettle();
    await tester.ensureVisible(find.byType(Switch).last); // the list loaded again after the change
    await tester.pumpAndSettle();
    await tester.tap(find.byType(Switch).last); // now Published
    await tester.pumpAndSettle();
    expect(backend.lastBody, {'published': true, 'verified': true});
    expect(find.text(en('pb_adm_summary', {'n': 1, 'checked': 1, 'published': 1})), findsOneWidget);
  });

  testWidgets('map: farmer sees buyer shops (no phone) and input shops (call, request inputs)', (tester) async {
    await phoneSize(tester);
    await logInAs(tester, 'farmer');
    expect(find.text(en('map_home_title')), findsOneWidget); // the home card
    expect(find.text(en('map_home_farmer', {'buyers': 1, 'inputs': 1, 'km': 30})), findsOneWidget);
    await tester.ensureVisible(find.text(en('map_open')));
    await tester.pumpAndSettle();
    await tester.tap(find.text(en('map_open')));
    await tester.pumpAndSettle();
    expect(find.text(en('map_title_farmer')), findsOneWidget);
    expect(find.text('${en('map_buyers')} (1)'), findsOneWidget); // layer switch with the count
    expect(find.text('${en('map_inputs')} (1)'), findsOneWidget);
    await tester.drag(find.text('${en('map_list')} (2)'), const Offset(0, -400)); // pull the list up
    await tester.pumpAndSettle();
    await tester.tap(find.widgetWithText(ListTile, 'Green Basket'));
    await tester.pumpAndSettle();
    expect(find.text(en('map_shop_no_phone')), findsOneWidget);
    expect(find.text(en('map_directions_about')), findsOneWidget);
    expect(find.textContaining('+977'), findsNothing); // never a buyer's phone
    await tester.tapAt(const Offset(200, 40)); // close the sheet
    await tester.pumpAndSettle();
    await tester.tap(find.widgetWithText(ListTile, 'Ilam Agrovet'));
    await tester.pumpAndSettle();
    expect(find.text(en('map_call', {'phone': '+9779800000099'})), findsOneWidget);
    expect(find.text(en('map_request')), findsOneWidget);
    expect(find.text(en('map_directions')), findsOneWidget);
  });

  testWidgets('map: buyer sees harvests near the shop, and is asked to set the shop place', (tester) async {
    await phoneSize(tester);
    final backend = await logInAs(tester, 'buyer');
    openScreen(tester.element(find.byType(NavigationBar)), 'map');
    await tester.pumpAndSettle();
    expect(backend.calls, contains('GET /api/map'));
    expect(find.text(en('map_title_buyer')), findsOneWidget);
    expect(find.text(en('map_no_shop')), findsOneWidget);
    expect(find.text('${en('map_buyers')} (1)'), findsNothing); // buyers do not see other buyers
    // The Jhapa button on the map loads Jhapa (Ilam and Jhapa only).
    await tester.tap(find.widgetWithText(ActionChip, en('dist_jhapa')));
    await tester.pumpAndSettle();
    expect(backend.lastMapQuery['latitude'], '26.55');
    expect(backend.lastMapQuery['radius_km'], '60');
    await tester.drag(find.text('${en('map_list')} (1)'), const Offset(0, -400));
    await tester.pumpAndSettle();
    await tester.tap(find.widgetWithText(ListTile, en('crop_tomato')));
    await tester.pumpAndSettle();
    expect(find.text(en('order_this')), findsOneWidget);
    expect(find.text(en('map_directions_about')), findsOneWidget); // the farmer did not share the exact place
  });

  testWidgets('place picker: search a place or use my location, then save it on My farm', (tester) async {
    await phoneSize(tester);
    final backend = await logInAs(tester, 'farmer');
    openScreen(tester.element(find.byType(NavigationBar)), 'my_farm');
    await tester.pumpAndSettle();
    expect(find.text('Upper field'), findsOneWidget);
    expect(find.text(en('farm_main')), findsOneWidget);
    await tester.tap(find.widgetWithText(OutlinedButton, en('farm_edit')));
    await tester.pumpAndSettle();
    await tester.tap(find.text(en('farm_pick_on_map')));
    await tester.pumpAndSettle();
    expect(find.text(en('pk_use')), findsOneWidget); // full screen picker
    await tester.enterText(find.widgetWithText(TextField, en('pk_search')), 'Suryodaya');
    await tester.testTextInput.receiveAction(TextInputAction.search);
    await tester.pumpAndSettle();
    expect(backend.calls, contains('GET /api/places/search'));
    await tester.tap(find.text('Suryodaya, Ilam, Koshi Province'));
    await tester.pumpAndSettle();
    expect(find.text(en('pk_chosen', {'lat': '26.92000', 'lon': '88.01000'})), findsOneWidget);
    // "My location": the browser on a plain-http link says why it cannot, then a working phone finds the place.
    locateDevice = () async => throw const LocateProblem('pk_loc_https');
    await tester.tap(find.widgetWithText(OutlinedButton, en('pk_my_location')));
    await tester.pumpAndSettle();
    expect(find.text(en('loc_https_title')), findsOneWidget); // a box that stays until closed (3 Dec 2026)
    expect(find.text(en('pk_loc_https')), findsOneWidget);
    await tester.tap(find.text(en('loc_not_now')));
    await tester.pumpAndSettle();
    expect(find.text(en('loc_https_title')), findsNothing);
    expect(find.text(en('pk_loc_https')), findsOneWidget); // still written in the picker
    // Location turned off on the phone: the box offers "Turn on location" (opens the phone's settings) and
    // waits; after turning it on, "Try again" finds the place.
    var settingsOpened = 0;
    final realOpen = openLocationSettings;
    openLocationSettings = () async {
      settingsOpened++;
      return true;
    };
    addTearDown(() => openLocationSettings = realOpen);
    locateDevice = () async => throw const LocateProblem('pk_loc_off');
    await tester.tap(find.widgetWithText(OutlinedButton, en('pk_my_location')));
    await tester.pumpAndSettle();
    expect(find.text(en('loc_help_title')), findsOneWidget);
    expect(find.text(en('pk_loc_off')), findsOneWidget);
    await tester.tap(find.text(en('loc_turn_on')));
    await tester.pumpAndSettle();
    expect(settingsOpened, 1);
    expect(find.text(en('loc_help_title')), findsOneWidget); // the box waits while the person is in Settings
    locateDevice = () async => (point: const LatLng(26.95, 87.9), accuracy: 12.0); // location now on
    await tester.tap(find.widgetWithText(OutlinedButton, en('retry')));
    await tester.pumpAndSettle();
    expect(find.text(en('loc_help_title')), findsNothing);
    expect(find.text(en('pk_loc_found', {'m': 12})), findsOneWidget);
    // Permission refused: "Allow location" asks again straight away (the phone shows its own question).
    var asked = 0;
    locateDevice = () async {
      asked++;
      if (asked == 1) throw const LocateProblem('pk_loc_denied');
      return (point: const LatLng(26.95, 87.9), accuracy: 12.0);
    };
    await tester.tap(find.widgetWithText(OutlinedButton, en('pk_my_location')));
    await tester.pumpAndSettle();
    await tester.tap(find.text(en('loc_allow')));
    await tester.pumpAndSettle();
    expect(asked, 2);
    expect(find.text(en('pk_loc_found', {'m': 12})), findsOneWidget);
    locateDevice = () async => (point: const LatLng(27.7172, 85.324), accuracy: 12.0); // Kathmandu
    await tester.tap(find.widgetWithText(OutlinedButton, en('pk_my_location')));
    await tester.pumpAndSettle();
    expect(find.text(en('pk_outside_me')), findsOneWidget); // only Ilam and Jhapa
    // Satellite is the default; the round button switches to the street map and back.
    expect(find.byTooltip(en('pk_streets')), findsOneWidget);
    await tester.tap(find.byTooltip(en('pk_streets')));
    await tester.pumpAndSettle();
    expect(find.byTooltip(en('pk_satellite')), findsOneWidget);
    expect(find.text(en('map_points_note')), findsOneWidget); // street map credit
    locateDevice = () async => (point: const LatLng(27.03958, 88.17746), accuracy: 12.0); // across the border in India
    await tester.tap(find.widgetWithText(OutlinedButton, en('pk_my_location')));
    await tester.pumpAndSettle();
    expect(find.text(en('pk_outside_me')), findsOneWidget);
    locateDevice = () async => (point: const LatLng(26.95, 87.9), accuracy: 12.0);
    addTearDown(() => locateDevice = () async => throw const LocateProblem('pk_loc_failed'));
    await tester.tap(find.widgetWithText(OutlinedButton, en('pk_my_location')));
    await tester.pumpAndSettle();
    expect(find.text(en('pk_loc_found', {'m': 12})), findsOneWidget);
    await tester.tap(find.text(en('pk_use')));
    await tester.pumpAndSettle();
    expect(find.text(en('farm_location_set', {'lat': '26.9500', 'lon': '87.9000'})), findsOneWidget);
    await tester.ensureVisible(find.text(en('farm_save')));
    await tester.pumpAndSettle();
    await tester.tap(find.text(en('farm_save')));
    await tester.pumpAndSettle();
    expect(backend.lastBody!['latitude'], 26.95);
    expect(backend.lastBody!['longitude'], 87.9);
    expect(backend.lastBody!['district'], 'Ilam'); // worked out from the place on the map
    expect(backend.calls, contains('PUT /api/me/farms/f1'));
  });

  testWidgets('my farms: add a second farm, make it main, remove a place, delete a farm', (tester) async {
    await phoneSize(tester);
    final backend = await logInAs(tester, 'farmer');
    openScreen(tester.element(find.byType(NavigationBar)), 'my_farm');
    await tester.pumpAndSettle();
    // add a farm with a name, no place
    await tester.tap(find.widgetWithText(FilledButton, en('farm_add')));
    await tester.pumpAndSettle();
    expect(find.text(en('farm_new_title')), findsOneWidget);
    await tester.enterText(find.widgetWithText(TextField, en('farm_name')), 'Kanyam tea plot');
    await tester.ensureVisible(find.text(en('farm_save')));
    await tester.pumpAndSettle();
    await tester.tap(find.text(en('farm_save')));
    await tester.pumpAndSettle();
    expect(backend.calls, contains('POST /api/me/farms'));
    expect(backend.lastBody!['name'], 'Kanyam tea plot');
    expect(find.text('Kanyam tea plot'), findsOneWidget); // back on the list
    // make it the main farm
    await tester.tap(find.widgetWithText(OutlinedButton, en('farm_make_main')));
    await tester.pumpAndSettle();
    expect(backend.calls, contains('POST /api/me/farms/f2/main'));
    // remove the place of the first farm
    await tester.tap(find.widgetWithText(OutlinedButton, en('farm_edit')).first);
    await tester.pumpAndSettle();
    await tester.tap(find.text(en('pk_clear')));
    await tester.pumpAndSettle();
    expect(find.text(en('farm_no_place')), findsOneWidget);
    await tester.ensureVisible(find.text(en('farm_save')));
    await tester.pumpAndSettle();
    await tester.tap(find.text(en('farm_save')));
    await tester.pumpAndSettle();
    expect(backend.lastBody!['latitude'], isNull);
    expect(backend.lastBody!['longitude'], isNull);
    // delete the second farm after confirming
    await tester.ensureVisible(find.widgetWithText(TextButton, en('farm_delete')).last);
    await tester.pumpAndSettle();
    await tester.tap(find.widgetWithText(TextButton, en('farm_delete')).last);
    await tester.pumpAndSettle();
    expect(find.text(en('farm_delete_title')), findsWidgets); // the dialog's title and its button
    await tester.tap(find.descendant(of: find.byType(AlertDialog), matching: find.byType(FilledButton)));
    await tester.pumpAndSettle();
    expect(backend.calls, contains('DELETE /api/me/farms/f2'));
    expect(find.text('Kanyam tea plot'), findsNothing);
  });

  testWidgets('buyer and admin can read the crop guide and the input shops (no input requests)', (tester) async {
    await phoneSize(tester);
    await logInAs(tester, 'buyer');
    await tester.ensureVisible(find.text(en('guide_pick')));
    await tester.pumpAndSettle();
    await tester.tap(find.text(en('guide_pick')));
    await tester.pumpAndSettle();
    expect(find.text(en('guide_open')), findsWidgets); // the crop list
    await tester.tap(find.text(en('guide_open')).first);
    await tester.pumpAndSettle();
    expect(find.text('रोमा'), findsOneWidget); // the book row
    expect(find.text(en('gz_report_btn')), findsNothing); // reporting a crop problem is for farmers
    openScreen(tester.element(find.byType(NavigationBar)), 'input_shops');
    await tester.pumpAndSettle();
    expect(find.text('Ilam Agrovet'), findsOneWidget);
    expect(find.text(en('inp_request_btn')), findsNothing); // only farmers ask shops for inputs

    await tester.pumpWidget(const SizedBox());
    await logInAs(tester, 'admin');
    await tester.tap(tabLabel(en('tab_more')));
    await tester.pumpAndSettle();
    expect(find.text(en('adm_more_view_guide')), findsOneWidget);
    expect(find.text(en('adm_more_view_shops')), findsOneWidget);
    await tester.tap(find.text(en('adm_more_view_shops')));
    await tester.pumpAndSettle();
    expect(find.text('Ilam Agrovet'), findsOneWidget);
  });

  testWidgets('admin: "check and publish all" waits for the tick that the rows were compared with the book', (
    tester,
  ) async {
    await phoneSize(tester);
    final backend = await logInAs(tester, 'admin');
    backend.rowsPublished = false;
    await tester.tap(tabLabel(en('tab_more')));
    await tester.pumpAndSettle();
    await tester.tap(find.text(en('adm_more_guidance')));
    await tester.pumpAndSettle();
    await tester.tap(find.text(en('gadm_publish_all')));
    await tester.pumpAndSettle();
    final publish = find.descendant(
      of: find.byType(AlertDialog),
      matching: find.widgetWithText(FilledButton, en('gadm_publish_all')),
    );
    expect(tester.widget<FilledButton>(publish).onPressed, isNull); // not until ticked
    await tester.tap(find.text(en('gadm_publish_all_confirm')));
    await tester.pumpAndSettle();
    await tester.tap(publish);
    await tester.pumpAndSettle();
    expect(backend.lastBody, {'i_checked_against_the_book': true});
    expect(find.text(en('gadm_publish_all_done', {'n': 1})), findsOneWidget);
  });

  testWidgets('buyer (shop owner): today\'s prices on Home open the full price screen', (tester) async {
    await phoneSize(tester);
    final backend = await logInAs(tester, 'buyer');
    expect(find.text(en('hero_prices')), findsOneWidget);
    expect(backend.calls, contains('GET /api/prices/dashboard'));
    // "Market prices" once: the button beside today's prices (the shortcut tile repeated it; it made way for
    // "Near my shop" on 4 Dec 2026). It shows on a phone without scrolling: above the bottom menu.
    expect(find.text(en('tile_prices')), findsOneWidget);
    expect(find.text(en('tile_near_shop')), findsOneWidget);
    final menuTop = tester.getRect(find.byType(NavigationBar)).top;
    expect(tester.getRect(find.text(en('tile_prices'))).bottom, lessThan(menuTop));
    await tester.tap(find.text(en('tile_prices')));
    await tester.pumpAndSettle();
    expect(find.text(en('pd_summary_title')), findsOneWidget);
    expect(find.text(en('prices_note')), findsOneWidget); // wholesale, not farm-gate
  });

  // shop owners have 4 tabs since 4 Dec 2026, farmers and admins 5
  for (final (role, lastTab, last) in [('farmer', 'profile', 4), ('buyer', 'profile', 3), ('admin', 'more', 4)]) {
    testWidgets('the Krishak Sathi logo opens Home from any tab and screen ($role)', (tester) async {
      await phoneSize(tester);
      await logInAs(tester, role);
      int tab() => tester.widget<NavigationBar>(find.byType(NavigationBar)).selectedIndex;
      await tester.tap(tabLabel(en('tab_$lastTab')));
      await tester.pumpAndSettle();
      expect(tab(), last);
      await tester.tap(find.byKey(const ValueKey('home-logo')));
      await tester.pumpAndSettle();
      expect(tab(), 0);
      // A screen opened from Home (the price screen) has the logo too, and it leads back to Home.
      openScreen(tester.element(find.byType(NavigationBar)), 'prices');
      await tester.pumpAndSettle();
      expect(find.text(en('pd_summary_title')), findsOneWidget);
      await tester.tap(find.byKey(const ValueKey('home-logo')));
      await tester.pumpAndSettle();
      expect(tab(), 0);
      expect(find.text(en('pd_summary_title')), findsNothing);
    });
  }

  testWidgets('buyer: browse and order a listing, see the handover code', (tester) async {
    await phoneSize(tester);
    final backend = await logInAs(tester, 'buyer');
    for (final tab in ['home', 'browse', 'orders', 'profile']) {
      expect(tabLabel(en('tab_$tab')), findsOneWidget, reason: tab);
    }
    expect(tabLabel(en('tab_pay')), findsNothing); // Payment history opens from Orders (4 Dec 2026)
    await tester.tap(tabLabel(en('tab_browse')));
    await tester.pumpAndSettle();
    await tester.tap(find.text(en('order_this')));
    await tester.pumpAndSettle();
    await tester.tap(find.widgetWithText(FilledButton, en('order_review')));
    await tester.pumpAndSettle();
    expect(find.text(en('order_confirm_title')), findsOneWidget);
    await tester.tap(find.widgetWithText(FilledButton, en('order_send')));
    await tester.pumpAndSettle();
    expect(backend.calls, contains('POST /api/orders'));

    await tester.tap(tabLabel(en('tab_orders')));
    await tester.pumpAndSettle();
    expect(find.text('179067'), findsOneWidget); // handover code of the accepted order
  });

  testWidgets('admin: tabs, users with a reasoned suspend, order monitor', (tester) async {
    await phoneSize(tester);
    final backend = await logInAs(tester, 'admin');
    for (final tab in ['home', 'todo', 'users', 'prices', 'more']) {
      expect(tabLabel(en('tab_$tab')), findsOneWidget, reason: tab);
    }
    await tester.tap(tabLabel(en('tab_users')));
    await tester.pumpAndSettle();
    await tester.tap(find.widgetWithText(OutlinedButton, en('admin_suspend')));
    await tester.pumpAndSettle();
    await tester.tap(find.widgetWithText(FilledButton, en('admin_suspend'))); // empty reason
    await tester.pumpAndSettle();
    expect(find.text(en('admin_reason_needed')), findsOneWidget);
    await tester.enterText(find.byType(TextField).last, 'Test reason');
    await tester.tap(find.widgetWithText(FilledButton, en('admin_suspend')));
    await tester.pumpAndSettle();
    expect(backend.calls, contains('POST /api/admin/users/b1/status'));

    await tester.tap(tabLabel(en('tab_todo')));
    await tester.pumpAndSettle();
    expect(find.text(en('admin_no_orders')), findsOneWidget); // To do opens on the orders needing attention
  });

  testWidgets('changing the language keeps the open screen', (tester) async {
    await phoneSize(tester);
    await logInAs(tester, 'farmer');
    await tester.tap(tabLabel(en('tab_profile')));
    await tester.pumpAndSettle();
    await tester.tap(find.text('नेपाली'));
    await tester.pumpAndSettle();
    expect(find.text('प्रोफाइल'), findsWidgets); // still on Profile, now in Nepali
    expect(find.text('इमेल'), findsOneWidget);
  });

  testWidgets('responsive: a side rail on a wide screen, a bottom bar on a phone', (tester) async {
    tester.view.physicalSize = const Size(1300, 900);
    tester.view.devicePixelRatio = 1.0;
    addTearDown(tester.view.reset);
    await logInAs(tester, 'farmer');
    expect(find.byType(NavigationRail), findsOneWidget);
    expect(find.byType(NavigationBar), findsNothing);

    tester.view.physicalSize = const Size(400, 860);
    await tester.pumpAndSettle();
    expect(find.byType(NavigationBar), findsOneWidget);
    expect(find.byType(NavigationRail), findsNothing);
  });

  // ---------------------------------------------------------------- 3 Dec 2026 (Proposed): bargaining, trust, complaints
  testWidgets('buyer: make an offer from a listing; Kalimati shown as a reference only; too-low price refused', (
    tester,
  ) async {
    await phoneSize(tester);
    final backend = await logInAs(tester, 'buyer');
    await tester.tap(tabLabel(en('tab_browse')));
    await tester.pumpAndSettle();
    expect(find.text(en('stars_line', {'avg': '4.5', 'n': 12})), findsOneWidget); // the farmer's stars on the card
    await tester.tap(find.text(en('offer_make')));
    await tester.pumpAndSettle();
    expect(find.text(en('offer_listed', {'price': 'Rs 60', 'unit': 'kg'})), findsOneWidget);
    expect(find.text(en('kal_ref_title')), findsOneWidget);
    expect(find.text(en('kal_ref_note', {'date': '2083-08-05'})), findsOneWidget); // "NOT the farm-gate price"
    await tester.enterText(find.widgetWithText(TextField, en('offer_price', {'unit': 'kg'})), '20');
    await tester.ensureVisible(find.text(en('offer_send')));
    await tester.tap(find.text(en('offer_send')));
    await tester.pumpAndSettle();
    expect(find.text(en('offer_bad_price', {'low': 'Rs 30', 'high': 'Rs 59.99'})), findsOneWidget);
    expect(backend.calls, isNot(contains('POST /api/offers')));
    await tester.enterText(find.widgetWithText(TextField, en('offer_price', {'unit': 'kg'})), '50');
    await tester.enterText(find.widgetWithText(TextField, en('offer_note')), 'I can collect today');
    await tester.ensureVisible(find.text(en('offer_send')));
    await tester.tap(find.text(en('offer_send')));
    await tester.pumpAndSettle();
    expect(backend.calls, contains('POST /api/offers'));
    expect(backend.lastBody, {'listing_id': 'l1', 'quantity': 10.0, 'price': 50.0, 'note': 'I can collect today'});
    expect(find.text(en('offer_sent', {'code': 'OF1002'})), findsOneWidget);
  });

  testWidgets('farmer: price offers from Home; counter must be between the prices; accept makes an order', (
    tester,
  ) async {
    await phoneSize(tester);
    final backend = await logInAs(tester, 'farmer');
    // Orders is opened first, so its list was loaded before the price was agreed (the browser case, 3 Dec 2026).
    await tester.tap(tabLabel(en('tab_orders')));
    await tester.pumpAndSettle();
    await tester.tap(tabLabel(en('tab_home')));
    await tester.pumpAndSettle();
    await tester.ensureVisible(find.text(en('tile_offers')));
    await tester.pumpAndSettle();
    await tester.tap(find.text(en('tile_offers')));
    await tester.pumpAndSettle();
    expect(find.textContaining('OF1001'), findsOneWidget);
    expect(
      find.textContaining(
        en('offer_move', {'who': 'Green Basket', 'role': en('hist_role_buyer'), 'price': 'Rs 45', 'unit': 'kg'}),
        findRichText: true,
      ),
      findsOneWidget,
    );
    await tester.tap(find.text(en('offer_counter')));
    await tester.pumpAndSettle();
    await tester.enterText(find.widgetWithText(TextField, en('offer_price', {'unit': 'kg'})), '65');
    await tester.ensureVisible(find.text(en('offer_send')));
    await tester.tap(find.text(en('offer_send')));
    await tester.pumpAndSettle();
    expect(find.text(en('offer_bad_price', {'low': 'Rs 45.01', 'high': 'Rs 59.99'})), findsOneWidget);
    await tester.enterText(find.widgetWithText(TextField, en('offer_price', {'unit': 'kg'})), '55');
    await tester.tap(find.text(en('offer_send')));
    await tester.pumpAndSettle();
    expect(backend.calls, contains('POST /api/offers/of1/counter'));
    expect(backend.lastBody!['price'], 55.0);

    await tester.tap(find.text(en('offer_accept', {'price': 'Rs 45'})));
    await tester.pumpAndSettle();
    expect(
      find.text(en('offer_accept_body', {'qty': '10', 'unit': 'kg', 'price': 'Rs 45', 'total': 'Rs 450'})),
      findsOneWidget,
    );
    final before = backend.calls.length;
    await tester.tap(find.widgetWithText(FilledButton, en('offer_accept_yes')));
    await tester.pumpAndSettle();
    expect(backend.calls, contains('POST /api/offers/of1/accept'));
    expect(find.text(en('offer_agreed', {'code': 'KS1050'})), findsOneWidget);
    // the Orders page underneath loads again, so the new order is there when the farmer goes back
    expect(backend.calls.skip(before).where((c) => c.startsWith('GET /api/orders')), isNotEmpty);
  });

  testWidgets('buyer: rate the farmer after the order completes, and report the farmer with a reason', (tester) async {
    await phoneSize(tester);
    final backend = await logInAs(tester, 'buyer');
    backend.orderStatus = 'completed';
    await tester.tap(tabLabel(en('tab_orders')));
    await tester.pumpAndSettle();
    await tester.ensureVisible(find.text(en('rate_farmer_title')));
    await tester.pumpAndSettle();
    await tester.tap(find.text(en('rate_farmer_title')));
    await tester.pumpAndSettle();
    await tester.tap(find.text(en('rate_btn')));
    await tester.pumpAndSettle();
    expect(backend.calls, contains('POST /api/orders/o1/rating'));
    expect(find.text(en('rate_farmer_done')), findsOneWidget);
    await tester.pump(const Duration(seconds: 5)); // let the "already rated" message from the pretend backend fade
    await tester.pumpAndSettle();

    final report = find.text(en('report_person', {'name': 'Sita Rai'}));
    await tester.ensureVisible(report);
    await tester.pumpAndSettle();
    await tester.tap(report);
    await tester.pumpAndSettle();
    expect(find.text(en('reason_did_not_pay')), findsNothing); // a buyer reporting a farmer gets the farmer reasons
    await tester.tap(find.text(en('reason_other')));
    await tester.pumpAndSettle();
    await tester.tap(find.text(en('report_send')));
    await tester.pumpAndSettle();
    expect(backend.calls, isNot(contains('POST /api/complaints'))); // 'Other' needs a note
    await tester.tap(find.text(en('reason_not_as_shown')));
    await tester.enterText(find.widgetWithText(TextField, en('report_note')), 'Half the tomatoes were soft');
    await tester.tap(find.text(en('report_send')));
    await tester.pumpAndSettle();
    expect(backend.calls, contains('POST /api/complaints'));
    expect(backend.lastBody, {
      'target_type': 'user',
      'target_id': 'f1',
      'reason': 'not_as_shown',
      'note': 'Half the tomatoes were soft',
      'order_id': 'o1',
    });
    expect(find.text(en('report_sent', {'code': 'CP1002'})), findsOneWidget);
  });

  testWidgets('listing photos say when they were added; offers and warnings show in Updates', (tester) async {
    await phoneSize(tester);
    final backend = await pumpApp(tester, {'language': 'en'}, role: 'buyer');
    backend.listingPhotos = true;
    backend.updates = [
      {
        'kind': 'offer_counter',
        'at': now,
        'order_id': 'of1',
        'order_code': 'OF1001',
        'crop': 'tomato',
        'other_name': 'Sita Rai',
        'by_role': 'farmer',
        'note': null,
        'amount': 55,
        'unit': 'kg',
      },
      {
        'kind': 'warning',
        'at': now,
        'order_id': 'c1',
        'order_code': 'CP1001',
        'crop': '',
        'other_name': 'Krishak Sathi',
        'by_role': 'admin',
        'note': 'Please pay on time.',
        'amount': null,
      },
      {
        'kind': 'message',
        'at': now,
        'order_id': 'o1',
        'order_code': 'KS1043',
        'crop': 'tomato',
        'other_name': 'Ram Thapa',
        'by_role': 'farmer',
        'note': null,
        'amount': null,
        'quick': 'call_me',
      },
      {
        'kind': 'call_missed',
        'at': now,
        'order_id': 'o1',
        'order_code': 'KS1043',
        'crop': 'tomato',
        'other_name': 'Ram Thapa',
        'by_role': 'farmer',
        'note': null,
        'amount': null,
      },
    ];
    await tester.enterText(find.widgetWithText(TextFormField, en('phone_or_email')), '9800000000');
    await tester.enterText(find.widgetWithText(TextFormField, en('password')), 'right-password');
    await tester.tap(find.widgetWithText(FilledButton, en('login')));
    await tester.pumpAndSettle();
    await tester.enterText(find.byType(TextField), '123456');
    await tester.tap(find.widgetWithText(FilledButton, en('sec_verify')));
    await tester.pumpAndSettle();
    await tester.tap(tabLabel(en('tab_browse')));
    await tester.pumpAndSettle();
    expect(
      find.text(
        en('photo_added', {
          'when': en('ago_days', {'n': 2}),
        }),
      ),
      findsOneWidget,
    );
    expect(find.text(en('photo_of', {'i': 1, 'n': 2})), findsOneWidget);
    await tester.drag(
      find.descendant(of: find.byType(ListingPhotos), matching: find.byType(PageView)),
      const Offset(-400, 0),
    );
    await tester.pumpAndSettle();
    expect(find.text(en('photo_added', {'when': en('ago_today')})), findsOneWidget);
    expect(find.byTooltip(en('photo_next')), findsNothing); // last photo: no "next" arrow
    await tester.tap(find.byTooltip(en('photo_prev'))); // arrows work with a mouse too (3 Dec 2026)
    await tester.pumpAndSettle();
    expect(find.text(en('photo_of', {'i': 1, 'n': 2})), findsOneWidget);

    await tester.tap(tabLabel(en('tab_home')));
    await tester.pumpAndSettle();
    await tester.tap(find.byIcon(Icons.notifications_none_rounded));
    await tester.pumpAndSettle();
    expect(
      find.text(
        en('upd_offer_counter', {'who': 'Sita Rai', 'amount': '55', 'unit': 'kg', 'code': 'OF1001', 'crop': 'Tomato'}),
      ),
      findsOneWidget,
    );
    expect(find.text(en('upd_warning', {'code': 'CP1001'})), findsOneWidget);
    expect(find.text('Please pay on time.'), findsOneWidget);
    // A ready-made message shows in the reader's language, with a button to the messages (3 Dec 2026)
    expect(find.text(en('upd_message', {'who': 'Ram Thapa', 'code': 'KS1043', 'crop': 'Tomato'})), findsOneWidget);
    expect(find.text(en('msg_q_call_me')), findsOneWidget);
    // A call in the app nobody picked up, with "Call back in the app" (3-4 Dec 2026)
    expect(find.text(en('upd_call_missed', {'who': 'Ram Thapa', 'code': 'KS1043', 'crop': 'Tomato'})), findsOneWidget);
    expect(find.text(en('call_back_btn')), findsOneWidget);
    await tester.ensureVisible(find.text(en('upd_open_messages')));
    await tester.pumpAndSettle(); // the phone-notifications card above makes the list longer (4 Dec 2026)
    await tester.tap(find.text(en('upd_open_messages')));
    await tester.pumpAndSettle();
    expect(find.text(en('msg_title', {'who': 'Ram Thapa'})), findsOneWidget);
    expect(backend.calls, contains('GET /api/orders/o1/messages'));
  });

  testWidgets('admin: complaints list; warning needs a reason and is sent', (tester) async {
    await phoneSize(tester);
    final backend = await logInAs(tester, 'admin');
    await openTodo(tester, 'complaints');
    expect(find.text('CP1001 · ${en('reason_did_not_pay')}'), findsOneWidget);
    expect(find.text(en('cmp_count', {'n': 2})), findsOneWidget);
    expect(find.text(en('cmp_pause')), findsNothing); // only for a listing
    // below the Messages button: bring it to the middle of the screen, clear of the bottom bar
    await Scrollable.ensureVisible(tester.element(find.widgetWithText(FilledButton, en('cmp_warn'))), alignment: 0.5);
    await tester.pumpAndSettle();
    await tester.tap(find.widgetWithText(FilledButton, en('cmp_warn')));
    await tester.pumpAndSettle();
    await tester.tap(find.widgetWithText(FilledButton, en('cmp_warn')).last); // empty reason
    await tester.pumpAndSettle();
    expect(find.text(en('admin_reason_needed')), findsOneWidget);
    await tester.enterText(find.byType(TextField).last, 'Pay within a week');
    await tester.tap(find.widgetWithText(FilledButton, en('cmp_warn')).last);
    await tester.pumpAndSettle();
    expect(backend.calls, contains('POST /api/admin/complaints/c1/action'));
    expect(backend.lastBody, {'action': 'warn', 'reason': 'Pay within a week'});
  });

  testWidgets('admin: reads the messages of a reported order only, read-only and logged', (tester) async {
    await phoneSize(tester);
    final backend = await logInAs(tester, 'admin');
    await openTodo(tester, 'complaints');
    await tester.tap(find.text(en('msg_admin_btn')));
    await tester.pumpAndSettle();
    expect(backend.calls, contains('GET /api/orders/o1/messages'));
    expect(find.text(en('msg_admin_note')), findsOneWidget);
    expect(find.text(en('msg_q_ready')), findsOneWidget);
    expect(find.byKey(const ValueKey('msg-text')), findsNothing); // the admin never writes
    expect(find.byType(ActionChip), findsNothing);
  });

  testWidgets('buyer: messages on an accepted order: tap a ready-made one (no typing), or type a short one', (
    tester,
  ) async {
    await phoneSize(tester);
    final backend = await logInAs(tester, 'buyer');
    await tester.tap(tabLabel(en('tab_orders')));
    await tester.pumpAndSettle();
    await tester.ensureVisible(find.text(en('msg_btn')));
    await tester.tap(find.text(en('msg_btn')));
    await tester.pumpAndSettle();
    expect(find.text(en('msg_privacy')), findsOneWidget);
    expect(find.text(en('msg_q_ready')), findsOneWidget); // the farmer's ready-made message, in my language
    expect(find.byKey(const ValueKey('quick-ready')), findsNothing); // a farmer-only message
    await tester.tap(find.byKey(const ValueKey('quick-coming_now')));
    await tester.pumpAndSettle();
    expect(backend.calls, contains('POST /api/orders/o1/messages'));
    expect(backend.lastBody, {'quick': 'coming_now'});
    expect(find.textContaining(en('msg_you')), findsOneWidget);

    await tester.tap(find.byKey(const ValueKey('msg-send'))); // empty box: nothing is sent
    await tester.pumpAndSettle();
    expect(backend.calls.where((c) => c == 'POST /api/orders/o1/messages').length, 1);
    await tester.enterText(find.byKey(const ValueKey('msg-text')), '  At 10 am, near the bus park  ');
    await tester.tap(find.byKey(const ValueKey('msg-send')));
    await tester.pumpAndSettle();
    expect(backend.lastBody, {'text': 'At 10 am, near the bus park'});
    expect(find.text('At 10 am, near the bus park'), findsOneWidget);
    expect(backend.orderMessages.map((m) => m['mine']), [false, true, true]); // the list scrolled to the newest
  });

  testWidgets('buyer: call the farmer inside the app; the farmer picks up; mute, then end (3-4 Dec 2026)', (
    tester,
  ) async {
    await phoneSize(tester);
    final backend = await logInAs(tester, 'buyer');
    await tester.tap(tabLabel(en('tab_orders')));
    await tester.pumpAndSettle();
    await tester.ensureVisible(find.text(en('call_app_btn')));
    await tester.tap(find.text(en('call_app_btn')));
    await tester.pumpAndSettle();
    expect(backend.calls, contains('POST /api/orders/o1/calls'));
    expect(backend.lastBody, {'sdp': 'v=0 my-offer'});
    expect(find.text(en('call_calling')), findsOneWidget);
    expect(find.descendant(of: find.byType(CallLayer), matching: find.text('Sita Rai')), findsWidgets); // the farmer

    backend.callStatus = 'answered'; // the farmer picks up
    await tester.pump(CallController.pollCall);
    await tester.pump();
    expect(FakeCallMedia.last!.accepted, 'v=0 their-answer');
    expect(find.text('00:00'), findsOneWidget); // connected: the clock runs
    await tester.pump(const Duration(seconds: 3));
    expect(find.text('00:03'), findsOneWidget);
    await tester.tap(find.byKey(const ValueKey('call-mute')));
    await tester.pump();
    expect(FakeCallMedia.last!.muted, isTrue);
    expect(find.text(en('call_unmute')), findsOneWidget);
    await tester.tap(find.byKey(const ValueKey('call-end')));
    await tester.pump();
    await tester.pump();
    expect(backend.calls, contains('POST /api/calls/k1/end'));
    expect(find.text(en('call_ended')), findsOneWidget);
    expect(FakeCallMedia.last!.closed, isTrue);
    await tester.pump(CallController.showEndedFor);
    await tester.pumpAndSettle();
    expect(find.byKey(const ValueKey('call-status')), findsNothing); // the call screen has closed
  });

  testWidgets('farmer: a call rings while the app is open; answer; the other side hangs up', (tester) async {
    await phoneSize(tester);
    final backend = await logInAs(tester, 'farmer');
    backend.iAmCaller = false;
    backend.callStatus = 'ringing';
    backend.ringing = backend.callOut();
    await tester.pump(CallController.pollIncoming);
    await tester.pump();
    expect(find.text(en('call_incoming')), findsOneWidget);
    expect(find.text('Ram Thapa'), findsOneWidget);
    await tester.tap(find.byKey(const ValueKey('call-answer')));
    await tester.pump();
    await tester.pump();
    expect(FakeCallMedia.last!.offerSeen, 'v=0 their-offer');
    expect(backend.calls, contains('POST /api/calls/k1/answer'));
    expect(backend.lastBody, {'sdp': 'v=0 my-answer'});
    expect(find.text('00:00'), findsOneWidget);

    backend.callStatus = 'ended'; // the buyer hangs up
    await tester.pump(CallController.pollCall);
    await tester.pump();
    expect(find.text(en('call_ended')), findsOneWidget);
    await tester.pump(CallController.showEndedFor);
    await tester.pumpAndSettle();
    expect(find.byKey(const ValueKey('call-status')), findsNothing);
  });

  // ---------------------------------------------------------------- 4 Dec 2026 (Proposed): several shops per buyer
  testWidgets('shops: a buyer adds two shops, changes one, makes it the main shop and removes the other (4 Dec 2026)', (
    tester,
  ) async {
    await phoneSize(tester);
    final backend = await logInAs(tester, 'buyer');
    await tester.tap(tabLabel(en('tab_profile')));
    await tester.pumpAndSettle();
    await tester.ensureVisible(find.byKey(const ValueKey('profile-my-shops')));
    await tester.pumpAndSettle();
    await tester.tap(find.byKey(const ValueKey('profile-my-shops')));
    await tester.pumpAndSettle();
    expect(find.byType(MyShopsScreen), findsOneWidget); // its own page since 4 Dec 2026
    expect(find.text(en('myshops_none')), findsOneWidget);

    Future<void> addShop(String name) async {
      await tester.ensureVisible(find.byKey(const ValueKey('shop-add')));
      await tester.pumpAndSettle();
      await tester.tap(find.byKey(const ValueKey('shop-add')));
      await tester.pumpAndSettle();
      expect(find.byType(ShopEditScreen), findsOneWidget);
      await tester.enterText(find.widgetWithText(TextField, en('shop_name')), name);
      await tester.ensureVisible(find.byKey(const ValueKey('shop-save')));
      await tester.pumpAndSettle();
      await tester.tap(find.byKey(const ValueKey('shop-save')));
      await tester.pumpAndSettle();
    }

    await addShop('Sita Fresh');
    expect(backend.calls, contains('POST /api/me/shops'));
    expect(backend.lastBody!['shop_name'], 'Sita Fresh');
    expect(backend.lastBody!['district'], 'Ilam'); // the district choice starts at Ilam (pilot area only)
    expect(find.text('Sita Fresh'), findsOneWidget); // back on My shops, in the list
    expect(find.text(en('shop_main')), findsOneWidget); // the first shop is the main one
    expect(find.text(en('myshops_none')), findsNothing);

    await addShop('Birtamod stall');
    expect(find.text('Birtamod stall'), findsOneWidget);
    expect(find.text(en('shop_main')), findsOneWidget); // still one main shop

    // change the second shop's name
    await tester.ensureVisible(find.byKey(const ValueKey('shop-edit-sh2')));
    await tester.pumpAndSettle();
    await tester.tap(find.byKey(const ValueKey('shop-edit-sh2')));
    await tester.pumpAndSettle();
    expect(find.text(en('shop_change_title')), findsOneWidget);
    await tester.enterText(find.widgetWithText(TextField, en('shop_name')), 'Birtamod stall (bus park)');
    await tester.ensureVisible(find.byKey(const ValueKey('shop-save')));
    await tester.pumpAndSettle();
    await tester.tap(find.byKey(const ValueKey('shop-save')));
    await tester.pumpAndSettle();
    expect(backend.calls, contains('PUT /api/me/shops/sh2'));
    expect(find.text('Birtamod stall (bus park)'), findsOneWidget);

    // make it the main shop: it moves to the top with the badge
    await tester.ensureVisible(find.byKey(const ValueKey('shop-main-sh2')));
    await tester.pumpAndSettle();
    await tester.tap(find.byKey(const ValueKey('shop-main-sh2')));
    await tester.pumpAndSettle();
    expect(backend.calls, contains('POST /api/me/shops/sh2/main'));
    expect(backend.mainShop!['id'], 'sh2');
    expect(find.byKey(const ValueKey('shop-main-sh2')), findsNothing);
    expect(find.byKey(const ValueKey('shop-main-sh1')), findsOneWidget);
    expect(
      tester.getTopLeft(find.byKey(const ValueKey('shop-sh2'))).dy,
      lessThan(tester.getTopLeft(find.byKey(const ValueKey('shop-sh1'))).dy),
    );

    // remove the first shop: asked first; "Cancel" keeps it
    await tester.ensureVisible(find.byKey(const ValueKey('shop-remove-sh1')));
    await tester.pumpAndSettle();
    await tester.tap(find.byKey(const ValueKey('shop-remove-sh1')));
    await tester.pumpAndSettle();
    expect(find.text(en('shop_remove_title')), findsOneWidget);
    await tester.tap(find.widgetWithText(FilledButton, en('shop_remove')));
    await tester.pumpAndSettle();
    expect(backend.calls, contains('DELETE /api/me/shops/sh1'));
    expect(find.text('Sita Fresh'), findsNothing);
    expect(find.text('Birtamod stall (bus park)'), findsOneWidget);
    expect(backend.shops, hasLength(1));
  });

  testWidgets('shops: Near me searches around the main shop, or another shop the buyer picks (4 Dec 2026)', (
    tester,
  ) async {
    await phoneSize(tester);
    final backend = await logInAs(tester, 'buyer');
    backend.shops.addAll([
      {
        'id': 'sh1',
        'shop_name': 'Sita Fresh',
        'district': 'Ilam',
        'latitude': 26.91,
        'longitude': 87.93,
        'is_main': true,
      },
      {
        'id': 'sh2',
        'shop_name': 'Birtamod stall',
        'district': 'Jhapa',
        'latitude': 26.644,
        'longitude': 87.989,
        'is_main': false,
      },
      {'id': 'sh3', 'shop_name': 'No place yet', 'district': 'Ilam', 'is_main': false},
    ]);
    await tester.tap(tabLabel(en('tab_browse')));
    await tester.pumpAndSettle();
    await tester.tap(find.text(en('tab_near_me')));
    await tester.pumpAndSettle();
    expect(backend.lastNearbyQuery['latitude'], '26.91'); // the main shop
    expect(find.byKey(const ValueKey('nearby-shop')), findsOneWidget);
    await tester.tap(find.byKey(const ValueKey('nearby-shop')));
    await tester.pumpAndSettle();
    expect(find.text('No place yet'), findsNothing); // a shop without a location cannot be searched around
    await tester.tap(find.text('Birtamod stall').last);
    await tester.pumpAndSettle();
    expect(backend.lastNearbyQuery['latitude'], '26.644');
    expect(backend.lastNearbyQuery['longitude'], '87.989');
  });

  testWidgets(
    'calls: Loudspeaker, "tap to hear" when the browser blocks the voice, minimize (button or swipe down) to use the app, open again, end from the bar (4 Dec 2026)',
    (tester) async {
      await phoneSize(tester);
      final backend = await logInAs(tester, 'buyer');
      await tester.tap(tabLabel(en('tab_orders')));
      await tester.pumpAndSettle();
      await tester.ensureVisible(find.text(en('call_app_btn')));
      await tester.tap(find.text(en('call_app_btn')));
      await tester.pumpAndSettle();
      backend.callStatus = 'answered';
      await tester.pump(CallController.pollCall);
      await tester.pump();
      // no sound meter any more (removed on request, 4 Dec 2026)
      expect(find.byType(LinearProgressIndicator), findsNothing);

      // Loudspeaker on (tapping the circle), then off again (tapping the word under it)
      expect(find.text(en('call_speaker')), findsOneWidget);
      await tester.tap(find.byIcon(Icons.volume_up_rounded));
      await tester.pump();
      expect(FakeCallMedia.last!.speaker, isTrue);
      await tester.tap(find.text(en('call_speaker')));
      await tester.pump();
      expect(FakeCallMedia.last!.speaker, isFalse);
      expect(find.bySemanticsLabel(en('call_end')), findsOneWidget); // one button "End" for screen readers

      // a phone browser refused to start the other person's voice: a button asks for a tap
      FakeCallMedia.last!.onState!('sound_blocked');
      await tester.pump();
      await tester.tap(find.byKey(const ValueKey('call-sound')));
      await tester.pump();
      expect(FakeCallMedia.last!.resumed, 1);
      expect(find.byKey(const ValueKey('call-sound')), findsNothing);

      // minimize: a bar on top, the app usable below it, the call goes on
      await tester.tap(find.byKey(const ValueKey('call-minimize')));
      await tester.pump();
      expect(find.byKey(const ValueKey('call-status')), findsNothing);
      expect(find.byKey(const ValueKey('call-bar')), findsOneWidget);
      expect(find.textContaining('Sita Rai ·'), findsOneWidget);
      await tester.tap(tabLabel(en('tab_home')));
      await tester.pump(const Duration(milliseconds: 500));
      await tester.pump(const Duration(milliseconds: 500));
      expect(find.byKey(const ValueKey('call-bar')), findsOneWidget);
      expect(FakeCallMedia.last!.closed, isFalse);

      // tap the bar: the full call screen again, with the clock still running
      await tester.tap(find.byKey(const ValueKey('call-bar')));
      await tester.pump();
      expect(find.byKey(const ValueKey('call-status')), findsOneWidget);
      expect(find.byKey(const ValueKey('call-bar')), findsNothing);

      // a short drag down does nothing; a swipe down minimizes it
      await tester.drag(find.byKey(const ValueKey('call-status')), const Offset(0, 30));
      await tester.pump();
      expect(find.byKey(const ValueKey('call-status')), findsOneWidget);
      await tester.drag(find.byKey(const ValueKey('call-status')), const Offset(0, 300));
      await tester.pump();
      expect(find.byKey(const ValueKey('call-status')), findsNothing);
      expect(find.byKey(const ValueKey('call-bar')), findsOneWidget);
      expect(FakeCallMedia.last!.closed, isFalse);

      // end from the bar
      await tester.tap(find.byKey(const ValueKey('call-bar-end')));
      await tester.pump();
      await tester.pump();
      expect(backend.calls, contains('POST /api/calls/k1/end'));
      expect(find.textContaining(en('call_ended')), findsOneWidget);
      expect(FakeCallMedia.last!.closed, isTrue);
      await tester.pump(CallController.showEndedFor);
      await tester.pumpAndSettle();
      expect(find.byKey(const ValueKey('call-bar')), findsNothing);
    },
  );

  testWidgets('calls: the talking screen fits a small phone (320 × 568) and Loudspeaker and End can be reached', (
    tester,
  ) async {
    await phoneSize(tester);
    final backend = await logInAs(tester, 'buyer');
    await tester.tap(tabLabel(en('tab_orders')));
    await tester.pumpAndSettle();
    await tester.ensureVisible(find.text(en('call_app_btn')));
    await tester.tap(find.text(en('call_app_btn')));
    await tester.pumpAndSettle();
    backend.callStatus = 'answered';
    await tester.pump(CallController.pollCall);
    await tester.pump();
    tester.view.physicalSize = const Size(320, 548); // 568 minus the phone's status bar
    await tester.pump();
    expect(tester.takeException(), isNull); // nothing overflows
    final speaker = tester.getRect(find.byKey(const ValueKey('call-speaker')));
    expect(speaker.bottom, lessThanOrEqualTo(548));
    final end = tester.getRect(find.byKey(const ValueKey('call-end')));
    expect(end.bottom, lessThanOrEqualTo(548)); // End is on the screen without scrolling
    await tester.tap(find.byKey(const ValueKey('call-end')));
    await tester.pump();
    await tester.pump(CallController.showEndedFor);
    await tester.pumpAndSettle();
  });

  testWidgets('calls: microphone refused shows what to do and nothing is sent; a declined call is not rung again', (
    tester,
  ) async {
    await phoneSize(tester);
    final backend = await logInAs(tester, 'buyer');
    await tester.tap(tabLabel(en('tab_orders')));
    await tester.pumpAndSettle();
    FakeCallMedia.failNext = 'call_mic_denied';
    await tester.ensureVisible(find.text(en('call_app_btn')));
    await tester.tap(find.text(en('call_app_btn')));
    await tester.pumpAndSettle();
    expect(find.text(en('call_mic_denied')), findsOneWidget);
    expect(backend.calls, isNot(contains('POST /api/orders/o1/calls')));
    await tester.tap(find.text(en('call_close')));
    await tester.pumpAndSettle();

    backend.iAmCaller = false;
    backend.callStatus = 'ringing';
    backend.ringing = backend.callOut();
    await tester.pump(CallController.pollIncoming);
    await tester.pump();
    await tester.tap(find.byKey(const ValueKey('call-decline')));
    await tester.pumpAndSettle();
    expect(backend.calls, contains('POST /api/calls/k1/decline'));
    expect(find.byKey(const ValueKey('call-status')), findsNothing);
    backend.ringing = {...backend.callOut(), 'status': 'ringing'}; // the server is slow to notice: still listed
    await tester.pump(CallController.pollIncoming);
    await tester.pump();
    expect(find.text(en('call_incoming')), findsNothing); // not rung again
  });

  // ---------------------------------------------------------------- 4 Dec 2026 (Proposed): tap to open, phone notifications
  testWidgets('Updates: tapping an update opens its order, offer, report or input request; a warning stays', (
    tester,
  ) async {
    await phoneSize(tester);
    final backend = await logInAs(tester, 'farmer');
    backend.updates = [
      upd('accepted', 'o1', 'KS1043'),
      upd('offer_counter', 'of1', 'OF1001', amount: 55, unit: 'kg'),
      upd('complaint_closed', 'c1', 'CP1001', crop: ''),
      upd('input_ready', 'i1', 'IN1001', crop: '', who: 'Ilam Agrovet'),
      upd('warning', 'c2', 'CP1009', crop: '', who: 'Krishak Sathi', note: 'Please deliver on time.'),
      upd('message', 'o1', 'KS1043', note: 'Where are you?'),
    ];
    await openUpdates(tester);
    expect(find.text(en('upd_tap_hint')), findsOneWidget);

    Future<void> tapUpdate(String text) async {
      await tester.ensureVisible(find.text(text));
      await tester.tap(find.text(text));
      await tester.pumpAndSettle();
    }

    Future<void> back() async {
      await tester.pageBack();
      await tester.pumpAndSettle();
      expect(find.text(en('upd_tap_hint')), findsOneWidget); // Back returns to Updates
    }

    // an order update: that order, with its usual buttons
    await tapUpdate(en('upd_accepted', {'who': 'Green Basket', 'code': 'KS1043', 'crop': 'Tomato'}));
    expect(find.text(en('det_order')), findsOneWidget);
    expect(find.text('KS1043 · Tomato'), findsOneWidget);
    expect(backend.calls, contains('GET /api/orders/o1'));
    await back();

    // a price offer: that offer
    await tapUpdate(
      en('upd_offer_counter', {
        'who': 'Green Basket',
        'amount': '55',
        'unit': 'kg',
        'code': 'OF1001',
        'crop': 'Tomato',
      }),
    );
    expect(find.text(en('det_offer')), findsOneWidget);
    expect(backend.calls, contains('GET /api/offers/of1'));
    await back();

    // the result of my report: that report (the admin's reason is not shown to the reporter)
    await tapUpdate(en('upd_complaint_closed', {'who': 'Green Basket', 'code': 'CP1001'}));
    expect(find.text(en('det_report')), findsOneWidget);
    expect(find.text('CP1001 · ${en('reason_did_not_pay')}'), findsOneWidget);
    expect(find.text(en('det_report_done')), findsOneWidget);
    await back();

    // an input request: that request
    await tapUpdate(en('upd_input_ready', {'who': 'Ilam Agrovet', 'code': 'IN1001'}));
    expect(find.text(en('det_input')), findsOneWidget);
    expect(find.text(en('det_not_found')), findsNothing);
    await back();

    // a warning has no page of its own: tapping it changes nothing
    await tapUpdate(en('upd_warning', {'code': 'CP1009'}));
    expect(find.text(en('upd_tap_hint')), findsOneWidget);
    expect(find.text('Please deliver on time.'), findsOneWidget);

    // a message: the order, with its messages open
    await tapUpdate(en('upd_message', {'who': 'Green Basket', 'code': 'KS1043', 'crop': 'Tomato'}));
    expect(find.text(en('det_order')), findsOneWidget);
    expect(find.text(en('msg_title', {'who': 'Green Basket'})), findsOneWidget);
    expect(backend.calls, contains('GET /api/orders/o1/messages'));
  });

  testWidgets('phone notifications: turn on in Updates; new updates show on the phone; a tap opens the order', (
    tester,
  ) async {
    await phoneSize(tester);
    final phone = phoneNotifications as FakePhoneNotifications;
    final backend = await logInAs(tester, 'buyer');
    final old = upd('accepted', 'o1', 'KS1043', who: 'Sita Rai', at: '2026-11-24T04:00:00+00:00');
    backend.updates = [old];
    await openUpdates(tester);
    expect(find.text(en('pn_card_title')), findsOneWidget);
    expect(find.text(en('pn_off')), findsOneWidget);
    expect(phone.asked, isFalse); // never asked before the person presses the button

    await tester.tap(find.text(en('pn_turn_on')));
    await tester.pumpAndSettle();
    expect(phone.asked, isTrue);
    expect(find.text(en('pn_on')), findsOneWidget);
    expect(phone.shown, isEmpty); // what was already in the list is not repeated

    // a minute later the farmer confirmed the delivery
    backend.updates = [
      upd('delivery_confirmed', 'o1', 'KS1043', who: 'Sita Rai', at: '2026-11-24T05:00:00+00:00'),
      old,
    ];
    await tester.pump(const Duration(minutes: 1));
    await tester.pumpAndSettle();
    expect(phone.shown, hasLength(1));
    expect(phone.shown.single.body, en('upd_delivery_confirmed', {'who': 'Sita Rai', 'code': 'KS1043'}));
    expect(phone.shown.single.route, '/home/order?id=o1');

    // nothing new: nothing shown again
    await tester.pump(const Duration(minutes: 1));
    await tester.pumpAndSettle();
    expect(phone.shown, hasLength(1));

    // tapping the phone notification opens that order
    phone.onTap!(phone.shown.single.route);
    await tester.pumpAndSettle();
    expect(find.text(en('det_order')), findsOneWidget);
    expect(find.text('KS1043 · Tomato'), findsOneWidget);

    // more than 3 at once: one notification that opens Updates
    backend.updates = [
      for (var h = 6; h <= 9; h++) upd('message', 'o1', 'KS1043', who: 'Sita Rai', at: '2026-11-24T0$h:00:00+00:00'),
      ...backend.updates,
    ];
    await tester.pump(const Duration(minutes: 1));
    await tester.pumpAndSettle();
    expect(phone.shown, hasLength(2));
    expect(phone.shown.last.body, en('pn_many', {'n': 4}));
    expect(phone.shown.last.route, '/home/updates');

    await tester.pumpWidget(const SizedBox()); // closes the app, which stops the minute check
  });

  testWidgets('phone notifications: when blocked, the card says what to do and shows no button', (tester) async {
    await phoneSize(tester);
    final phone = phoneNotifications as FakePhoneNotifications;
    phone.now = PhonePermission.denied;
    await logInAs(tester, 'farmer');
    await openUpdates(tester);
    expect(find.text(en('pn_denied')), findsOneWidget);
    expect(find.text(en('pn_turn_on')), findsNothing);
  });

  // ---------------------------------------------------------------- 4 Dec 2026: simpler navigation
  testWidgets('navigation: shop owner reaches Near me, My shops and Payment history in one tap (4 Dec 2026)', (
    tester,
  ) async {
    await phoneSize(tester);
    final backend = await logInAs(tester, 'buyer');

    // Home: the My shops card can be tapped (no shop yet: it says so)
    expect(find.text(en('home_shop_missing')), findsOneWidget);
    await tester.ensureVisible(find.byKey(const ValueKey('home-shops')));
    await tester.pumpAndSettle();
    await tester.tap(find.byKey(const ValueKey('home-shops')));
    await tester.pumpAndSettle();
    expect(find.byType(MyShopsScreen), findsOneWidget);
    expect(find.text(en('myshops_none')), findsOneWidget);
    await tester.pageBack();
    await tester.pumpAndSettle();
    expect(find.byType(MyShopsScreen), findsNothing);

    // Home: "Near my shop" opens Browse on its Near me tab; with no shop saved, a button adds one
    await tester.ensureVisible(find.text(en('tile_near_shop')));
    await tester.pumpAndSettle();
    await tester.tap(find.text(en('tile_near_shop')));
    await tester.pumpAndSettle();
    expect(find.text(en('nearby_title')), findsOneWidget);
    expect(backend.calls, contains('GET /api/nearby/listings'));
    await tester.tap(find.byKey(const ValueKey('nearby-add-shop')));
    await tester.pumpAndSettle();
    expect(find.byType(MyShopsScreen), findsOneWidget);
    await tester.pageBack();
    await tester.pumpAndSettle();

    // Orders: Payment history (it was a tab of its own before)
    await tester.tap(tabLabel(en('tab_orders')));
    await tester.pumpAndSettle();
    await tester.tap(find.byKey(const ValueKey('orders-pay')));
    await tester.pumpAndSettle();
    expect(find.text(en('payments_sub')), findsOneWidget);
    expect(find.byType(BackButton), findsOneWidget);

    // Profile: a My shops button instead of the long list at the bottom
    await tester.tap(tabLabel(en('tab_profile')));
    await tester.pumpAndSettle();
    expect(find.byKey(const ValueKey('profile-my-shops')), findsOneWidget);
    expect(find.text(en('myshops_sub')), findsNothing);
  });

  testWidgets('navigation: admin To do tab holds orders, complaints, crop reports and input requests (4 Dec 2026)', (
    tester,
  ) async {
    await phoneSize(tester);
    await logInAs(tester, 'admin');
    expect(tabLabel(en('tab_reports')), findsNothing); // replaced by To do
    // the Home note "Orders with unpaid balance" opens the orders list on the unpaid ones
    await tester.tap(find.text(en('adm_att_unpaid', {'n': 1})));
    await tester.pumpAndSettle();
    expect(find.text(en('issue_unpaid')), findsOneWidget);
    await tester.tap(tabLabel(en('tab_todo')));
    await tester.pumpAndSettle();
    for (final list in ['orders', 'complaints', 'crops', 'inputs']) {
      expect(
        find.descendant(of: find.byType(TabBar), matching: find.text(en('adm_todo_$list'))),
        findsOneWidget,
        reason: list,
      );
    }
    await openTodo(tester, 'complaints');
    expect(find.text('CP1001 · ${en('reason_did_not_pay')}'), findsOneWidget);
    await openTodo(tester, 'inputs');
    // one title bar for all four lists
    expect(find.descendant(of: find.byType(AppBar), matching: find.text(en('adm_todo_title'))), findsOneWidget);

    // More: grouped, with the "as users see it" pages named clearly
    await tester.tap(tabLabel(en('tab_more')));
    await tester.pumpAndSettle();
    for (final key in ['adm_more_sec_info', 'adm_more_sec_preview', 'adm_more_sec_records']) {
      expect(find.text(en(key)), findsOneWidget, reason: key);
    }
    expect(find.text(en('adm_more_complaints')), findsNothing); // moved to To do
  });

  // ---------------------------------------------------------------- 4 Dec 2026: every screen, every size, both languages
  // Opens every screen of each role on a small phone (320 × 568), a tablet (768 × 1024) and a computer (1280 × 800),
  // in English and Nepali, scrolls each to the bottom, and collects every layout overflow or other Flutter error.
  const sizes = {'small phone': Size(320, 568), 'tablet': Size(768, 1024), 'computer': Size(1280, 800)};
  const params = {
    'order': {'id': 'o1'},
    'offer': {'id': 'of1'},
    'complaint': {'id': 'c1'},
    'input_request': {'id': 'i1'},
    'problem': {'id': 'p1'},
    'guide_detail': {'crop': 'tomato'},
    'calculator': {'crop': 'tomato'},
  };
  for (final role in ['farmer', 'buyer', 'admin']) {
    for (final lang in ['en', 'ne']) {
      testWidgets('every $role screen fits a small phone, a tablet and a computer ($lang)', (tester) async {
        await phoneSize(tester);
        await logInAs(tester, role);
        final state = tester.element(find.byType(Scaffold).first).read<AppState>();
        await state.setLanguage(lang);
        await tester.pumpAndSettle();
        final problems = <String>[];
        final previous = FlutterError.onError;
        var where = '';
        FlutterError.onError = (d) {
          final at = RegExp(r'lib/[\w/]+\.dart:\d+').firstMatch(d.toString())?.group(0) ?? '';
          problems.add('$where: ${d.exceptionAsString().split('\n').first} $at');
        };
        try {
          for (final MapEntry(key: sizeName, value: size) in sizes.entries) {
            tester.view.physicalSize = size;
            await tester.pumpAndSettle();
            for (final spec in screensByRole[role]!) {
              where = '$role/$lang/$sizeName/${spec.id}';
              openScreen(tester.element(find.byType(Scaffold).first), spec.id, params: params[spec.id] ?? const {});
              try {
                await tester.pumpAndSettle(
                  const Duration(milliseconds: 100),
                  EnginePhase.sendSemanticsUpdate,
                  const Duration(seconds: 10),
                );
              } catch (_) {
                problems.add('$where: did not finish loading');
                continue;
              }
              // scroll each vertical list to its end, so rows further down are built (and checked) too
              for (var i = 0; i < 5; i++) {
                final lists = find.byWidgetPredicate(
                  (w) => w is Scrollable && axisDirectionToAxis(w.axisDirection) == Axis.vertical,
                  skipOffstage: true,
                );
                if (lists.evaluate().isEmpty) break;
                await tester.drag(lists.last, const Offset(0, -500), warnIfMissed: false);
                await tester.pumpAndSettle(
                  const Duration(milliseconds: 100),
                  EnginePhase.sendSemanticsUpdate,
                  const Duration(seconds: 5),
                );
              }
              final caught = tester.takeException();
              if (caught != null) problems.add('$where: ${caught.toString().split('\n').first}');
            }
          }
        } finally {
          FlutterError.onError = previous;
        }
        expect(problems, isEmpty, reason: problems.toSet().join('\n'));
      });
    }
  }
}
