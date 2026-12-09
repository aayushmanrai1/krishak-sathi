import 'package:flutter/material.dart';
import 'package:provider/provider.dart';

import '../../api/api_client.dart';
import '../../i18n/numbers.dart';
import '../../navigation/screens.dart';
import '../../state/app_state.dart';
import '../../theme.dart';
import '../../widgets/avatar.dart';
import '../../widgets/common.dart';
import '../../widgets/ks_widgets.dart';
import '../../widgets/ui.dart';
import '../../widgets/veg_art.dart';
import '../listings/listing_widgets.dart';
import '../map/map_screen.dart';
import '../prices/price_dashboard.dart';
import '../calls/in_app_call.dart';
import '../orders/order_messages.dart';
import '../orders/orders_screens.dart';
import '../shop/shop_screens.dart';
import 'update_targets.dart';
import '../../notify/phone_notifications.dart';
import '../../notify/update_watcher.dart';

/// Home for every role.
/// Status: Implemented (24 Nov 2026).
class HomeScreen extends StatelessWidget {
  const HomeScreen({super.key});

  @override
  Widget build(BuildContext context) {
    final s = context.watch<AppState>();
    return switch (s.role) {
      'buyer' => const _BuyerHome(),
      'admin' => const _AdminHome(),
      _ => const _FarmerHome(),
    };
  }
}

/// A big shortcut tile on the home screen.
class _Tile extends StatelessWidget {
  const _Tile(this.label, this.icon, this.screen, [this.colour, this.show]);

  final String label;
  final IconData icon;
  final String screen;
  final Color? colour;

  /// Which part of the screen to open (for example the Near me tab, or one list of the admin's To do).
  final String? show;

  @override
  Widget build(BuildContext context) => KsActionTile(
    label: label,
    icon: icon,
    colour: colour,
    onTap: () => openScreen(context, screen, params: {'show': ?show}),
  );
}

/// Updates bell for the green header: white round button with the number of new updates.
class _Bell extends StatelessWidget {
  const _Bell();

  @override
  Widget build(BuildContext context) {
    final s = context.watch<AppState>();
    return FutureBuilder<Map<String, dynamic>>(
      future: s.api.getMap('/api/notifications'),
      builder: (context, snap) {
        final n = (snap.data?['unread'] as num?)?.toInt() ?? 0;
        return Tooltip(
          message: n > 0 ? s.t('upd_bell_new', {'n': n}) : s.t('upd_bell'),
          child: Material(
            color: const Color(0x26FFFFFF),
            shape: const CircleBorder(),
            child: InkWell(
              customBorder: const CircleBorder(),
              onTap: () => openScreen(context, 'updates'),
              child: Padding(
                padding: const EdgeInsets.all(10),
                child: Badge(
                  isLabelVisible: n > 0,
                  backgroundColor: KsColors.gold,
                  textColor: KsColors.forest,
                  label: Text('$n'),
                  child: const Icon(Icons.notifications_none_rounded, color: Colors.white),
                ),
              ),
            ),
          ),
        );
      },
    );
  }
}

/// The greeting circle: my profile picture (Proposed, 4 Dec 2026), or the first letters of my name when none is set.
class _Avatar extends StatelessWidget {
  const _Avatar(this.name);

  final String name;

  @override
  Widget build(BuildContext context) {
    final user = context.watch<AppState>().user;
    return KsAvatar(name: name, avatar: user?.avatar, userId: user?.id, size: 48, ring: true);
  }
}

/// Today's Kalimati prices for the user's main crops (the 5 crops unless they changed the list, 3 Dec 2026), as
/// small cards. Tapping one opens the price screen.
class _TodayPrices extends StatelessWidget {
  const _TodayPrices();

