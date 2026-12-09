"""Texts: simpler navigation for shop owners and admins (4 Dec 2026).

The student found some screens hard to reach. Shop owner: "Near my shop" on Home, a tappable "My shops" card and
page, Payment history from Orders (the "Pay" tab is gone). Admin: one "To do" tab with problem orders, complaints,
crop reports and input requests; More grouped into sections. Navigation only, no new feature.
Used by lib/features/home/home_screen.dart, lib/features/admin/todo_screen.dart, lib/features/admin/more_screen.dart
and lib/features/shop/shop_screens.dart.
Nepali is a FIRST DRAFT: a Nepali speaker must check it.
"""

EN = {
    # admin
    "tab_todo": "To do",
    "adm_todo_title": "To do",
    "adm_todo_orders": "Orders",
    "adm_todo_complaints": "Complaints",
    "adm_todo_crops": "Crop reports",
    "adm_todo_inputs": "Input requests",
    "adm_more_sec_info": "Information you publish",
    "adm_more_sec_preview": "See what users see",
    "adm_more_sec_records": "Records and account",
    "adm_more_view_guide": "Crop guide (as farmers see it)",
    "adm_more_view_shops": "Input shops (as farmers see them)",
    # shop owner
    "tile_near_shop": "Near my shop",
    "home_shops_more": "+{n} more",
    "home_see_all": "See all",
    "nearby_add_shop": "Add my shop to search around it",
}

NE = {
    # admin
    "tab_todo": "गर्नुपर्ने",
    "adm_todo_title": "गर्नुपर्ने काम",
    "adm_todo_orders": "अर्डर",
    "adm_todo_complaints": "उजुरी",
    "adm_todo_crops": "बाली रिपोर्ट",
    "adm_todo_inputs": "सामग्री अनुरोध",
    "adm_more_sec_info": "तपाईंले प्रकाशित गर्ने जानकारी",
    "adm_more_sec_preview": "प्रयोगकर्ताले देख्ने जस्तै हेर्नुहोस्",
    "adm_more_sec_records": "रेकर्ड र खाता",
    "adm_more_view_guide": "बाली गाइड (किसानले देख्ने जस्तै)",
    "adm_more_view_shops": "कृषि सामग्री पसल (किसानले देख्ने जस्तै)",
    # shop owner
    "tile_near_shop": "मेरो पसल नजिक",
    "home_shops_more": "+{n} अरू",
    "home_see_all": "सबै हेर्नुहोस्",
    "nearby_add_shop": "वरिपरि खोज्न मेरो पसल थप्नुहोस्",
}
