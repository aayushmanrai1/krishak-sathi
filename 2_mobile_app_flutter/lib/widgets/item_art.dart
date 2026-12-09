/// A picture for each Kalimati item outside the 5 approved crops (3 Dec 2026, the student's request: "there is no
/// icon for the other crops"). Status: Proposed (part of "My main crops", supervisor list item 22), Implemented.
///
/// The 5 crops keep their hand-drawn pictures (veg_art.dart). Other items get the closest emoji, found from Kalimati's
/// English name (or the Nepali name when there is no English one). Rules:
///  * only an emoji that really shows the item or a very close relative (gourds and squash → cucumber, herbs → herb);
///    an item with no honest match gets null, and the app shows a neutral market-basket icon instead of a wrong picture;
///  * only emoji from Unicode 13 or older, so Android 11 phones can show them (ginger 🫚, peas 🫛 and beans 🫘 are
///    newer and would show as empty boxes on many phones in Nepal);
///  * on the web the emoji font is downloaded by Flutter the first time, so it needs internet once.
library;

/// (English words, Nepali words, emoji). The first rule that matches wins, so special cases come first.
const _rules = <(List<String>, List<String>, String)>[
  // fruit
  (['pineapple'], ['भुई कटहर'], '🍍'),
  (['apple'], ['स्याउ'], '🍎'),
  (['banana'], ['केरा'], '🍌'),
  (['grape'], ['अंगुर'], '🍇'),
  (['sweet orange', 'mandarin', 'orange'], ['सुन्तला', 'जुनार', 'मौसम'], '🍊'),
  (['lemon', 'lime'], ['निबुवा', 'कागती'], '🍋'),
  (['strawberry'], ['स्ट्रबेरी'], '🍓'),
  (['kiwi'], ['किवि'], '🥝'),
  (['pear'], ['नासपाती'], '🍐'),
  (['water melon', 'watermelon'], ['तरबुजा'], '🍉'),
  (['coconut'], ['नरिवल'], '🥥'),
  (['avocado'], ['आभोकाडो'], '🥑'),
  (['mango'], ['आँप'], '🥭'),
  (['papaya'], ['मेवा'], '🍈'), // no papaya emoji; the melon looks closest
  // vegetables
  (['onion'], ['प्याज'], '🧅'),
  (['garlic'], ['लसुन'], '🧄'),
  (['carrot'], ['गाजर'], '🥕'),
  (['capsicum'], ['भेडे खु'], '🫑'),
  (['chilli', 'chili'], ['खुर्सानी', 'खु्र्सानी'], '🌶️'),
  (['brinjal', 'eggplant'], ['भन्टा'], '🍆'),
  (['broccoli'], ['ब्रोकाउली'], '🥦'),
  (['sweet potato', 'yam'], ['सखरखण्ड', 'तरुल'], '🍠'),
  (['mushroom', 'oyster', 'lentinula', 'shiitake'], ['च्याउ'], '🍄'),
  (['corn', 'maize'], ['मकै घोगा'], '🌽'),
  (
    ['cucumber', 'gourd', 'squash'],
    ['काक्रो', 'लौका', 'करेला', 'घिरौला', 'झिगूनी', 'परवर', 'फर्सी हरियो', 'हरियो फर्सी'],
    '🥒',
  ),
  (['coriander', 'parsley', 'mint', 'clive', 'chive'], ['धनिया', 'पार्सले', 'पुदीना', 'छ्यापी'], '🌿'),
  (
    ['leaf', 'lettuce', 'celery', 'gundruk', 'red cabbage', 'cabbbage'],
    ['साग', 'गुन्दुक', 'सेलरी', 'रातो बन्दा'],
    '🥬',
  ),
];

/// The emoji for a Kalimati item, or null when none fits honestly. [item] has `item_name_en` and `item_name_ne`.
String? itemEmoji(Map<String, dynamic> item) {
  final en = '${item['item_name_en'] ?? ''}'.toLowerCase();
  final ne = '${item['item_name_ne'] ?? ''}';
  for (final (words, nepali, emoji) in _rules) {
    if (en.isNotEmpty && words.any(en.contains)) return emoji;
    if (en.isEmpty && nepali.any(ne.contains)) return emoji;
  }
  return null;
}
