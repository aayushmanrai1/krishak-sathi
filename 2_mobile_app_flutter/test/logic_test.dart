import 'package:flutter/services.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:krishak_sathi/theme.dart';
import 'package:krishak_sathi/features/guide/zone_guide.dart';
import 'package:krishak_sathi/features/prices/price_dashboard.dart';
import 'package:krishak_sathi/widgets/item_art.dart';
import 'package:krishak_sathi/widgets/photo_pick.dart';
import 'package:krishak_sathi/widgets/ui.dart';
import 'package:image/image.dart' as img;
import 'dart:convert';

void main() {
  test('Nepal time is UTC+5:45', () {
    expect(localTime('2026-11-24T04:40:00+00:00'), '2026-11-24 10:25');
    expect(localTime('2026-11-24T04:40:00'), '2026-11-24 10:25');
    expect(localTime('2026-11-24T20:30:00Z'), '2026-11-25 02:15');
  });

  test('guide helpers: ranges as printed, months per zone (amounts are worked out by the backend)', () {
    expect(rangeText({'min': 1500, 'max': 2000}, 'kg'), '1,500–2,000 kg');
    expect(rangeText({'min': 8, 'max': 8}, 'kg'), '8 kg');
    expect(rangeText(null, 'kg'), '–');
    expect(rangeText({'min': null}, 'kg'), '–');
    final p = {
      'months': {
        'terai': [],
        'mid_hills': [5, 11],
        'high_hills': [12, 1, 2],
      },
    };
    expect(monthsFor(p, 'mid_hills'), [5, 11]);
    expect(monthsFor(p, 'terai'), isEmpty);
  });

  test('a big photo is shrunk to a JPEG under the backend limit', () {
    final big = img.Image(width: 3000, height: 2000);
    for (var y = 0; y < big.height; y += 1) {
      for (var x = 0; x < big.width; x += 1) {
        big.setPixelRgb(x, y, (x * 7 + y) % 256, (y * 3) % 256, (x + y * 5) % 256);
      }
    }
    final b64 = shrinkToJpegBase64(img.encodePng(big));
    final bytes = base64Decode(b64);
    expect(bytes.length, lessThanOrEqualTo(maxPhotoBytes));
    expect(bytes.sublist(0, 3), [0xFF, 0xD8, 0xFF]); // JPEG signature
  });

  test('columns by width: phone 1, tablet 2, wide 3', () {
    expect(Bp.columns(360), 1);
    expect(Bp.columns(700), 2);
    expect(Bp.columns(1100), 3);
  });

  test('the Nepali font is bundled and used on the web (phones have their own)', () async {
    TestWidgetsFlutterBinding.ensureInitialized();
    final web = buildTheme(web: true);
    expect(web.textTheme.bodyMedium!.fontFamilyFallback, contains('NotoSansDevanagari'));
    expect(web.appBarTheme.titleTextStyle!.fontFamilyFallback, contains('NotoSansDevanagari'));
    expect(buildTheme(web: false).textTheme.bodyMedium!.fontFamilyFallback ?? [], isEmpty);
    for (final f in ['Regular', 'Bold']) {
      final data = await rootBundle.load('assets/fonts/NotoSansDevanagari-$f.ttf');
      expect(data.lengthInBytes, greaterThan(100000), reason: f);
    }
  });

  test('price varieties: English A–Z by English name, Nepali order kept, unnamed items stay Nepali', () {
    // Kalimati's real potato varieties of 2083-08-17, in the order the backend sends them (Nepali A–Z)
    final card = {
      'items': [
        {'item_key': 'a', 'item_name_ne': 'आलु रातो(भारतीय)', 'item_name_en': 'Potato Red(Indian)'},
        {'item_key': 'b', 'item_name_ne': 'आलु रातो(लाम्चो)', 'item_name_en': 'Potato Red(Long)'},
        {'item_key': 'c', 'item_name_ne': 'आलु सेतो', 'item_name_en': 'Potato White'},
        {'item_key': 'd', 'item_name_ne': 'रातो आलु(गोलो)', 'item_name_en': 'Potato Red(Round)'},
      ],
    };
    final english = varietiesOf(card, 'en').map((v) => itemNameIn('en', v)).toList();
    expect(english, ['Potato Red(Indian)', 'Potato Red(Long)', 'Potato Red(Round)', 'Potato White']);
    expect(varietiesOf(card, 'ne').map((v) => v['item_key']), ['a', 'b', 'c', 'd']);
    expect(pickVariety(card, null, 'en')?['item_key'], 'a');
    expect(pickVariety(card, 'c', 'en')?['item_key'], 'c');
    expect(itemNameIn('en', {'item_name_ne': 'नयाँ तरकारी'}), 'नयाँ तरकारी');
    expect(itemNameIn('ne', card['items']![0]), 'आलु रातो(भारतीय)');
  });

  // 3 Dec 2026: pictures for Kalimati items outside the 5 crops (lib/widgets/item_art.dart), with Kalimati's real names.
  test('each Kalimati item gets the closest picture, or none when nothing fits honestly', () {
    String? pic(String en, [String ne = '']) => itemEmoji({'item_name_en': en, 'item_name_ne': ne});
    expect(pic('Onion Dry (Indian)'), '🧅');
    expect(pic('Garlic Dry Chinese'), '🧄');
    expect(pic('Pineapple'), '🍍'); // not the apple
    expect(pic('Apple(Jumla)'), '🍎');
    expect(pic('Chilli Green(Akbare)'), '🌶️');
    expect(pic('Capsicum'), '🫑');
    expect(pic('Mushroom(Button)'), '🍄');
    expect(pic('King Oyster'), '🍄');
    expect(pic('Bitter Gourd'), '🥒');
    expect(pic('Brd Leaf Mustard'), '🥬');
    expect(pic('Coriander Green'), '🌿');
    expect(pic('Sweet Orange'), '🍊');
    expect(pic('Green Peas'), isNull); // not the pear
    for (final none in ['Ginger', 'Pomegranate', 'Raddish Red', 'Okra', 'Tofu', 'Pumpkin', 'Tree Tomato']) {
      expect(pic(none), isNull, reason: none); // a basket is shown instead of a wrong picture
    }
    expect(pic('', 'प्याज हरियो'), '🧅'); // no English name yet: the Nepali name is used
  });
}