  @override
  Widget build(BuildContext context) {
    final s = context.watch<AppState>();
    return KsLoad<Map<String, dynamic>>(
      key: ValueKey(s.pricePicks.join('|')), // load again when the main crops change
      load: () => loadDashboard(s),
      builder: (context, data, _) {
        final cards = (data['crops'] as List).cast<Map<String, dynamic>>();
        final ok = cards.where((c) => c['status'] == 'ok').toList();
        final date = ok.isEmpty ? null : ok.first['price_date_bs'];
        return Column(
          crossAxisAlignment: CrossAxisAlignment.stretch,
          children: [
            KsSection(
              s.t('hero_prices'),
              action: TextButton.icon(
                onPressed: () => openScreen(context, 'prices'),
                icon: const Icon(Icons.show_chart_rounded, size: 18),
                label: Text(s.t('tile_prices')),
              ),
            ),
            if (date != null)
              Text(
                s.t('hero_prices_date', {'date': date}),
                style: const TextStyle(color: KsColors.muted, fontSize: 12.5),
              ),
            const SizedBox(height: 10),
            if (cards.isEmpty)
              KsNote(s.t('pd_no_picks'), kind: KsKind.gray)
            else if (ok.isEmpty)
              KsNote(s.t('hero_prices_none'), kind: KsKind.gray)
            else
              CropPriceStrip(cards: cards, onSelect: (_) => openScreen(context, 'prices')),
            if (data['includes_demo_data'] == true) ...[const SizedBox(height: 10), KsNote(s.t('demo_warning'))],
          ],
        );
      },
    );
  }
}

class _FarmerHome extends StatelessWidget {
  const _FarmerHome();

  @override
  Widget build(BuildContext context) {
    final s = context.watch<AppState>();
    return KsPage(
      refresh: true,
      title: s.t('app_name'),
      body: KsLoad<Map<String, dynamic>>(
        load: () => s.api.getMap('/api/orders/summary'),
        builder: (context, summary, reload) {
          final by = (summary['orders_by_status'] as Map?)?.cast<String, dynamic>() ?? const {};
          final waiting = ((by['accepted'] as num?) ?? 0) + ((by['delivered'] as num?) ?? 0);
          final requests = (by['requested'] as num?) ?? 0;
          return KsBody(
            onRefresh: reload,
            children: [
              _Greeting(
                sub: s.t('home_farmer_sub'),
                footer: requests > 0
                    ? _HeroAlert(
                        icon: Icons.inbox_rounded,
                        text: '${s.t('home_m_requests')}: $requests',
                        screen: 'orders',
                      )
                    : null,
              ),
              const _TodayPrices(),
              KsSection(s.t('home_need_today')),
              KsActionGrid(
                children: [
                  _Tile(s.t('tile_sell'), Icons.agriculture_rounded, 'new_listing', KsColors.green),
                  _Tile(s.t('tile_orders'), Icons.inventory_2_rounded, 'orders', KsColors.blue),
                  _Tile(s.t('tile_offers'), Icons.handshake_rounded, 'offers', const Color(0xFFC77A1A)), // 3 Dec 2026
                  _Tile(s.t('tile_report'), Icons.healing_rounded, 'report', KsColors.red),
                  _Tile(s.t('tile_guide'), Icons.menu_book_rounded, 'guide', const Color(0xFF8A5CC2)),
                  _Tile(s.t('tile_nearby'), Icons.storefront_rounded, 'nearby_shops', const Color(0xFFC77A1A)),
                  _Tile(s.t('map_title'), Icons.map_rounded, 'map', KsColors.blue),
                ],
              ),
              const MapHomeCard(),
              _MoneyCard(
                title: s.t('home_pending_pay'),
                amount: money(s, summary['total_balance']),
                line: asDouble(summary['total_balance']) == 0
                    ? s.t('home_pending_none') // nothing to receive: say so instead of "Rs 0 · 0 orders"
                    : s.t('home_pending_line', {
                        'amount': formatNumber(asDouble(summary['total_balance'])),
                        'n': waiting,
                      }),
              ),
              const RecentOrder(),
              _Tip(s.t('home_tip_farmer')),
            ],
          );
        },
      ),
    );
  }
}

/// A short line inside the green header that opens a screen ("New requests: 2").
class _HeroAlert extends StatelessWidget {
  const _HeroAlert({required this.icon, required this.text, required this.screen});

  final IconData icon;
  final String text;
  final String screen;

