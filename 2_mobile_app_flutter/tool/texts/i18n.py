"""All screen text of the Krishak Sathi app in English and Nepali (plain Python, so it is easy to check).

Moved here from the old Streamlit app on 2 Dec 2026, when the supervisor approved Flutter as the only app.
To add or change a text: edit this file or one of the i18n_*.py files next to it, with the SAME key in 'en' and 'ne',
then, from the 2_mobile_app_flutter folder, run  python3 tool/export_strings.py  (it writes lib/i18n/texts.g.dart and
refuses to write when a key, a {placeholder} or a text is missing in one language).
Nepali text is a first draft: have a Nepali speaker (ideally a farmer) review it.
"""
LANGS = ("en", "ne")
LANG_NAMES = {"en": "English", "ne": "नेपाली"}

TEXT = {
    "en": {
        "app_name": "Krishak Sathi",
        "tagline": "Fair prices and direct buyers for small farmers",
        "choose_language": "Choose your language",
        "language_changeable": "You can change this later from your Profile.",
        "login": "Log in",
        "register": "Create account",
        "logout": "Log out",
        "phone_or_email": "Phone number or email",
        "password": "Password",
        "password_hint": "At least 6 characters",
        "full_name": "Full name",
        "phone": "Phone number",
        "email_optional": "Email (optional)",
        "i_am": "I am a",
        "role_farmer": "Farmer",
        "role_buyer": "Buyer / Shop owner",
        "role_admin": "Admin",
        "welcome": "Welcome, {name}",
        "logged_in_as": "Logged in as {role}",
        "account_created": "Account created. You are logged in.",
        "cannot_reach": "Cannot reach the server. Is the backend running?",
        "page_menu": "Menu",
        "nav_prices": "Market prices",
        "nav_browse": "Browse produce",
        "nav_new_listing": "Add produce",
        "nav_my_listings": "My listings",
        "nav_orders": "My orders",
        "nav_admin": "Admin",
        "crop_tomato": "Tomato",
        "crop_potato": "Potato",
        "crop_cauliflower": "Cauliflower",
        "crop_cabbage": "Cabbage",
        "crop_green_beans": "Green beans",
        "unit_kg": "kg",
        "unit_crate": "crate",
        "unit_quintal": "quintal",
        "unit_dozen": "dozen",
        "unit_piece": "piece",
        "status_draft": "Draft",
        "status_active": "Active",
        "status_paused": "Paused",
        "status_closed": "Closed",
        "ostatus_requested": "Requested",
        "ostatus_accepted": "Accepted",
        "ostatus_rejected": "Rejected",
        "ostatus_cancelled": "Cancelled",
        "ostatus_delivered": "Delivered",
        "ostatus_completed": "Completed",
        "prices_title": "Vegetable market prices",
        "prices_source": "Source: Kalimati wholesale market, Kathmandu",
        "prices_note": "These are wholesale reference prices, not guaranteed farm-gate prices in Ilam or Jhapa.",
        "prices_date": "Prices for {date} (Nepali date)",
        "prices_stale": "These prices may be out of date.",
        "demo_warning": "DEMO DATA: some prices shown are invented for demonstration.",
        "lowest": "Lowest",
        "highest": "Highest",
        "varieties": "Varieties ({n})",
        "variety_name": "Item",
        "no_data": "No price data yet.",
        "price_history": "Prices over the last days",
        "rs": "Rs",
        "browse_title": "Produce for sale",
        "filter_crop": "Crop",
        "all_crops": "All crops",
        "filter_district": "District",
        "no_listings": "No produce found.",
        "listing_by": "by {name}",
        "available": "Available: {qty} {unit}",
        "price_line": "Rs {price} per {unit}",
        "ready_on": "Ready on {date}",
        "location_approx": "Approximate location",
        "order_this": "Order this",
        "order_qty": "Quantity ({unit})",
        "order_needed_by": "Needed by (optional)",
        "order_note": "Note to the farmer (optional)",
        "order_send": "Send order request",
        "order_sent": "Order {code} sent. Amount: Rs {amount}.",
        "only_buyers_order": "Only buyers can place orders.",
        "prev": "Previous",
        "next": "Next",
        "new_listing_title": "Add produce for sale",
        "f_crop": "Crop",
        "f_variety": "Variety (optional)",
        "f_quantity": "Quantity",
        "f_unit": "Unit",
        "f_price": "Price per unit (Rs)",
        "f_ready": "Ready date",
        "f_district": "District",
        "f_municipality": "Municipality (optional)",
        "f_notes": "Notes (optional)",
        "f_publish": "Publish now (buyers can see it)",
        "f_save": "Save",
        "listing_saved": "Saved. Status: {status}.",
        "my_listings_title": "My listings",
        "no_my_listings": "You have not added any produce yet.",
        "sold": "Sold: {qty}",
        "reserved": "Reserved: {qty}",
        "act_publish": "Publish",
        "act_pause": "Pause",
        "act_resume": "Resume",
        "act_close": "Close",
        "orders_title": "My orders",
        "no_orders": "No orders yet.",
        "order_amount": "Amount: Rs {amount}",
        "order_paid": "Paid: Rs {paid}",
        "order_balance": "Balance: Rs {balance}",
        "order_with": "With {name}",
        "orders_next": "Accept, deliver and payment buttons come in the next update.",
        "admin_soon": "Admin screens come in the next update.",
    },
    "ne": {
        "app_name": "कृषक साथी",
        "tagline": "साना किसानका लागि उचित मूल्य र सिधा खरिदकर्ता",
        "choose_language": "आफ्नो भाषा छान्नुहोस्",
        "language_changeable": "यो पछि प्रोफाइलबाट बदल्न सकिन्छ।",
        "login": "लगइन",
        "register": "खाता खोल्नुहोस्",
        "logout": "लगआउट",
        "phone_or_email": "फोन नम्बर वा इमेल",
        "password": "पासवर्ड",
        "password_hint": "कम्तीमा ६ अक्षर",
        "full_name": "पूरा नाम",
        "phone": "फोन नम्बर",
        "email_optional": "इमेल (वैकल्पिक)",
        "i_am": "म हुँ",
        "role_farmer": "किसान",
        "role_buyer": "खरिदकर्ता / पसले",
        "role_admin": "प्रशासक",
        "welcome": "स्वागत छ, {name}",
        "logged_in_as": "{role} को रूपमा लगइन",
        "account_created": "खाता खुल्यो। तपाईं लगइन हुनुभयो।",
        "cannot_reach": "सर्भरसँग सम्पर्क हुन सकेन। ब्याकएन्ड चलिरहेको छ?",
        "page_menu": "मेनु",
        "nav_prices": "बजार भाउ",
        "nav_browse": "उत्पादन हेर्नुहोस्",
        "nav_new_listing": "उत्पादन थप्नुहोस्",
        "nav_my_listings": "मेरा उत्पादन",
        "nav_orders": "मेरा अर्डर",
        "nav_admin": "प्रशासन",
        "crop_tomato": "गोलभेडा",
        "crop_potato": "आलु",
        "crop_cauliflower": "काउली",
        "crop_cabbage": "बन्दा",
        "crop_green_beans": "हरियो सिमी",
        "unit_kg": "केजी",
        "unit_crate": "क्रेट",
        "unit_quintal": "क्विन्टल",
        "unit_dozen": "दर्जन",
        "unit_piece": "थान",
        "status_draft": "मस्यौदा",
        "status_active": "सक्रिय",
        "status_paused": "रोकिएको",
        "status_closed": "बन्द",
        "ostatus_requested": "अनुरोध गरिएको",
        "ostatus_accepted": "स्वीकृत",
        "ostatus_rejected": "अस्वीकृत",
        "ostatus_cancelled": "रद्द",
        "ostatus_delivered": "डेलिभर भयो",
        "ostatus_completed": "सम्पन्न",
        "prices_title": "तरकारी बजार भाउ",
        "prices_source": "स्रोत: कालीमाटी थोक बजार, काठमाडौँ",
        "prices_note": "यी थोक सन्दर्भ भाउ हुन्, इलाम वा झापाको खेतबारी भाउको ग्यारेन्टी होइनन्।",
        "prices_date": "{date} (वि.सं.) का भाउ",
        "prices_stale": "यी भाउ पुरानो हुन सक्छन्।",
        "demo_warning": "डेमो डाटा: देखाइएका केही भाउ प्रदर्शनका लागि बनाइएका हुन्।",
        "lowest": "न्यूनतम",
        "highest": "अधिकतम",
        "varieties": "जातहरू ({n})",
        "variety_name": "वस्तु",
        "no_data": "अहिलेसम्म भाउको जानकारी छैन।",
        "price_history": "पछिल्ला दिनको भाउ",
        "rs": "रु",
        "browse_title": "बिक्रीका लागि उत्पादन",
        "filter_crop": "बाली",
        "all_crops": "सबै बाली",
        "filter_district": "जिल्ला",
        "no_listings": "कुनै उत्पादन भेटिएन।",
        "listing_by": "{name} द्वारा",
        "available": "उपलब्ध: {qty} {unit}",
        "price_line": "प्रति {unit} रु {price}",
        "ready_on": "{date} मा तयार",
        "location_approx": "अनुमानित स्थान",
        "order_this": "यो अर्डर गर्नुहोस्",
        "order_qty": "परिमाण ({unit})",
        "order_needed_by": "कहिलेसम्म चाहिन्छ (वैकल्पिक)",
        "order_note": "किसानलाई टिप्पणी (वैकल्पिक)",
        "order_send": "अर्डर अनुरोध पठाउनुहोस्",
        "order_sent": "अर्डर {code} पठाइयो। रकम: रु {amount}।",
        "only_buyers_order": "अर्डर गर्न खरिदकर्ता मात्र सक्छन्।",
        "prev": "अघिल्लो",
        "next": "अर्को",
        "new_listing_title": "बिक्रीका लागि उत्पादन थप्नुहोस्",
        "f_crop": "बाली",
        "f_variety": "जात (वैकल्पिक)",
        "f_quantity": "परिमाण",
        "f_unit": "एकाइ",
        "f_price": "प्रति एकाइ मूल्य (रु)",
        "f_ready": "तयार हुने मिति",
        "f_district": "जिल्ला",
        "f_municipality": "नगरपालिका/गाउँपालिका (वैकल्पिक)",
        "f_notes": "टिप्पणी (वैकल्पिक)",
        "f_publish": "अहिले प्रकाशित गर्नुहोस् (खरिदकर्ताले हेर्न सक्छन्)",
        "f_save": "सुरक्षित गर्नुहोस्",
        "listing_saved": "सुरक्षित भयो। अवस्था: {status}।",
        "my_listings_title": "मेरा उत्पादन",
        "no_my_listings": "तपाईंले अहिलेसम्म कुनै उत्पादन थप्नुभएको छैन।",
        "sold": "बिक्री भएको: {qty}",
        "reserved": "आरक्षित: {qty}",
        "act_publish": "प्रकाशित गर्नुहोस्",
        "act_pause": "रोक्नुहोस्",
        "act_resume": "फेरि सुरु गर्नुहोस्",
        "act_close": "बन्द गर्नुहोस्",
        "orders_title": "मेरा अर्डर",
        "no_orders": "अहिलेसम्म कुनै अर्डर छैन।",
        "order_amount": "रकम: रु {amount}",
        "order_paid": "तिरेको: रु {paid}",
        "order_balance": "बाँकी: रु {balance}",
        "order_with": "{name} सँग",
        "orders_next": "स्वीकार, डेलिभरी र भुक्तानीका बटन अर्को अपडेटमा आउँछन्।",
        "admin_soon": "प्रशासन स्क्रिन अर्को अपडेटमा आउँछन्।",
    },
}


