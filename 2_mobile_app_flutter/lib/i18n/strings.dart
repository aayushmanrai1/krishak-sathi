import 'texts.g.dart';

/// Screen text in English and Nepali.
///
/// Most text lives in tool/texts/i18n*.py (moved there from the old Streamlit app on 2 Dec 2026):
/// lib/i18n/texts.g.dart is made from those files by tool/export_strings.py. Change it there and re-run the
/// script; do not edit texts.g.dart.
///
/// The map below holds the rest (text added for the Flutter app only). Add the SAME key to
/// both 'en' and 'ne'; test/strings_test.dart checks that, and that no key is in both files.
/// The Nepali text is a first draft and needs review by a Nepali speaker.
const languages = ['en', 'ne'];
const languageNames = {'en': 'English', 'ne': 'नेपाली'};

const Map<String, Map<String, String>> flutterTexts = {
  'en': {
    'field_required': 'Please fill this in.',
    'server_error': 'Something went wrong on the server. Please try again.',
    'retry': 'Try again',
    'price_range': 'Rs {min}–{max} per {unit}',
    'price_avg': 'Average Rs {avg}',
    'search_item': 'Search item',
    'no_match': 'No item matches.',
    'email': 'Email',
    'take_photo': 'Take a photo',
    'price_dashboard_tab': 'Main crops',
    'price_all_items_tab': 'All items',
    'refresh': 'Refresh',
    // The shared text says "your browser will ask"; in the installed app it is the phone that asks.
    'scan_consent_app_1': 'The camera turns on only after you tap Allow camera, and your phone may ask you once more.',
    // Price screen redesign (24 Nov 2026 request, inspired by the ShareHub app's market screens).
    'pd_summary_title': 'Kalimati market',
    'pd_up': 'Up',
    'pd_down': 'Down',
    'pd_same': 'Same',
    'pd_no_data': 'No data',
    'pd_vs_prev': 'compared with {date}',
    'pd_range_7': '1 week',
    'pd_range_14': '2 weeks',
    'pd_range_30': '1 month',
    'pd_range_60': '2 months',
    'pd_chart_title': 'Price trend',
    'pd_chart_help': 'Each point is one Kalimati market day. Touch the chart to see a day.',
    'pd_band': 'Lowest to highest',
    'pd_change_over': '{pct} over {n} market days',
    'pd_all_crops': 'My main crops and their varieties',
    'pd_table_change': 'Change',
    'pd_table_range': 'Low–High',
    'pd_per_unit': 'Rs per {unit}',
    'pd_item': 'Item',
    'pd_avg': 'Average',
    'pd_items_count': '{n} items',
    // 3 Dec 2026: every Kalimati variety with its own exact price (no combined crop price).
    'pd_counted_by_variety':
        'All {n} Kalimati items of the day, each against its own previous market day. Tap a box to see which ones.',
    'pd_pick_variety': 'Kalimati prices of each variety (low–high, average, change). Tap one to see it below.',
    'pd_kalimati_avg': 'Kalimati average',
    'pd_no_avg': 'Kalimati gave no average for this item, so the lowest–highest price is shown.',
    'pd_prev_avg': 'Rs {avg} on {date}',
    // 3 Dec 2026: tap Up / Down / Same / No data to see which varieties are in it.
    'pd_list_up': 'Price went up: {n}',
    'pd_list_down': 'Price went down: {n}',
    'pd_list_same': 'Price stayed the same: {n}',
    'pd_list_none': 'No change to show: {n}',
    'pd_list_help':
        'Each item against its own previous Kalimati market day. Tap one to see its price and chart; tap the star to keep it in your main crops.',
    'pd_list_empty': 'No item is in this group today.',
    'pd_list_no_prev': 'No earlier market day to compare with',
    // 3 Dec 2026 (Proposed): the user's own main crops, any Kalimati item; only for following prices.
    'pd_my_crops': 'My main crops',
    'pd_my_crops_n': 'My main crops ({n} of {max})',
    'pd_edit_picks': 'Add or remove',
    'pd_edit_title': 'Choose your main crops',
    'pd_edit_help':
        'Tap the star to keep a crop or any Kalimati item here (up to 5), so you need not search for it every day. Tap it again to take it out. This only changes which prices you see.',
    'pd_add_more': 'Add more',
    'pd_whole_crop': 'All its Kalimati varieties',
    'pd_pick_add': 'Add to my main crops',
    'pd_pick_remove': 'Remove from my main crops',
    'pd_no_picks': 'You have no main crops. Tap Add or remove to choose some.',
    'pd_picks_full_title': 'You already have {n} main crops',
    'pd_picks_full':
        'You can keep up to {n} main crops. To add another, first remove one: tap the star of a crop you no longer need.',
    // Handover code explained (user testing, 24 Nov 2026: the code was confused with the order number).
    'ho_how_title': 'How does the handover code work?',
    'ho_step1':
        'The farmer accepts the order. The buyer\'s app then shows a 6-digit code on this order (numbers only).',
    'ho_step2': 'The farmer brings the vegetables. The buyer checks them, then reads the 6 numbers to the farmer.',
    'ho_step3':
        'The farmer types the 6 numbers in the farmer\'s app and taps Record delivery. A wrong code is refused.',
    'ho_not_order_no': 'This code is not the order number ({code}). It has numbers only.',
    'ho_input': 'Handover code (6 numbers)',
    'ho_input_help': 'Ask the buyer to open order {code} in the Orders tab of their app.',
    'ho_buyer_title': 'Handover code for order {code}',
    'pw_show': 'Show password',
    'pw_hide': 'Hide password',
  },
  'ne': {
    'field_required': 'यो भर्नुहोस्।',
    'server_error': 'सर्भरमा समस्या आयो। फेरि प्रयास गर्नुहोस्।',
    'retry': 'फेरि प्रयास गर्नुहोस्',
    'price_range': 'प्रति {unit} रु {min}–{max}',
    'price_avg': 'औसत रु {avg}',
    'search_item': 'वस्तु खोज्नुहोस्',
    'no_match': 'कुनै वस्तु भेटिएन।',
    'email': 'इमेल',
    'take_photo': 'फोटो खिच्नुहोस्',
    'price_dashboard_tab': 'मुख्य बाली',
    'price_all_items_tab': 'सबै वस्तु',
    'refresh': 'फेरि लोड गर्नुहोस्',
    'scan_consent_app_1':
        "क्यामेरा 'क्यामेरा अनुमति दिनुहोस्' थिचेपछि मात्र खुल्छ, र तपाईंको फोनले फेरि एकपटक सोध्न सक्छ।",
    'pd_summary_title': 'कालीमाटी बजार',
    'pd_up': 'बढ्यो',
    'pd_down': 'घट्यो',
    'pd_same': 'उस्तै',
    'pd_no_data': 'डाटा छैन',
    'pd_vs_prev': '{date} को तुलनामा',
    'pd_range_7': '१ हप्ता',
    'pd_range_14': '२ हप्ता',
    'pd_range_30': '१ महिना',
    'pd_range_60': '२ महिना',
    'pd_chart_title': 'मूल्यको रुझान',
    'pd_chart_help': 'हरेक बिन्दु कालीमाटीको एक बजार दिन हो। दिन हेर्न चार्ट छुनुहोस्।',
    'pd_band': 'न्यूनतमदेखि अधिकतमसम्म',
    'pd_change_over': '{n} बजार दिनमा {pct}',
    'pd_all_crops': 'मेरा मुख्य बाली र तिनका जात',
    'pd_table_change': 'परिवर्तन',
    'pd_table_range': 'न्यून–अधिक',
    'pd_per_unit': 'प्रति {unit} रु',
    'pd_item': 'वस्तु',
    'pd_avg': 'औसत',
    'pd_items_count': '{n} वस्तु',
    'pd_counted_by_variety':
        'दिनका सबै {n} कालीमाटी वस्तु, हरेकलाई आफ्नै अघिल्लो बजार दिनसँग तुलना गरेर। कुन कुन हुन् हेर्न बाकस छुनुहोस्।',
    'pd_pick_variety': 'हरेक जातको कालीमाटी भाउ (न्यून–अधिक, औसत, परिवर्तन)। तल हेर्न एउटा छुनुहोस्।',
    'pd_kalimati_avg': 'कालीमाटी औसत',
    'pd_no_avg': 'यस वस्तुको औसत कालीमाटीले दिएको छैन, त्यसैले न्यूनतम–अधिकतम भाउ देखाइएको छ।',
    'pd_prev_avg': '{date} मा रु {avg}',
    'pd_list_up': 'भाउ बढेका: {n}',
    'pd_list_down': 'भाउ घटेका: {n}',
    'pd_list_same': 'भाउ उस्तै रहेका: {n}',
    'pd_list_none': 'तुलना गर्न नमिल्ने: {n}',
    'pd_list_help':
        'हरेक वस्तुलाई आफ्नै अघिल्लो कालीमाटी बजार दिनसँग तुलना गरिएको। भाउ र चार्ट हेर्न एउटा छुनुहोस्; मुख्य बालीमा राख्न तारा थिच्नुहोस्।',
    'pd_list_empty': 'आज यो समूहमा कुनै वस्तु छैन।',
    'pd_list_no_prev': 'तुलना गर्ने अघिल्लो बजार दिन छैन',
    'pd_my_crops': 'मेरा मुख्य बाली',
    'pd_my_crops_n': 'मेरा मुख्य बाली ({max} मध्ये {n})',
    'pd_edit_picks': 'थप्नुहोस् वा हटाउनुहोस्',
    'pd_edit_title': 'आफ्ना मुख्य बाली छान्नुहोस्',
    'pd_edit_help':
        'हरेक दिन खोज्नु नपरोस् भनेर कुनै बाली वा कालीमाटीको कुनै पनि वस्तु यहाँ राख्न तारा थिच्नुहोस् (५ वटासम्म)। हटाउन फेरि थिच्नुहोस्। यसले तपाईंले हेर्ने भाउ मात्र बदल्छ।',
    'pd_add_more': 'अरू थप्नुहोस्',
    'pd_whole_crop': 'यसका सबै कालीमाटी जात',
    'pd_pick_add': 'मेरा मुख्य बालीमा थप्नुहोस्',
    'pd_pick_remove': 'मेरा मुख्य बालीबाट हटाउनुहोस्',
    'pd_no_picks': 'तपाईंको कुनै मुख्य बाली छैन। छान्न "थप्नुहोस् वा हटाउनुहोस्" थिच्नुहोस्।',
    'pd_picks_full_title': 'तपाईंसँग पहिले नै {n} वटा मुख्य बाली छन्',
    'pd_picks_full':
        'तपाईं {n} वटासम्म मुख्य बाली राख्न सक्नुहुन्छ। अर्को थप्न पहिले एउटा हटाउनुहोस्: नचाहिने बालीको तारा थिच्नुहोस्।',
    'ho_how_title': 'हस्तान्तरण कोड कसरी काम गर्छ?',
    'ho_step1': 'किसानले अर्डर स्वीकार गरेपछि खरिदकर्ताको एपमा यो अर्डरमा ६ अङ्कको कोड देखिन्छ (अङ्क मात्र)।',
    'ho_step2': 'किसानले तरकारी ल्याउँछन्। खरिदकर्ताले तरकारी जाँचेपछि ती ६ अङ्क किसानलाई पढेर सुनाउँछन्।',
    'ho_step3': 'किसानले आफ्नो एपमा ती ६ अङ्क लेखेर डेलिभरी दर्ता गर्नुहोस् थिच्छन्। गलत कोड स्वीकार हुँदैन।',
    'ho_not_order_no': 'यो कोड अर्डर नम्बर ({code}) होइन। यसमा अङ्क मात्र हुन्छ।',
    'ho_input': 'हस्तान्तरण कोड (६ अङ्क)',
    'ho_input_help': 'खरिदकर्तालाई आफ्नो एपको अर्डर ट्याबमा अर्डर {code} खोल्न भन्नुहोस्।',
    'ho_buyer_title': 'अर्डर {code} को हस्तान्तरण कोड',
    'pw_show': 'पासवर्ड देखाउनुहोस्',
    'pw_hide': 'पासवर्ड लुकाउनुहोस्',
  },
};

String? _lookup(String lang, String key) => flutterTexts[lang]?[key] ?? appTexts[lang]?[key];

/// Text for [key] in [lang] with {placeholders} filled in. Falls back to English, then to the key itself,
/// like translate() in the old Streamlit app.
String tr(String lang, String key, [Map<String, Object?> params = const {}]) {
  var text = _lookup(lang, key) ?? _lookup('en', key) ?? key;
  params.forEach((name, value) => text = text.replaceAll('{$name}', '${value ?? ''}'));
  return text;
}
