import 'package:flutter/material.dart';
import 'package:go_router/go_router.dart';

import '../features/admin/admin_screens.dart';
import '../features/admin/more_screen.dart';
import '../features/admin/todo_screen.dart';
import '../features/guide/guide_screens.dart';
import '../features/guide/problem_screens.dart';
import '../features/guide/zone_guide.dart';
import '../features/home/home_screen.dart';
import '../features/home/update_targets.dart';
import '../features/inputs/input_screens.dart';
import '../features/listings/listing_widgets.dart';
import '../features/listings/listings_screens.dart';
import '../features/map/map_screen.dart';
import '../features/offers/offer_screens.dart';
import '../features/orders/orders_screens.dart';
import '../features/prices/price_dashboard.dart';
import '../features/profile/profile_screen.dart';
import '../features/shop/shop_screens.dart';

/// Which screens each role has, and which bottom tab each belongs to:
/// farmers and admins have 5 tabs, shop owners 4 (since 4 Dec 2026); a tab's main screen has the same id as the tab; any other screen opens inside its
/// tab with a Back arrow.
/// Status: Implemented (24 Nov 2026). Flutter is the only app since 2 Dec 2026 (supervisor approved; Streamlit removed).

typedef ScreenBuilder = Widget Function(BuildContext context, GoRouterState state);

class TabSpec {
  const TabSpec(this.id, this.icon, this.selectedIcon);
  final String id;
  final IconData icon;
  final IconData selectedIcon;
}

class ScreenSpec {
  const ScreenSpec(this.id, this.tab, this.builder);
  final String id;
  final String tab;
  final ScreenBuilder builder;
}

const Map<String, List<TabSpec>> tabsByRole = {
  'farmer': [
    TabSpec('home', Icons.home_outlined, Icons.home),
    TabSpec('sell', Icons.agriculture_outlined, Icons.agriculture),
    TabSpec('orders', Icons.inventory_2_outlined, Icons.inventory_2),
    TabSpec('guide', Icons.menu_book_outlined, Icons.menu_book),
    TabSpec('profile', Icons.person_outline, Icons.person),
  ],
  // Shop owner: 4 tabs since 4 Dec 2026 (the "Pay" tab only repeated the payments already on each order, and its name
  // suggested online payment; Payment history now opens from Orders).
  'buyer': [
    TabSpec('home', Icons.home_outlined, Icons.home),
    TabSpec('browse', Icons.shopping_basket_outlined, Icons.shopping_basket),
    TabSpec('orders', Icons.inventory_2_outlined, Icons.inventory_2),
    TabSpec('profile', Icons.person_outline, Icons.person),
  ],
  // Admin: "To do" (4 Dec 2026) holds every list to act on; it replaces the "Reports" tab (crop problems only).
  'admin': [
    TabSpec('home', Icons.home_outlined, Icons.home),
    TabSpec('todo', Icons.task_alt_outlined, Icons.task_alt),
    TabSpec('users', Icons.group_outlined, Icons.group),
    TabSpec('prices', Icons.show_chart, Icons.show_chart),
    TabSpec('more', Icons.more_horiz, Icons.more_horiz),
  ],
};

ScreenBuilder _page(Widget page) =>
    (context, state) => page;

/// Pages an update opens, each taking an id (`/home/order?id=...`); Proposed, 4 Dec 2026 (lib/features/home/
/// update_targets.dart). They sit on the Home tab, under Updates, so Back returns to the Updates list.
List<ScreenSpec> _updateTargets({required bool farmer}) {
  String id(GoRouterState state) => state.uri.queryParameters['id'] ?? '';
  return [
    ScreenSpec(
      'order',
      'home',
      (context, state) =>
          OrderDetailScreen(id: id(state), openMessages: state.uri.queryParameters['open'] == 'messages'),
    ),
    ScreenSpec('offer', 'home', (context, state) => OfferDetailScreen(id: id(state))),
    ScreenSpec('complaint', 'home', (context, state) => MyComplaintScreen(id: id(state))),
    if (farmer) ScreenSpec('input_request', 'home', (context, state) => InputRequestDetailScreen(id: id(state))),
  ];
}