  @override
  Widget build(BuildContext context) => Material(
    color: Colors.white,
    borderRadius: BorderRadius.circular(14),
    child: InkWell(
      borderRadius: BorderRadius.circular(14),
      onTap: () => openScreen(context, screen),
      child: Padding(
        padding: const EdgeInsets.symmetric(horizontal: 12, vertical: 10),
        child: Row(
          children: [
            Icon(icon, color: KsColors.gold),
            const SizedBox(width: 10),
            Expanded(
              child: Text(
                text,
                style: const TextStyle(fontWeight: FontWeight.w700, color: KsColors.ink),
              ),
            ),
            const Icon(Icons.arrow_forward_rounded, color: KsColors.green, size: 20),
          ],
        ),
      ),
    ),
  );
}

/// Money still to receive or pay, with a wallet icon.
class _MoneyCard extends StatelessWidget {
  const _MoneyCard({required this.title, required this.amount, required this.line});

  final String title;
  final String amount;
  final String line;

  @override
  Widget build(BuildContext context) => KsCard(
    children: [
      Row(
        children: [
          Container(
            width: 48,
            height: 48,
            decoration: BoxDecoration(color: KsColors.amberBg, borderRadius: BorderRadius.circular(14)),
            child: const Icon(Icons.account_balance_wallet_rounded, color: KsColors.gold),
          ),
          const SizedBox(width: 12),
          Expanded(
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Text(
                  title,
                  style: const TextStyle(color: KsColors.muted, fontWeight: FontWeight.w600, fontSize: 13),
                ),
                Text(amount, style: const TextStyle(fontSize: 22, fontWeight: FontWeight.w800, letterSpacing: -0.4)),
                Text(line, style: const TextStyle(color: KsColors.muted, fontSize: 12.5)),
              ],
            ),
          ),
        ],
      ),
    ],
  );
}

class _Tip extends StatelessWidget {
  const _Tip(this.text);

  final String text;

  @override
  Widget build(BuildContext context) => Container(
    padding: const EdgeInsets.all(14),
    decoration: BoxDecoration(color: KsColors.mint, borderRadius: BorderRadius.circular(16)),
    child: Row(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        const Icon(Icons.lightbulb_outline_rounded, color: KsColors.green, size: 20),
        const SizedBox(width: 10),
        Expanded(
          child: Text(text, style: const TextStyle(color: KsColors.greenDark, height: 1.4, fontSize: 13.5)),
        ),
      ],
    ),
  );
}

class _Greeting extends StatelessWidget {
  const _Greeting({required this.sub, this.footer});

  final String sub;
  final Widget? footer;

  @override
  Widget build(BuildContext context) {
    final s = context.watch<AppState>();
    final name = s.user?.fullName ?? '';
    return KsHero(
      leading: _Avatar(name),
      label: s.t('role_${s.role}'),
      big: s.t('home_hello', {'name': name}),
      sub: sub,
      trailing: const _Bell(),
      footer: footer,
    );
  }
}

class _BuyerHome extends StatelessWidget {
  const _BuyerHome();

