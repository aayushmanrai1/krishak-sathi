import 'package:flutter/material.dart';
import 'package:go_router/go_router.dart';
import 'package:provider/provider.dart';

import '../../i18n/numbers.dart';
import '../../state/app_state.dart';
import '../../theme.dart';
import '../../widgets/common.dart';
import '../../widgets/ks_widgets.dart';
import '../../widgets/ui.dart';
import '../inputs/input_screens.dart';
import '../offers/offer_screens.dart';
import '../orders/order_messages.dart';
import '../orders/orders_screens.dart';

/// Tap an update to open its page (Proposed, 4 Dec 2026, the student's request; needs supervisor approval).
///
/// Each update from /api/notifications has a `kind` and an `order_id`. Despite its name, `order_id` is the id of
/// whatever the update is about (see 1_backend_server/app/feed.py): an order, a price offer, an input request or
/// a complaint. [updateRoute] turns that into a page address; the pages that take an id are below.
/// The same address is put in a phone notification, so tapping the notification opens the same page.
/// Status: Implemented. Tested with screen tests (pretend backend) and by hand in a browser at phone size.

/// Updates about one order (its steps, payments, messages and missed calls).
const orderKinds = {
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
  'price_agreed',
  'message',
  'call_missed',
};

/// The page an update opens, as an address for the router (e.g. `/home/order?id=...`), or null when the update has
/// no page of its own (a warning: its text is already in the update). Only for farmers and buyers.
String? updateRoute(Map<String, dynamic> item, String role) {
  final kind = '${item['kind']}';
  final id = '${item['order_id'] ?? ''}';
  String page(String screen, [Map<String, String> extra = const {}]) =>
      Uri(path: '/home/$screen', queryParameters: {'id': id, ...extra}).toString();

  if (kind == 'listing_paused_admin') return role == 'farmer' ? '/sell' : null; // My listings shows the paused one
  if (id.isEmpty) return null;
  if (kind == 'message') return page('order', {'open': 'messages'});
  if (orderKinds.contains(kind)) return page('order');
  if (kind.startsWith('offer_')) return page('offer');
  if (kind.startsWith('input_')) return role == 'farmer' ? page('input_request') : null;
  if (kind == 'complaint_closed' || kind == 'complaint_actioned') return page('complaint');
  return null; // 'warning' and anything new the app does not know yet
}

/// Opens [route] from the Updates page. Pages on the Home tab are put on top, so Back returns to Updates; My listings
/// is a tab of its own, so the app switches to it.
void openUpdateRoute(BuildContext context, String route) {
  if (route.startsWith('/home/')) {
    context.push(route);
  } else {
    context.go(route);
  }
}

/// A small picture for each kind of update, so the list is easier to scan.
IconData updateIcon(String kind) {
  if (kind == 'message') return Icons.chat_bubble_outline_rounded;
  if (kind == 'call_missed') return Icons.phone_missed_outlined;
  if (kind.startsWith('payment_')) return Icons.payments_outlined;
  if (orderKinds.contains(kind)) return Icons.inventory_2_outlined;
  if (kind.startsWith('offer_')) return Icons.handshake_outlined;
  if (kind.startsWith('input_')) return Icons.storefront_outlined;
  if (kind.startsWith('complaint_')) return Icons.flag_outlined;
  if (kind == 'listing_paused_admin') return Icons.pause_circle_outline_rounded;
  if (kind == 'warning') return Icons.warning_amber_rounded;
  return Icons.info_outline_rounded;
}

/// Shown when the item is no longer in the list (removed, or older than the server keeps).
Widget _notFound(AppState s) => KsBody(maxWidth: 760, children: [KsNote(s.t('det_not_found'), kind: KsKind.blue)]);

/// One order, with the same card and buttons as on Orders. [openMessages]: open its messages at once
/// (from a "new message" update).
class OrderDetailScreen extends StatefulWidget {
  const OrderDetailScreen({super.key, required this.id, this.openMessages = false});

  final String id;
  final bool openMessages;

  @override
  State<OrderDetailScreen> createState() => _OrderDetailScreenState();
}

class _OrderDetailScreenState extends State<OrderDetailScreen> {
  int _round = 0;
  bool _messagesShown = false;

  @override
  Widget build(BuildContext context) {
    final s = context.watch<AppState>();
    return KsPage(
      refresh: true,
      title: s.t('det_order'),
      body: KsLoad<Map<String, dynamic>>(
        key: ValueKey('order-${widget.id}-$_round-${s.ordersRound}'),
        load: () => s.api.getMap('/api/orders/${Uri.encodeComponent(widget.id)}'),
        builder: (context, order, reload) {
          if (widget.openMessages && !_messagesShown) {
            _messagesShown = true;
            final who = s.role == 'farmer' ? order['buyer_name'] : order['farmer_name'];
            WidgetsBinding.instance.addPostFrameCallback((_) {
              if (context.mounted) {
                showOrderMessages(context, orderId: widget.id, title: s.t('msg_title', {'who': who}));
              }
            });
          }
          return KsBody(
            maxWidth: 760,
            onRefresh: reload,
            children: [OrderCard(order: order, onChanged: () => setState(() => _round++))],
          );
        },
      ),
    );
  }
}