final Map<String, List<ScreenSpec>> screensByRole = {
  'farmer': [
    ScreenSpec('home', 'home', _page(const HomeScreen())),
    ScreenSpec('prices', 'home', _page(const PricesTabs())),
    ScreenSpec('nearby_shops', 'home', _page(const FarmerNearbyShopsScreen())),
    ScreenSpec('map', 'home', _page(const NearbyMapScreen())),
    ScreenSpec('updates', 'home', _page(const UpdatesScreen())),
    ..._updateTargets(farmer: true),
    ScreenSpec('sell', 'sell', _page(const MyListingsScreen())),
    ScreenSpec('new_listing', 'sell', _page(const NewListingScreen())),
    ScreenSpec('orders', 'orders', _page(const OrdersScreen())),
    // Price offers / bargaining (Proposed, 3 Dec 2026).
    ScreenSpec('offers', 'orders', _page(const OffersScreen())),
    ScreenSpec('guide', 'guide', _page(const GuideHomeScreen())),
    ScreenSpec('guide_pick', 'guide', _page(const GuidePickScreen())),
    ScreenSpec(
      'guide_detail',
      'guide',
      (context, state) => GuideDetailScreen(crop: state.uri.queryParameters['crop'] ?? crops.first),
    ),
    // Diseases and pests from the Krishi Diary, tomato first (Proposed, 2 Dec 2026).
    ScreenSpec(
      'problems',
      'guide',
      (context, state) => CropProblemsScreen(crop: state.uri.queryParameters['crop'] ?? crops.first),
    ),
    ScreenSpec(
      'problem',
      'guide',
      (context, state) => CropProblemDetailScreen(id: state.uri.queryParameters['id'] ?? ''),
    ),
    ScreenSpec(
      'calculator',
      'guide',
      (context, state) =>
          CalculatorScreen(crop: state.uri.queryParameters['crop'], practice: state.uri.queryParameters['practice']),
    ),
    ScreenSpec('my_farm', 'guide', _page(const FarmScreen())),
    ScreenSpec('input_shops', 'guide', _page(const InputShopsScreen())),
    ScreenSpec('input_requests', 'guide', _page(const MyInputRequestsScreen())),
    ScreenSpec('report', 'guide', (context, state) => ReportScreen(crop: state.uri.queryParameters['crop'])),
    ScreenSpec('my_reports', 'guide', _page(const MyReportsScreen())),
    ScreenSpec('scan', 'guide', _page(const ScanScreen())),
    ScreenSpec('profile', 'profile', _page(const ProfileScreen())),
  ],
  'buyer': [
    ScreenSpec('home', 'home', _page(const HomeScreen())),
    ScreenSpec('prices', 'home', _page(const PricesTabs())),
    ScreenSpec('updates', 'home', _page(const UpdatesScreen())),
    ..._updateTargets(farmer: false),
    ScreenSpec('map', 'home', _page(const NearbyMapScreen())),
    // Crop guide and input shops for buyers too (read only; 26 Nov 2026).
    ScreenSpec('guide_pick', 'home', _page(const GuidePickScreen())),
    ScreenSpec(
      'guide_detail',
      'home',
      (context, state) => GuideDetailScreen(crop: state.uri.queryParameters['crop'] ?? crops.first),
    ),
    // Diseases and pests from the Krishi Diary, tomato first (Proposed, 2 Dec 2026).
    ScreenSpec(
      'problems',
      'home',
      (context, state) => CropProblemsScreen(crop: state.uri.queryParameters['crop'] ?? crops.first),
    ),
    ScreenSpec(
      'problem',
      'home',
      (context, state) => CropProblemDetailScreen(id: state.uri.queryParameters['id'] ?? ''),
    ),
    ScreenSpec(
      'calculator',
      'home',
      (context, state) =>
          CalculatorScreen(crop: state.uri.queryParameters['crop'], practice: state.uri.queryParameters['practice']),
    ),
    ScreenSpec('input_shops', 'home', _page(const InputShopsScreen())),
    // ?show=near opens the Near me tab (Home's "Near my shop" tile, 4 Dec 2026)
    ScreenSpec('browse', 'browse', (context, state) => BrowseScreen(near: state.uri.queryParameters['show'] == 'near')),
    ScreenSpec('orders', 'orders', _page(const OrdersScreen())),
    // Price offers / bargaining (Proposed, 3 Dec 2026).
    ScreenSpec('offers', 'orders', _page(const OffersScreen())),
    ScreenSpec('pay', 'orders', _page(const PayScreen())), // Payment history, from Orders (was a tab until 4 Dec 2026)
    ScreenSpec('profile', 'profile', _page(const ProfileScreen())),
  ],
  'admin': [
    ScreenSpec('home', 'home', _page(const HomeScreen())),
    // To do (4 Dec 2026): ?show=orders|complaints|crops|inputs picks the list shown first.
    ScreenSpec('todo', 'todo', (context, state) => AdminTodoScreen(show: state.uri.queryParameters['show'])),
    ScreenSpec('users', 'users', _page(const AdminUsersScreen())),
    ScreenSpec('prices', 'prices', _page(const AdminPricesScreen())),
    ScreenSpec('more', 'more', _page(const AdminMoreScreen())),
    ScreenSpec('guidance', 'more', _page(const AdminGuidanceScreen())),
    ScreenSpec('shops', 'more', _page(const AdminShopsScreen())),
    ScreenSpec('map', 'more', _page(const NearbyMapScreen())),
    // What farmers see in the crop guide and the input-shop list (26 Nov 2026).
    ScreenSpec('guide_pick', 'more', _page(const GuidePickScreen())),
    ScreenSpec(
      'guide_detail',
      'more',
      (context, state) => GuideDetailScreen(crop: state.uri.queryParameters['crop'] ?? crops.first),
    ),
    // Diseases and pests from the Krishi Diary, tomato first (Proposed, 2 Dec 2026).
    ScreenSpec(
      'problems',
      'more',
      (context, state) => CropProblemsScreen(crop: state.uri.queryParameters['crop'] ?? crops.first),
    ),
    ScreenSpec(
      'problem',
      'more',
      (context, state) => CropProblemDetailScreen(id: state.uri.queryParameters['id'] ?? ''),
    ),
    ScreenSpec(
      'calculator',
      'more',
      (context, state) =>
          CalculatorScreen(crop: state.uri.queryParameters['crop'], practice: state.uri.queryParameters['practice']),
    ),
    ScreenSpec('input_shops', 'more', _page(const InputShopsScreen())),
    ScreenSpec('activity', 'more', _page(const AdminActivityScreen())),
    ScreenSpec('profile', 'more', _page(const ProfileScreen())),
  ],
};

/// Open a screen by its id. Switches to the screen's tab if needed.
/// [params] become query parameters (for example a crop), read with GoRouterState.
void openScreen(BuildContext context, String screenId, {Map<String, String> params = const {}}) {
  context.goNamed(screenId, queryParameters: params);
}

/// Open a screen on top of the current one and wait until it is closed (to refresh a list afterwards).
Future<void> openScreenAndWait(BuildContext context, String screenId) async {
  await context.pushNamed(screenId);
}

/// Close the current screen (Back), or go to the tab's main screen when there is nothing to go back to.
void closeScreen(BuildContext context) {
  if (context.canPop()) {
    context.pop();
  } else {
    context.go('/home');
  }
}