  @override
  Widget build(BuildContext context) {
    final s = context.watch<AppState>();
    return KsPage(
      refresh: true,
      title: s.t('app_name'),
      body: KsLoad<(List<Map<String, dynamic>>, Map<String, dynamic>, Map<String, dynamic>)>(
        load: () async {
          var shops = <Map<String, dynamic>>[]; // several shops per buyer (4 Dec 2026); the main one comes first
          try {
            shops = ((await s.api.getMap('/api/me/shops'))['items'] as List).cast<Map<String, dynamic>>();
          } on ApiException catch (e) {
            if (e.statusCode != 404) rethrow;
          }
          return (
            shops,
            await s.api.getMap('/api/orders/summary'),
            await s.api.getMap('/api/listings', query: {'limit': 3}),
          );
        },
        builder: (context, data, reload) {
          final (shops, summary, listings) = data;
          final shop = shops.firstOrNull;
          final by = (summary['orders_by_status'] as Map?)?.cast<String, dynamic>() ?? const {};
          final items = (listings['items'] as List).cast<Map<String, dynamic>>();
          final toConfirm = (by['delivered'] as num?) ?? 0;
          return KsBody(
            onRefresh: reload,
            children: [
              _Greeting(
                sub: s.t('home_buyer_sub'),
                footer: Column(
                  crossAxisAlignment: CrossAxisAlignment.stretch,
                  children: [
                    if (toConfirm > 0) ...[
                      _HeroAlert(
                        icon: Icons.local_shipping_rounded,
                        text: '${s.t('home_m_to_confirm_buyer')}: $toConfirm',
                        screen: 'orders',
                      ),
                      const SizedBox(height: 10),
                    ],
                    FilledButton.icon(
                      style: FilledButton.styleFrom(backgroundColor: Colors.white, foregroundColor: KsColors.green),
                      icon: const Icon(Icons.search_rounded),
                      label: Text(s.t('home_search_btn')),
                      onPressed: () => openScreen(context, 'browse'),
                    ),
                  ],
                ),
              ),
              // Today's Kalimati wholesale prices, so a shop owner can compare before ordering (put back 3 Dec 2026).
              const _TodayPrices(),
              // What a shop owner does most, right under today's prices (rearranged 4 Dec 2026: "Market prices" was
              // here twice, so its tile made way for "Near my shop"). Crop guide and input shops stay for buyers too
              // (26 Nov 2026).
              KsSection(s.t('home_need_today')),
              KsActionGrid(
                children: [
                  _Tile(s.t('tile_near_shop'), Icons.near_me_rounded, 'browse', KsColors.blue, 'near'),
                  _Tile(s.t('tile_offers'), Icons.handshake_rounded, 'offers', const Color(0xFFC77A1A)), // 3 Dec 2026
                  _Tile(s.t('guide_pick'), Icons.eco_rounded, 'guide_pick', KsColors.green),
                  _Tile(s.t('guide_shops'), Icons.storefront_rounded, 'input_shops', const Color(0xFF8A5CC2)),
                ],
              ),
              // My shops: tap to add or change them (was a card that could not be tapped, 4 Dec 2026).
              KsCard(
                key: const ValueKey('home-shops'),
                onTap: () => openMyShops(context, onClosed: reload),
                children: [
                  Row(
                    children: [
                      Container(
                        width: 44,
                        height: 44,
                        decoration: BoxDecoration(color: KsColors.mint, borderRadius: BorderRadius.circular(13)),
                        child: const Icon(Icons.storefront_rounded, color: KsColors.green),
                      ),
                      const SizedBox(width: 12),
                      Expanded(
                        child: KsTitleRow(
                          title: s.t('myshops_title'),
                          sub: shop == null
                              ? s.t('home_shop_missing')
                              : [
                                  '${shop['shop_name']} · ${place(shop)}',
                                  if (shops.length > 1) s.t('home_shops_more', {'n': shops.length - 1}),
                                ].join(' · '),
                        ),
                      ),
                      const Icon(Icons.chevron_right_rounded, color: KsColors.muted),
                    ],
                  ),
                ],
              ),
              const MapHomeCard(),
              KsSection(
                s.t('home_browse_title'),
                action: TextButton(onPressed: () => openScreen(context, 'browse'), child: Text(s.t('home_see_all'))),
              ),
              KsGrid(
                children: [
                  for (final item in items)
                    KsCard(
                      onTap: () => openScreen(context, 'browse'), // the full listing, with Order and Make an offer
                      children: [
                        Row(
                          children: [
                            CropBadge(item['crop'] as String, size: 48),
                            const SizedBox(width: 12),
                            Expanded(
                              child: KsTitleRow(title: listingTitle(s, item), sub: listingLine(s, item)),
                            ),
                            KsPriceTag(
                              price: '${s.t('rs')} ${formatNumber(asDouble(item['price_per_unit']))}',
                              unit: '/ ${s.unitLabel(item['unit'] as String)}',
                              big: false,
                            ),
                          ],
                        ),
                      ],
                    ),
                ],
              ),
              const RecentOrder(),
              _Tip(s.t('home_tip_buyer')),
            ],
          );
        },
      ),
    );
  }
}

class _AdminHome extends StatelessWidget {
  const _AdminHome();