# texts for the order actions screen live in their own file to keep this one readable
from i18n_orders import EN as _ORDERS_EN, NE as _ORDERS_NE  # noqa: E402

TEXT["en"].update(_ORDERS_EN)
TEXT["ne"].update(_ORDERS_NE)

from i18n_more import EN as _MORE_EN, NE as _MORE_NE  # noqa: E402

TEXT["en"].update(_MORE_EN)
TEXT["ne"].update(_MORE_NE)

from i18n_ui import EN as _UI_EN, NE as _UI_NE  # noqa: E402

TEXT["en"].update(_UI_EN)
TEXT["ne"].update(_UI_NE)

from i18n_extra import EN as _EXTRA_EN, NE as _EXTRA_NE  # noqa: E402

TEXT["en"].update(_EXTRA_EN)
TEXT["ne"].update(_EXTRA_NE)

from i18n_design import EN as _DESIGN_EN, NE as _DESIGN_NE  # noqa: E402

TEXT["en"].update(_DESIGN_EN)
TEXT["ne"].update(_DESIGN_NE)

from i18n_guide import EN as _GUIDE_EN, NE as _GUIDE_NE  # noqa: E402

TEXT["en"].update(_GUIDE_EN)
TEXT["ne"].update(_GUIDE_NE)

from i18n_listings import EN as _LIST_EN, NE as _LIST_NE  # noqa: E402

