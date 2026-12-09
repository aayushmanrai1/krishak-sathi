import 'package:flutter_test/flutter_test.dart';
import 'package:krishak_sathi/i18n/strings.dart';
import 'package:krishak_sathi/i18n/texts.g.dart';

/// Checks the two text tables: flutterTexts (lib/i18n/strings.dart, Flutter-only text) and
/// appTexts (lib/i18n/texts.g.dart, copied from tool/texts/i18n*.py by tool/export_strings.py).
void main() {
  final tables = {'flutterTexts': flutterTexts, 'appTexts': appTexts};

  for (final MapEntry(key: name, value: table) in tables.entries) {
    test('$name: English and Nepali have the same keys', () {
      final en = table['en']!.keys.toSet();
      final ne = table['ne']!.keys.toSet();
      expect(en.difference(ne), isEmpty, reason: 'missing in Nepali');
      expect(ne.difference(en), isEmpty, reason: 'missing in English');
    });

    test('$name: placeholders match between languages', () {
      final placeholder = RegExp(r'\{(\w+)\}');
      for (final key in table['en']!.keys) {
        Set<String> names(String lang) =>
            placeholder.allMatches(table[lang]![key]!).map((m) => m.group(1)!).toSet();
        expect(names('ne'), names('en'), reason: key);
      }
    });
  }

  test('no key is in both strings.dart and texts.g.dart', () {
    final both = flutterTexts['en']!.keys.toSet().intersection(appTexts['en']!.keys.toSet());
    expect(both, isEmpty, reason: 'move these keys to tool/texts/i18n*.py or rename them');
  });

  test('tr fills placeholders and falls back to English, then the key', () {
    expect(tr('en', 'welcome', {'name': 'Sita'}), 'Welcome, Sita');
    expect(tr('ne', 'welcome', {'name': 'Sita'}), 'स्वागत छ, Sita');
    expect(tr('xx', 'login'), 'Log in');
    expect(tr('en', 'no_such_key'), 'no_such_key');
    expect(tr('ne', 'retry'), 'फेरि प्रयास गर्नुहोस्'); // Flutter-only text
  });
}