  @override
  Widget build(BuildContext context) {
    final s = context.watch<AppState>();
    return KsPage(
      refresh: true,
      title: s.t('adm_home_title'),
      body: KsLoad<(Map<String, dynamic>, int, bool)>(
        load: () async {
          final stats = await s.api.getMap('/api/admin/stats');
          var newReports = 0;
          var stale = false;
          try {
            newReports =
                ((await s.api.getMap('/api/crop-reports', query: {'status': 'new', 'limit': 1}))['total'] as num)
                    .toInt();
          } on ApiException {
            // shown as zero
          }
          try {
            stale = (await s.api.getMap('/api/prices/dashboard'))['is_stale'] == true;
          } on ApiException {
            // not shown
          }
          return (stats, newReports, stale);
        },
        builder: (context, data, reload) {
          final (st, newReports, stale) = data;
          // Each note opens the list where it can be dealt with (4 Dec 2026).
          Widget note(String text, String screen, [String? show, KsKind kind = KsKind.amber]) => InkWell(
            borderRadius: BorderRadius.circular(14),
            onTap: () => openScreen(context, screen, params: {'show': ?show}),
            child: KsNote(text, kind: kind),
          );
          final notes = <Widget>[
            if ((st['deliveries_disputed'] as num) > 0)
              note(s.t('adm_att_disputes', {'n': st['deliveries_disputed']}), 'todo', 'disputed'),
            if (newReports > 0) note(s.t('adm_att_reports', {'n': newReports}), 'todo', 'crops'),
            if (((st['complaints_open'] as num?) ?? 0) > 0)
              note(s.t('adm_att_complaints', {'n': st['complaints_open']}), 'todo', 'complaints'),
            if ((st['orders_with_unpaid_balance'] as num) > 0)
              note(s.t('adm_att_unpaid', {'n': st['orders_with_unpaid_balance']}), 'todo', 'unpaid', KsKind.blue),
            if (stale) note(s.t('adm_att_stale'), 'prices'),
          ];
          Widget counts(String titleKey, IconData icon, Map<String, dynamic> m, String prefix) => KsCard(
            children: [
              Row(
                children: [
                  Icon(icon, color: KsColors.green, size: 20),
                  const SizedBox(width: 8),
                  // long Nepali titles wrap on a small phone (overflowed by 45 px, found 4 Dec 2026)
                  Expanded(
                    child: Text(s.t(titleKey), style: const TextStyle(fontWeight: FontWeight.w800, fontSize: 15)),
                  ),
                ],
              ),
              KsRows([for (final e in m.entries) (s.tOr('$prefix${e.key}', e.key), '${e.value}')]),
            ],
          );
          return KsBody(
            onRefresh: reload,
            children: [
              KsHero(
                leading: const BrandMark(size: 48, onDark: true),
                label: s.t('role_admin'),
                big: s.t('home_hello', {'name': s.user?.fullName ?? ''}),
                sub: s.t('home_admin_sub'),
              ),
              KsMetrics([
                KsMetric(
                  s.t('admin_m_suspended'),
                  '${st['suspended_users']}',
                  icon: Icons.block_rounded,
                  colour: KsColors.red,
                ),
                KsMetric(
                  s.t('admin_m_disputed'),
                  '${st['deliveries_disputed']}',
                  icon: Icons.gavel_rounded,
                  colour: KsColors.gold,
                ),
                KsMetric(
                  s.t('admin_m_unpaid'),
                  '${st['orders_with_unpaid_balance']}',
                  icon: Icons.receipt_long_rounded,
                  colour: KsColors.blue,
                ),
                KsMetric(
                  s.t('admin_m_outstanding'),
                  formatNumber(asDouble(st['total_outstanding'])),
                  icon: Icons.account_balance_wallet_rounded,
                  colour: KsColors.green,
                ),
              ]),
              KsSection(s.t('adm_attention')),
              if (notes.isEmpty) KsNote(s.t('adm_att_none'), kind: KsKind.green) else ...notes,
              // Shortcuts into the To do tab, each opening its own list (4 Dec 2026).
              KsActionGrid(
                children: [
                  _Tile(s.t('adm_open_monitor'), Icons.inventory_2_rounded, 'todo', KsColors.blue, 'orders'),
                  _Tile(s.t('adm_more_complaints'), Icons.flag_rounded, 'todo', const Color(0xFFC77A1A), 'complaints'),
                  _Tile(s.t('adm_open_reports'), Icons.healing_rounded, 'todo', KsColors.red, 'crops'),
                  _Tile(s.t('adm_more_inputs'), Icons.receipt_long_rounded, 'todo', const Color(0xFF8A5CC2), 'inputs'),
                  _Tile(s.t('adm_open_prices'), Icons.show_chart_rounded, 'prices', KsColors.green),
                ],
              ),
              KsGrid(
                children: [
                  KsCard(
                    children: [
                      Row(
                        children: [
                          const Icon(Icons.groups_rounded, color: KsColors.green, size: 20),
                          const SizedBox(width: 8),
                          Text(s.t('admin_users'), style: const TextStyle(fontWeight: FontWeight.w800, fontSize: 15)),
                        ],
                      ),
                      KsRows([
                        for (final e in (st['users_by_role'] as Map).cast<String, dynamic>().entries)
                          (s.tOr('role_${e.key}', e.key), '${e.value}'),
                      ]),
                    ],
                  ),
                  counts(
                    'admin_listings',
                    Icons.sell_rounded,
                    (st['listings_by_status'] as Map).cast<String, dynamic>(),
                    'status_',
                  ),
                  counts(
                    'admin_orders',
                    Icons.receipt_rounded,
                    (st['orders_by_status'] as Map).cast<String, dynamic>(),
                    'ostatus_',
                  ),
                ],
              ),
            ],
          );
        },
      ),
    );
  }
}