TEXT["en"].update(_LIST_EN)
TEXT["ne"].update(_LIST_NE)

from i18n_admin import EN as _ADM_EN, NE as _ADM_NE  # noqa: E402

TEXT["en"].update(_ADM_EN)
TEXT["ne"].update(_ADM_NE)

from i18n_security import EN as _SEC_EN, NE as _SEC_NE  # noqa: E402

TEXT["en"].update(_SEC_EN)
TEXT["ne"].update(_SEC_NE)

from i18n_inputs import EN as _INP_EN, NE as _INP_NE  # noqa: E402  (farm-input requests, 25 Nov 2026)

TEXT["en"].update(_INP_EN)
TEXT["ne"].update(_INP_NE)

from i18n_zone_guide import EN as _ZG_EN, NE as _ZG_NE  # noqa: E402  (zone-based Guide, 25 Nov 2026)

TEXT["en"].update(_ZG_EN)
TEXT["ne"].update(_ZG_NE)

from i18n_map import EN as _MAP_EN, NE as _MAP_NE  # noqa: E402  (maps and place picker, 25 Nov 2026)

TEXT["en"].update(_MAP_EN)
TEXT["ne"].update(_MAP_NE)

from i18n_problems import EN as _PB_EN, NE as _PB_NE  # noqa: E402  (diseases and pests from the book, 2 Dec 2026)

