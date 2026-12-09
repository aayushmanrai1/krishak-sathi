"""Texts: messages on an order between the farmer and the buyer (3 Dec 2026).

Proposed (the student's request on 3 Dec 2026; needs supervisor approval). Everything stays inside the app: no
WhatsApp or Viber. Ready-made messages (msg_q_*) are for people who find typing hard; their keys are listed in
1_backend_server/app/message_rules.py (QUICK_REPLIES) and must match.
Nepali is a FIRST DRAFT: a Nepali speaker (ideally a farmer and a shop owner) must check it.
"""

EN = {
    "msg_btn": "Messages",
    "msg_title": "Messages with {who}",
    "msg_privacy": "Messages stay in Krishak Sathi. The admin reads them only if someone reports a problem with this order.",
    "msg_none": "No messages yet. Tap a ready message below, or call.",
    "msg_quick_title": "Tap to send (no typing needed)",
    "msg_type_label": "Or type a short message",
    "msg_send": "Send",
    "msg_closed": "This order is finished, so new messages cannot be sent. You can still read them.",
    "msg_full": "This order has reached {n} messages. Please call instead.",
    "msg_you": "You",
    "msg_admin_btn": "Messages on this order",
    "msg_admin_note": "Your reading is written to the activity log.",
    "msg_q_ready": "The produce is ready. You can collect it.",
    "msg_q_bringing_now": "I am bringing the produce now.",
    "msg_q_coming_now": "I am coming to collect it now.",
    "msg_q_late": "I will be a little late.",
    "msg_q_where_meet": "Where shall we meet?",
    "msg_q_call_me": "Please call me.",
    "msg_q_ok": "OK, agreed.",
    "msg_q_thanks": "Thank you.",
    "upd_message": "{who} sent a message about order {code} ({crop}).",
    "upd_open_messages": "Open messages",
    "act_order_messages_read": "Read an order's messages (report)",
}

NE = {
    "msg_btn": "सन्देश",
    "msg_title": "{who} सँगका सन्देश",
    "msg_privacy": "सन्देश कृषक साथीभित्रै रहन्छन्। कसैले यो अर्डरबारे उजुरी गरेमा मात्र प्रशासकले पढ्छन्।",
    "msg_none": "अहिलेसम्म सन्देश छैन। तलको तयार सन्देश थिच्नुहोस् वा फोन गर्नुहोस्।",
    "msg_quick_title": "पठाउन थिच्नुहोस् (टाइप गर्नु पर्दैन)",
    "msg_type_label": "वा छोटो सन्देश लेख्नुहोस्",
    "msg_send": "पठाउनुहोस्",
    "msg_closed": "यो अर्डर सकियो, त्यसैले नयाँ सन्देश पठाउन मिल्दैन। पढ्न भने सकिन्छ।",
    "msg_full": "यो अर्डरमा {n} सन्देश पुगिसके। कृपया फोन गर्नुहोस्।",
    "msg_you": "तपाईं",
    "msg_admin_btn": "यो अर्डरका सन्देश",
    "msg_admin_note": "तपाईंले पढेको कुरा गतिविधि लगमा लेखिन्छ।",
    "msg_q_ready": "उत्पादन तयार छ। लिन आउन सक्नुहुन्छ।",
    "msg_q_bringing_now": "म अहिले उत्पादन ल्याउँदैछु।",
    "msg_q_coming_now": "म अहिले लिन आउँदैछु।",
    "msg_q_late": "म अलि ढिलो हुन्छु।",
    "msg_q_where_meet": "हामी कहाँ भेट्ने?",
    "msg_q_call_me": "कृपया मलाई फोन गर्नुहोस्।",
    "msg_q_ok": "हुन्छ, ठीक छ।",
    "msg_q_thanks": "धन्यवाद।",
    "upd_message": "{who} ले अर्डर {code} ({crop}) बारे सन्देश पठाउनुभयो।",
    "upd_open_messages": "सन्देश खोल्नुहोस्",
    "act_order_messages_read": "उजुरीका लागि अर्डरका सन्देश पढियो",
}