/// Used by Home: crop names for the price hero etc. come from the shared list.
List<String> get allCrops => crops;

/// Updates (bell): what the other side did on my orders and payments.
class UpdatesScreen extends StatelessWidget {
  const UpdatesScreen({super.key});

  static const kinds = {
    'requested',
    'accepted',
    'rejected',
    'cancelled',
    'delivered',
    'delivery_confirmed',
    'delivery_disputed',
    'delivery_settled',
    'completed',
    'payment_recorded',
    'payment_confirmed',
    'payment_rejected',
    'payment_voided',
    'input_forwarded',
    'input_ready',
    'input_collected',
    'input_not_available',
    'input_cancelled',
    // Price offers, warnings and complaint results (3 Dec 2026, Proposed)
    'offer_new',
    'offer_counter',
    'offer_declined',
    'offer_withdrawn',
    'offer_expired',
    'offer_ended',
    'price_agreed',
    'complaint_closed',
    'complaint_actioned',
    'warning',
    'listing_paused_admin',
    // A message from the other side on an order (Proposed, 3 Dec 2026): only the newest one per order.
    'message',
    // A call in the app that I did not pick up (Proposed, 3-4 Dec 2026).
    'call_missed',
  };

  @override
  Widget build(BuildContext context) {
    final s = context.watch<AppState>();
    return KsPage(
      refresh: true,
      title: s.t('upd_title'),
      body: KsLoad<Map<String, dynamic>>(
        load: () async {
          final data = await s.api.getMap('/api/notifications');
          if (((data['unread'] as num?) ?? 0) > 0) {
            try {
              await s.api.post('/api/notifications/seen');
            } on ApiException {
              // the marks stay; not important
            }
          }
          return data;
        },
        builder: (context, data, reload) {
          final items = (data['items'] as List).cast<Map<String, dynamic>>();
          final unread = (data['unread'] as num).toInt();
          return KsBody(
            maxWidth: 760,
            onRefresh: reload,
            children: [
              const PhoneNotificationsCard(),
              if (items.isEmpty) KsNote(s.t('upd_none'), kind: KsKind.blue),
              if (items.isNotEmpty) Text(s.t('upd_tap_hint'), style: const TextStyle(color: KsColors.muted)),
              for (final (i, item) in items.indexed)
                KsCard(
                  // Tap: open the order, offer, request or report it is about (Proposed, 4 Dec 2026).
                  // An update with no page of its own (a warning) does nothing.
                  onTap: switch (updateRoute(item, s.role)) {
                    final String route => () => openUpdateRoute(context, route),
                    null => null,
                  },
                  children: [
                    KsTitleRow(
                      title: updateText(s, item, kinds),
                      chipText: i < unread ? s.t('upd_new') : null,
                      status: i < unread ? 'pending' : 'active',
                      sub: localTime(item['at']),
                      leading: Icon(updateIcon('${item['kind']}'), color: KsColors.green),
                    ),
                    // A ready-made message is shown in the reader's own language.
                    if (item['quick'] != null)
                      Text(
                        s.tOr('msg_q_${item['quick']}', '${item['quick']}'),
                        style: const TextStyle(color: KsColors.muted),
                      )
                    else if (item['note'] != null)
                      Text('${item['note']}', style: const TextStyle(color: KsColors.muted)),
                    if (item['kind'] == 'call_missed' && item['order_id'] != null)
                      InAppCallButton(
                        orderId: '${item['order_id']}',
                        who: '${item['other_name']}',
                        orderCode: '${item['order_code']}',
                        crop: '${item['crop']}',
                        labelKey: 'call_back_btn',
                      ),
                    if (item['kind'] == 'message' && item['order_id'] != null)
                      Align(
                        alignment: Alignment.centerLeft,
                        child: OutlinedButton.icon(
                          icon: const Icon(Icons.chat_bubble_outline_rounded, size: 18),
                          label: Text(s.t('upd_open_messages')),
                          onPressed: () => showOrderMessages(
                            context,
                            orderId: '${item['order_id']}',
                            title: s.t('msg_title', {'who': item['other_name']}),
                          ),
                        ),
                      ),
                  ],
                ),
            ],
          );
        },
      ),
    );
  }
}