/// One price offer, with the same card and buttons as on Price offers.
class OfferDetailScreen extends StatefulWidget {
  const OfferDetailScreen({super.key, required this.id});

  final String id;

  @override
  State<OfferDetailScreen> createState() => _OfferDetailScreenState();
}

class _OfferDetailScreenState extends State<OfferDetailScreen> {
  int _round = 0;

  @override
  Widget build(BuildContext context) {
    final s = context.watch<AppState>();
    return KsPage(
      refresh: true,
      title: s.t('det_offer'),
      body: KsLoad<Map<String, dynamic>>(
        key: ValueKey('offer-${widget.id}-$_round'),
        load: () => s.api.getMap('/api/offers/${Uri.encodeComponent(widget.id)}'),
        builder: (context, offer, reload) => KsBody(
          maxWidth: 760,
          onRefresh: reload,
          children: [OfferCard(offer: offer, onChanged: () => setState(() => _round++))],
        ),
      ),
    );
  }
}

/// Farmer: one input request. The server has no "one request" address, so this reads the farmer's list
/// (the newest 50) and shows the matching one.
class InputRequestDetailScreen extends StatefulWidget {
  const InputRequestDetailScreen({super.key, required this.id});

  final String id;

  @override
  State<InputRequestDetailScreen> createState() => _InputRequestDetailScreenState();
}

class _InputRequestDetailScreenState extends State<InputRequestDetailScreen> {
  int _round = 0;

  @override
  Widget build(BuildContext context) {
    final s = context.watch<AppState>();
    return KsPage(
      refresh: true,
      title: s.t('det_input'),
      body: KsLoad<Map<String, dynamic>>(
        key: ValueKey('input-${widget.id}-$_round'),
        load: () => s.api.getMap('/api/input-orders', query: {'limit': 50}),
        builder: (context, data, reload) {
          final match = (data['items'] as List).cast<Map<String, dynamic>>().where((o) => o['id'] == widget.id);
          if (match.isEmpty) return _notFound(s);
          return KsBody(
            maxWidth: 760,
            onRefresh: reload,
            children: [InputRequestCard(order: match.first, onChanged: () => setState(() => _round++))],
          );
        },
      ),
    );
  }
}

/// One of my reports (complaints) and whether the admin has looked at it. As on the server, the admin's reason
/// is not shown to the person who reported.
class MyComplaintScreen extends StatelessWidget {
  const MyComplaintScreen({super.key, required this.id});

  final String id;

  @override
  Widget build(BuildContext context) {
    final s = context.watch<AppState>();
    const muted = TextStyle(color: KsColors.muted, fontSize: 13);
    return KsPage(
      refresh: true,
      title: s.t('det_report'),
      body: KsLoad<Map<String, dynamic>>(
        load: () => s.api.getMap('/api/complaints/mine', query: {'limit': 50}),
        builder: (context, data, reload) {
          final match = (data['items'] as List).cast<Map<String, dynamic>>().where((c) => c['id'] == id);
          if (match.isEmpty) return _notFound(s);
          final c = match.first;
          final status = '${c['status']}';
          final kind = c['target_type'] == 'listing' ? 'listing' : '${c['target_role']}';
          return KsBody(
            maxWidth: 760,
            onRefresh: reload,
            children: [
              KsCard(
                children: [
                  KsTitleRow(
                    leading: Icon(
                      c['target_type'] == 'listing' ? Icons.inventory_2_outlined : Icons.person_outline,
                      color: KsColors.red,
                    ),
                    title: '${c['code']} · ${s.tOr('reason_${c['reason']}', '${c['reason']}')}',
                    chipText: s.tOr('cmpstatus_$status', status),
                    status: status == 'open' ? 'requested' : 'closed',
                    sub: s.t('cmp_about', {'name': c['target_name'], 'kind': s.tOr('cmp_kind_$kind', kind)}),
                  ),
                  if (c['note'] != null) Text('"${c['note']}"'),
                  if (c['order_code'] != null) Text(s.t('cmp_order', {'code': c['order_code']}), style: muted),
                  Text(s.t('det_report_sent', {'when': localTime(c['created_at'])}), style: muted),
                  if (c['resolved_at'] != null)
                    Text(s.t('det_report_reviewed', {'when': localTime(c['resolved_at'])}), style: muted),
                  KsNote(s.t(status == 'open' ? 'det_report_waiting' : 'det_report_done'), kind: KsKind.blue),
                ],
              ),
            ],
          );
        },
      ),
    );
  }
}

/// The crop's name in the reader's language, or '' for updates with no crop (input requests, complaints).
String updateCrop(AppState s, Object? crop) => '${crop ?? ''}'.isEmpty ? '' : cropName(s, '$crop');

/// The text of one update in the reader's language: used on the Updates page and in phone notifications.
String updateText(AppState s, Map<String, dynamic> item, Set<String> knownKinds) =>
    s.t(knownKinds.contains(item['kind']) ? 'upd_${item['kind']}' : 'upd_other', {
      'who': item['other_name'],
      'code': item['order_code'],
      'crop': updateCrop(s, item['crop']),
      'amount': item['amount'] == null ? '' : formatNumber(asDouble(item['amount'])),
      'unit': item['unit'] == null ? '' : s.unitLabel('${item['unit']}'), // price offers
      'kind': '${item['kind']}'.replaceAll('_', ' '),
    });
