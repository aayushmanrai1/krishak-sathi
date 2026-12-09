"""Texts: tap an update to open its page, and phone notifications for new updates (4 Dec 2026).

Proposed (the student's request on 4 Dec 2026; needs supervisor approval). Keys det_* are the pages an update opens
(lib/features/home/update_targets.dart); keys pn_* are the phone notifications (lib/notify/, and the card at the top of
Updates in lib/features/home/home_screen.dart).
Nepali is a FIRST DRAFT: a Nepali speaker (ideally a farmer and a shop owner) must check it.
"""

EN = {
    "upd_tap_hint": "Tap an update to open its page.",
    # ---- pages an update opens
    "det_order": "Order",
    "det_offer": "Price offer",
    "det_input": "Input request",
    "det_report": "My report",
    "det_not_found": "This could not be found. It may be older than the list keeps, or it was removed.",
    "det_report_sent": "Sent on {when}",
    "det_report_reviewed": "Reviewed on {when}",
    "det_report_waiting": "The admin has not looked at this report yet.",
    "det_report_done": "The admin has reviewed this report. The person is never told who reported them.",
    # ---- phone notifications
    "pn_title": "Krishak Sathi",
    "pn_many": "{n} new updates. Tap to see them.",
    "pn_channel": "Updates",
    "pn_channel_about": "Orders, price offers, messages and warnings",
    "pn_card_title": "Notifications on this phone",
    "pn_off": "Also show new updates in this phone's notification area. The app checks every minute while it is open; nothing arrives while it is closed.",
    "pn_on": "On. New updates also show in the notification area while the app is open, or was open a short time ago.",
    "pn_turn_on": "Turn on",
    "pn_turn_off": "Turn off",
    "pn_denied": "Notifications are blocked for Krishak Sathi. Allow them in the phone or browser settings, then come back here.",
    "pn_need_https": "This browser only allows notifications on the https link. Open the app with the https address.",
    "pn_unsupported": "This device or browser cannot show notifications from the app. Updates still show here and on the bell.",
}

NE = {
    "upd_tap_hint": "अपडेटको पेज खोल्न त्यसमा थिच्नुहोस्।",
    # ---- pages an update opens
    "det_order": "अर्डर",
    "det_offer": "मूल्य प्रस्ताव",
    "det_input": "सामग्री अनुरोध",
    "det_report": "मेरो उजुरी",
    "det_not_found": "यो भेटिएन। सूचीमा राखिने समयभन्दा पुरानो भयो वा हटाइयो होला।",
    "det_report_sent": "{when} मा पठाइएको",
    "det_report_reviewed": "{when} मा हेरिएको",
    "det_report_waiting": "प्रशासकले यो उजुरी अझै हेर्नुभएको छैन।",
    "det_report_done": "प्रशासकले यो उजुरी हेर्नुभयो। कसले उजुरी गर्‍यो भनेर ती व्यक्तिलाई कहिल्यै भनिँदैन।",
    # ---- phone notifications
    "pn_title": "कृषक साथी",
    "pn_many": "{n} नयाँ अपडेट। हेर्न थिच्नुहोस्।",
    "pn_channel": "अपडेटहरू",
    "pn_channel_about": "अर्डर, मूल्य प्रस्ताव, सन्देश र चेतावनी",
    "pn_card_title": "यो फोनमा सूचना",
    "pn_off": "नयाँ अपडेट फोनको सूचना क्षेत्रमा पनि देखाउनुहोस्। एप खुला हुँदा हरेक मिनेट जाँच्छ; एप बन्द हुँदा केही आउँदैन।",
    "pn_on": "खुला छ। एप खुला हुँदा, वा भर्खरै खुला थियो भने, नयाँ अपडेट सूचना क्षेत्रमा पनि देखिन्छ।",
    "pn_turn_on": "खोल्नुहोस्",
    "pn_turn_off": "बन्द गर्नुहोस्",
    "pn_denied": "कृषक साथीका सूचना रोकिएका छन्। फोन वा ब्राउजरको सेटिङमा अनुमति दिनुहोस्, अनि यहाँ फर्कनुहोस्।",
    "pn_need_https": "यो ब्राउजरले https लिंकमा मात्र सूचना देखाउँछ। https ठेगानाबाट एप खोल्नुहोस्।",
    "pn_unsupported": "यो उपकरण वा ब्राउजरले एपबाट सूचना देखाउन सक्दैन। अपडेटहरू यहाँ र घण्टीमा देखिइरहन्छन्।",
}