/// "Notifications on this phone" at the top of Updates: turn phone notifications on or off (Proposed, 4 Dec 2026).
/// Says plainly when this phone or browser cannot show them, and why.
class PhoneNotificationsCard extends StatelessWidget {
  const PhoneNotificationsCard({super.key});

  @override
  Widget build(BuildContext context) {
    final s = context.watch<AppState>();
    final w = context.watch<UpdateWatcher>();
    final permission = w.permission;
    if (permission == null) return const SizedBox.shrink();
    final on = w.running;
    final Widget body = switch (permission) {
      PhonePermission.unsupported => Text(s.t('pn_unsupported'), style: const TextStyle(color: KsColors.muted)),
      PhonePermission.needsHttps => Text(s.t('pn_need_https'), style: const TextStyle(color: KsColors.muted)),
      PhonePermission.denied => Text(s.t('pn_denied'), style: const TextStyle(color: KsColors.muted)),
      _ => Text(s.t(on ? 'pn_on' : 'pn_off'), style: const TextStyle(color: KsColors.muted)),
    };
    final canSwitch = permission == PhonePermission.granted || permission == PhonePermission.notAsked;
    return KsCard(
      children: [
        KsTitleRow(
          leading: Icon(
            on ? Icons.notifications_active_outlined : Icons.notifications_off_outlined,
            color: KsColors.green,
          ),
          title: s.t('pn_card_title'),
        ),
        body,
        if (canSwitch)
          Align(
            alignment: Alignment.centerLeft,
            child: on
                ? OutlinedButton(onPressed: w.turnOff, child: Text(s.t('pn_turn_off')))
                : FilledButton.icon(
                    icon: const Icon(Icons.notifications_active_outlined, size: 18),
                    label: Text(s.t('pn_turn_on')),
                    onPressed: w.turnOn,
                  ),
          ),
      ],
    );
  }
}

/// Shown on the login screen too: the reason a person was logged out.
class LoginNotice extends StatelessWidget {
  const LoginNotice({super.key});

  @override
  Widget build(BuildContext context) {
    final s = context.watch<AppState>();
    final notice = s.loginNotice;
    return notice == null ? const SizedBox.shrink() : KsNote(notice, icon: Icons.info_outline);
  }
}

/// Error text for snack bars (re-exported for screens that only import this file).
String errorLine(AppState s, Object e) => errorText(s, e);