TEXT["en"].update(_PB_EN)
TEXT["ne"].update(_PB_NE)

from i18n_bargain import EN as _BG_EN, NE as _BG_NE  # noqa: E402  (price offers, ratings both ways, complaints, 3 Dec 2026)

TEXT["en"].update(_BG_EN)
TEXT["ne"].update(_BG_NE)

from i18n_messages import EN as _MSG_EN, NE as _MSG_NE  # noqa: E402  (messages on an order, 3 Dec 2026)

TEXT["en"].update(_MSG_EN)
TEXT["ne"].update(_MSG_NE)
from i18n_calls import EN as _CALL_EN, NE as _CALL_NE  # noqa: E402  (calls inside the app, 3-4 Dec 2026)
TEXT["en"].update(_CALL_EN)
TEXT["ne"].update(_CALL_NE)
from i18n_notify import EN as _NTF_EN, NE as _NTF_NE  # noqa: E402  (tap an update to open it; phone notifications, 4 Dec 2026)
TEXT["en"].update(_NTF_EN)
TEXT["ne"].update(_NTF_NE)
from i18n_avatar import EN as _AV_EN, NE as _AV_NE  # noqa: E402  (profile pictures, 4 Dec 2026)
TEXT["en"].update(_AV_EN)
TEXT["ne"].update(_AV_NE)
from i18n_shops import EN as _SHP_EN, NE as _SHP_NE  # noqa: E402  (several shops per buyer, 4 Dec 2026)
TEXT["en"].update(_SHP_EN)
TEXT["ne"].update(_SHP_NE)
from i18n_navigation import EN as _NAV_EN, NE as _NAV_NE  # noqa: E402  (simpler navigation for shop owners and admins, 4 Dec 2026)
TEXT["en"].update(_NAV_EN)
TEXT["ne"].update(_NAV_NE)
