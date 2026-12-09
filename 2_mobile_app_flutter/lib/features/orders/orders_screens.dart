import 'package:flutter/material.dart';
import 'package:flutter/services.dart';
import 'package:provider/provider.dart';
import 'package:url_launcher/url_launcher.dart';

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
import '../offers/offer_screens.dart';
import '../offers/trust_widgets.dart';
import '../calls/in_app_call.dart';
import 'order_messages.dart';

/// Orders and payments. The server decides what is allowed;
/// each card shows only the steps that make sense for your role and the order's status.
/// Status: Implemented (24 Nov 2026).

const orderStatuses = ['', 'requested', 'accepted', 'delivered', 'completed', 'rejected', 'cancelled'];
const payMethods = ['cash', 'bank_transfer', 'esewa', 'khalti', 'other'];

class OrdersScreen extends StatefulWidget {
  const OrdersScreen({super.key});

  @override
  State<OrdersScreen> createState() => _OrdersScreenState();
}

class _OrdersScreenState extends State<OrdersScreen> {
  String _status = '';
  int _round = 0;

  void _refresh() => setState(() => _round++);

  @override
  Widget build(BuildContext context) {
    final s = context.watch<AppState>();
    return KsPage(
      refresh: true,
      title: s.t('orders_title'),
      body: KsLoad<(Map<String, dynamic>, Map<String, dynamic>)>(
        key: ValueKey('orders-$_status-$_round-${s.ordersRound}'), // ordersRound: an agreed price offer
        load: () async => (
          await s.api.getMap('/api/orders/summary'),
          await s.api.getMap('/api/orders', query: {'limit': 30, 'status': _status}),
        ),
        builder: (context, data, reload) {
          final (summary, page) = data;
          final items = (page['items'] as List).cast<Map<String, dynamic>>();
          return KsBody(
            onRefresh: reload,
            children: [
              if (s.role != 'admin') OffersButton(onBack: _refresh), // bargaining (3 Dec 2026, Proposed)
              // Shop owners: payment history from here (it was its own "Pay" tab until 4 Dec 2026, which looked like
              // online payment; payments are records only).
              if (s.role == 'buyer')
                OutlinedButton.icon(
                  key: const ValueKey('orders-pay'),
                  icon: const Icon(Icons.receipt_long_rounded),
                  label: Text(s.t('payments_title')),
                  onPressed: () async {
                    await openScreenAndWait(context, 'pay');
                    _refresh();
                  },
                ),
              KsMetrics([
                KsMetric(s.t('order_amount', {'amount': ''}).split(':').first, money(s, summary['total_due'])),
                KsMetric(s.t('order_paid', {'paid': ''}).split(':').first, money(s, summary['total_paid'])),
                KsMetric(s.t('order_balance', {'balance': ''}).split(':').first, money(s, summary['total_balance'])),
              ]),
              KsDropdown<String>(
                label: s.t('ord_filter'),
                value: _status,
                items: orderStatuses,
                itemLabel: (v) => v.isEmpty ? s.t('ord_all') : s.tOr('ostatus_$v', v),
                onChanged: (v) => setState(() => _status = v),
              ),
              if (items.isEmpty) KsNote(s.t('no_orders'), kind: KsKind.blue),
              KsGrid(
                maxColumns: 2,
                children: [for (final o in items) OrderCard(order: o, onChanged: _refresh)],
              ),
            ],
          );
        },
      ),
    );
  }
}

/// One order with every step the current person may take.
class OrderCard extends StatelessWidget {
  const OrderCard({super.key, required this.order, required this.onChanged});

  final Map<String, dynamic> order;
  final VoidCallback onChanged;

  @override
  Widget build(BuildContext context) {
    final s = context.watch<AppState>();
    final role = s.role;
    final status = order['status'] as String;
    final unit = s.unitLabel(order['unit'] as String);
    final delivery = (order['delivery'] as Map?)?.cast<String, dynamic>() ?? const {};
    final other = role == 'farmer' ? order['buyer_name'] : order['farmer_name'];
    final phone = role == 'farmer' ? order['buyer_phone'] : order['farmer_phone'];
    return KsCard(
      children: [
        KsTitleRow(
          leading: CropBadge(order['crop'] as String, size: 48),
          title: '${order['code']} · ${cropName(s, order['crop'] as String)}',
          chipText: s.tOr('ostatus_$status', status),
          status: status,
          sub: s.t('order_with', {'name': other}),
          // the other side's profile picture (Proposed, 4 Dec 2026)
          subLeading: PersonAvatar(
            userId: (role == 'farmer' ? order['buyer_id'] : order['farmer_id']) as String?,
            name: '$other',
          ),
        ),
        Wrap(
          spacing: 6,
          runSpacing: 6,
          children: [
            KsInfoPill(
              Icons.scale_outlined,
              '${formatNumber(asDouble(order['quantity']))} $unit × ${money(s, order['price_per_unit'])}',
            ),
            if (order['needed_by'] != null) KsInfoPill(Icons.event_outlined, '${order['needed_by']}'),
          ],
        ),
        if (order['listed_price_per_unit'] != null)
          KsNote(
            s.t('ord_bargained', {
              'code': order['offer_code'] ?? '',
              'price': money(s, order['listed_price_per_unit']),
              'unit': unit,
            }),
            kind: KsKind.green,
            icon: Icons.handshake_outlined,
          ),
        if (order['note'] != null) _muted(s.t('ord_note', {'note': order['note']})),
        if (order['reason'] != null) _muted(s.t('ord_reason', {'reason': order['reason']})),
        if (order['delivered_quantity'] != null)
          Text(s.t('ord_delivered_qty', {'qty': formatNumber(asDouble(order['delivered_quantity'])), 'unit': unit})),
        if (delivery['disputed'] == true)
          KsNote(s.t('ord_disputed', {'note': delivery['dispute_note'] ?? ''}), icon: Icons.warning_amber),
        KsMetrics([
          KsMetric(s.t('order_amount', {'amount': ''}).split(':').first, money(s, order['amount_due'])),
          KsMetric(s.t('order_paid', {'paid': ''}).split(':').first, money(s, order['paid']), colour: KsColors.blue),
          KsMetric(
            s.t('order_balance', {'balance': ''}).split(':').first,
            money(s, order['balance']),
            colour: asDouble(order['balance']) > 0 ? KsColors.gold : KsColors.green,
          ),
        ]),
        if (asDouble(order['awaiting_confirmation']) > 0)
          _muted(s.t('ord_awaiting', {'amount': formatNumber(asDouble(order['awaiting_confirmation']))})),
        _muted(
          s.t('ord_pay_status', {'status': s.tOr('pay_${order['payment_status']}', '${order['payment_status']}')}),
        ),
        if (phone != null)
          Row(
            children: [
              const Icon(Icons.phone_rounded, size: 18, color: KsColors.green),
              const SizedBox(width: 8),
              Expanded(
                child: Text(
                  s.t(role == 'farmer' ? 'ord_phone_buyer' : 'ord_phone_farmer', {'phone': phone}),
                  style: const TextStyle(fontWeight: FontWeight.w600),
                ),
              ),
              // Tap to call (3 Dec 2026): the phone is shown only once the order is accepted.
              TextButton.icon(
                icon: const Icon(Icons.call_rounded, size: 18),
                label: Text(s.t('ord_call')),
                onPressed: () => launchUrl(Uri(scheme: 'tel', path: '$phone')),
              ),
            ],
          )
        else if (status == 'requested')
          _muted(s.t('ord_phone_hidden')),
        // Messages on the order (Proposed, 3 Dec 2026): open with the phone numbers; readable after completion.
        if ((role == 'farmer' || role == 'buyer') && const ['accepted', 'delivered', 'completed'].contains(status))
          OrderMessagesButton(orderId: '${order['id']}', who: '$other'),
        // Call inside the app (Proposed, 3-4 Dec 2026), next to the phone's own Call button, while the order is open.
        if ((role == 'farmer' || role == 'buyer') && const ['accepted', 'delivered'].contains(status))
          InAppCallButton(
            orderId: '${order['id']}',
            who: '$other',
            orderCode: '${order['code']}',
            crop: '${order['crop']}',
          ),
        _OrderActions(order: order, onChanged: onChanged),
        _History(order: order),
        if (role == 'farmer') _Reputation(buyerId: order['buyer_id'] as String),
        if (role == 'buyer' && order['farmer_id'] != null) FarmerReputation(farmerId: '${order['farmer_id']}'),
        if (role == 'farmer' || role == 'buyer') _ReportOther(order: order),
        if (const ['accepted', 'delivered', 'completed'].contains(status))
          PaymentsBlock(order: order, onChanged: onChanged),
      ],
    );
  }
}

Widget _muted(String text) => Text(text, style: const TextStyle(color: KsColors.muted, fontSize: 13));

class _OrderActions extends StatelessWidget {
  const _OrderActions({required this.order, required this.onChanged});

  final Map<String, dynamic> order;
  final VoidCallback onChanged;

  @override
  Widget build(BuildContext context) {
    final s = context.watch<AppState>();
    final role = s.role;
    final id = order['id'] as String;
    final status = order['status'] as String;
    final delivery = (order['delivery'] as Map?)?.cast<String, dynamic>() ?? const {};
    final buttons = <Widget>[];

    Future<void> act(String path, [Object? body]) async {
      if (await runAction(context, () => s.api.post(path, body))) onChanged();
    }

    Future<void> withReason(
      String titleKey,
      String path, {
      int min = 0,
      String labelKey = 'ord_reason_label',
      String field = 'reason',
    }) async {
      final why = await askText(context, title: s.t(titleKey), label: s.t(labelKey), minLength: min);
      if (why == null) return;
      await act(path, {field: why.isEmpty ? null : why});
    }

    if (role == 'farmer' && status == 'requested') {
      buttons.add(FilledButton(onPressed: () => act('/api/orders/$id/accept'), child: Text(s.t('ord_accept'))));
      buttons.add(
        OutlinedButton(
          onPressed: () => withReason('ord_reject', '/api/orders/$id/reject'),
          child: Text(s.t('ord_reject')),
        ),
      );
    }
    if ((status == 'requested' && role == 'buyer') || (status == 'accepted' && (role == 'buyer' || role == 'farmer'))) {
      buttons.add(
        OutlinedButton(
          onPressed: () => withReason('ord_cancel', '/api/orders/$id/cancel'),
          child: Text(s.t('ord_cancel')),
        ),
      );
    }
    if (role == 'buyer' && status == 'delivered' && delivery['confirmed_at'] == null && delivery['disputed'] != true) {
      buttons.add(
        FilledButton(
          onPressed: () => act('/api/orders/$id/delivery/confirm'),
          child: Text(s.t('ord_confirm_delivery')),
        ),
      );
      buttons.add(
        OutlinedButton(
          onPressed: () async {
            final note = await askText(
              context,
              title: s.t('ord_dispute_title'),
              label: s.t('ord_dispute_note'),
              minLength: 3,
              confirm: s.t('ord_dispute_btn'),
            );
            if (note != null) {
              await act('/api/orders/$id/delivery/dispute', {'note': note});
            }
          },
          child: Text(s.t('ord_dispute_title')),
        ),
      );
    }
    // The farmer rates the buyer after delivery (Baseline). The buyer rates the farmer once they confirmed the
    // vegetables arrived (Proposed, 3 Dec 2026). The backend checks the same (app/rating_rules.py).
    final canRate =
        (role == 'farmer' && (status == 'delivered' || status == 'completed')) ||
        (role == 'buyer' && (status == 'completed' || (status == 'delivered' && delivery['confirmed_at'] != null)));
    if (canRate) {
      // rated_by_me comes from the server (26 Nov 2026), so "Rate" is not offered again after logging in later
      if (s.ratedOrders.contains(id) || order['rated_by_me'] == true) {
        buttons.add(
          Row(
            mainAxisSize: MainAxisSize.min,
            children: [
              const Icon(Icons.star_rounded, color: KsColors.gold, size: 20),
              const SizedBox(width: 4),
              Flexible(
                child: Text(
                  s.t(role == 'buyer' ? 'rate_farmer_done' : 'rate_done'),
                  style: const TextStyle(color: KsColors.muted),
                ),
              ),
            ],
          ),
        );
      } else {
        buttons.add(
          OutlinedButton.icon(
            icon: const Icon(Icons.star_outline),
            label: Text(s.t(role == 'buyer' ? 'rate_farmer_title' : 'rate_title')),
            onPressed: () async {
              final rated = await showSheet<bool>(context, _RateForm(orderId: id));
              if (rated == true) onChanged();
            },
          ),
        );
      }
    }

    return Column(
      crossAxisAlignment: CrossAxisAlignment.stretch,
      children: [
        if (role == 'buyer' && status == 'accepted') _HandoverCode(order: order),
        if (role == 'farmer' && status == 'accepted') _DeliverForm(order: order, onChanged: onChanged),
        if (buttons.isNotEmpty)
          Wrap(
            spacing: 8,
            runSpacing: 8,
            children: [
              for (final b in buttons) ConstrainedBox(constraints: const BoxConstraints(minWidth: 120), child: b),
            ],
          ),
      ],
    );
  }
}

/// Buyer side: the 6-digit handover code, shown big, with the steps explained.
/// Changed 24 Nov 2026 after user testing: the code was confused with the order number (KS…).
class _HandoverCode extends StatelessWidget {
  const _HandoverCode({required this.order});

  final Map<String, dynamic> order;

  @override
  Widget build(BuildContext context) {
    final s = context.watch<AppState>();
    final orderCode = '${order['code']}';
    return KsLoad<Map<String, dynamic>>(
      load: () => s.api.getMap('/api/orders/${order['id']}/handover-code'),
      builder: (context, data, _) => Container(
        margin: const EdgeInsets.only(bottom: 8),
        padding: const EdgeInsets.all(14),
        decoration: BoxDecoration(
          color: KsColors.mint,
          borderRadius: BorderRadius.circular(12),
          border: Border.all(color: KsColors.line),
        ),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            Row(
              children: [
                const Icon(Icons.key_outlined, color: KsColors.greenDark),
                const SizedBox(width: 8),
                Expanded(
                  child: Text(
                    s.t('ho_buyer_title', {'code': orderCode}),
                    style: const TextStyle(fontWeight: FontWeight.w700, color: KsColors.greenDark),
                  ),
                ),
              ],
            ),
            const SizedBox(height: 10),
            Center(
              child: Container(
                padding: const EdgeInsets.symmetric(horizontal: 18, vertical: 8),
                decoration: BoxDecoration(color: Colors.white, borderRadius: BorderRadius.circular(10)),
                child: SelectableText(
                  '${data['code']}',
                  style: const TextStyle(
                    fontSize: 34,
                    fontWeight: FontWeight.w800,
                    letterSpacing: 8,
                    color: KsColors.greenDark,
                  ),
                ),
              ),
            ),
            const SizedBox(height: 10),
            Text(s.t('sec_handover_text')),
            const SizedBox(height: 4),
            Text(
              s.t('ho_not_order_no', {'code': orderCode}),
              style: const TextStyle(color: KsColors.muted, fontSize: 13),
            ),
            HandoverSteps(highlight: 2),
          ],
        ),
      ),
    );
  }
}

/// The three handover steps. [highlight] marks the step the person reading it does next.
class HandoverSteps extends StatelessWidget {
  const HandoverSteps({super.key, this.highlight});

  final int? highlight;

  @override
  Widget build(BuildContext context) {
    final s = context.watch<AppState>();
    return Material(
      type: MaterialType.transparency,
      child: Theme(
        data: Theme.of(context).copyWith(dividerColor: Colors.transparent),
        child: ExpansionTile(
          tilePadding: EdgeInsets.zero,
          childrenPadding: const EdgeInsets.only(bottom: 8),
          leading: const Icon(Icons.help_outline, color: KsColors.green),
          title: Text(s.t('ho_how_title'), style: const TextStyle(fontSize: 14, fontWeight: FontWeight.w600)),
          children: [
            for (var i = 1; i <= 3; i++)
              Padding(
                padding: const EdgeInsets.only(bottom: 8),
                child: Row(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    CircleAvatar(
                      radius: 12,
                      backgroundColor: i == highlight ? KsColors.green : KsColors.line,
                      child: Text(
                        '$i',
                        style: TextStyle(
                          fontSize: 12,
                          fontWeight: FontWeight.w700,
                          color: i == highlight ? Colors.white : KsColors.ink,
                        ),
                      ),
                    ),
                    const SizedBox(width: 10),
                    Expanded(
                      child: Text(
                        s.t('ho_step$i'),
                        style: TextStyle(fontWeight: i == highlight ? FontWeight.w600 : FontWeight.w400),
                      ),
                    ),
                  ],
                ),
              ),
          ],
        ),
      ),
    );
  }
}

/// Farmer side: record the delivery with the code the buyer reads out.
class _DeliverForm extends StatefulWidget {
  const _DeliverForm({required this.order, required this.onChanged});

  final Map<String, dynamic> order;
  final VoidCallback onChanged;

  @override
  State<_DeliverForm> createState() => _DeliverFormState();
}

class _DeliverFormState extends State<_DeliverForm> {
  late final _qty = TextEditingController(text: formatNumber(asDouble(widget.order['quantity'])).replaceAll(',', ''));
  final _code = TextEditingController();
  final _note = TextEditingController();
  String? _codeError;
  String? _qtyError;

  Future<void> _record() async {
    final s = context.read<AppState>();
    final code = _code.text.trim();
    final qty = double.tryParse(_qty.text.trim());
    setState(() {
      _codeError = RegExp(r'^\d{6}$').hasMatch(code) ? null : s.t('sec_handover_bad');
      _qtyError = qty == null || qty <= 0 ? s.t('field_required') : null;
    });
    if (_codeError != null || _qtyError != null) return;
    final ok = await runAction(
      context,
      () => s.api.post('/api/orders/${widget.order['id']}/deliver', {
        'quantity': double.parse(qty!.toStringAsFixed(2)),
        'note': _note.text.trim().isEmpty ? null : _note.text.trim(),
        'handover_code': code,
      }),
    );
    if (ok) widget.onChanged();
  }

  @override
  Widget build(BuildContext context) {
    final s = context.watch<AppState>();
    final unit = s.unitLabel(widget.order['unit'] as String);
    final orderCode = '${widget.order['code']}';
    return Padding(
      padding: const EdgeInsets.only(bottom: 8),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.stretch,
        children: [
          Text(s.t('ord_deliver_title'), style: const TextStyle(fontWeight: FontWeight.w700)),
          _muted(s.t('sec_handover_help')),
          HandoverSteps(highlight: 3),
          KsPair(
            TextField(
              controller: _qty,
              keyboardType: const TextInputType.numberWithOptions(decimal: true),
              decoration: InputDecoration(labelText: s.t('ord_deliver_qty', {'unit': unit}), errorText: _qtyError),
            ),
            TextField(
              controller: _code,
              keyboardType: TextInputType.number,
              inputFormatters: [FilteringTextInputFormatter.digitsOnly, LengthLimitingTextInputFormatter(6)],
              style: const TextStyle(fontSize: 18, letterSpacing: 4, fontWeight: FontWeight.w600),
              decoration: InputDecoration(
                labelText: s.t('ho_input'),
                hintText: '______',
                helperText: s.t('ho_input_help', {'code': orderCode}),
                helperMaxLines: 3,
                errorText: _codeError,
                errorMaxLines: 3,
                prefixIcon: const Icon(Icons.key_outlined),
              ),
            ),
          ),
          const SizedBox(height: 8),
          TextField(
            controller: _note,
            decoration: InputDecoration(labelText: s.t('ord_deliver_note')),
          ),
          const SizedBox(height: 8),
          FilledButton(onPressed: _record, child: Text(s.t('ord_deliver_btn'))),
        ],
      ),
    );
  }
}

class _RateForm extends StatefulWidget {
  const _RateForm({required this.orderId});

  final String orderId;

  @override
  State<_RateForm> createState() => _RateFormState();
}

class _RateFormState extends State<_RateForm> {
  int _stars = 5;
  final _comment = TextEditingController();

  Future<void> _save() async {
    final s = context.read<AppState>();
    try {
      await s.api.post('/api/orders/${widget.orderId}/rating', {
        'stars': _stars,
        'comment': _comment.text.trim().isEmpty ? null : _comment.text.trim(),
      });
      s.ratedOrders.add(widget.orderId);
      if (!mounted) return;
      showDone(context, s.t('rate_saved'));
      Navigator.pop(context, true);
    } on ApiException catch (e) {
      if (!mounted) return;
      if (e.statusCode == 409) {
        // Already rated (maybe on another device): not an error. Close the form and show "rated".
        s.ratedOrders.add(widget.orderId);
        showDone(context, errorText(s, e));
        Navigator.pop(context, true);
      } else {
        showFailed(context, e);
      }
    }
  }

  @override
  Widget build(BuildContext context) {
    final s = context.watch<AppState>();
    return ListView(
      shrinkWrap: true,
      padding: const EdgeInsets.fromLTRB(20, 8, 20, 24),
      children: [
        Text(
          s.t(s.role == 'buyer' ? 'rate_farmer_title' : 'rate_title'),
          style: const TextStyle(fontSize: 18, fontWeight: FontWeight.w700),
        ),
        const SizedBox(height: 8),
        Text(s.t('rate_stars')),
        Row(
          mainAxisAlignment: MainAxisAlignment.center,
          children: [
            for (var i = 1; i <= 5; i++)
              IconButton(
                tooltip: '$i',
                iconSize: 36,
                icon: Icon(i <= _stars ? Icons.star : Icons.star_border, color: Colors.amber.shade700),
                onPressed: () => setState(() => _stars = i),
              ),
          ],
        ),
        TextField(
          controller: _comment,
          maxLength: 300,
          decoration: InputDecoration(labelText: s.t('rate_comment')),
        ),
        FilledButton(onPressed: _save, child: Text(s.t('rate_btn'))),
      ],
    );
  }
}

/// "Report Sita Rai": the farmer reports the buyer, or the buyer the farmer (3 Dec 2026, Proposed).
class _ReportOther extends StatelessWidget {
  const _ReportOther({required this.order});

  final Map<String, dynamic> order;

  @override
  Widget build(BuildContext context) {
    final s = context.watch<AppState>();
    final farmerSide = s.role == 'farmer';
    final name = '${farmerSide ? order['buyer_name'] : order['farmer_name']}';
    final id = farmerSide ? order['buyer_id'] : order['farmer_id'];
    if (id == null) return const SizedBox.shrink();
    return Align(
      alignment: Alignment.centerLeft,
      child: TextButton.icon(
        style: TextButton.styleFrom(foregroundColor: KsColors.muted),
        icon: const Icon(Icons.flag_outlined, size: 18),
        label: Text(s.t('report_person', {'name': name})),
        onPressed: () => showReportSheet(
          context,
          kind: farmerSide ? 'buyer' : 'farmer',
          targetId: '$id',
          title: s.t('report_person', {'name': name}),
          orderId: '${order['id']}',
        ),
      ),
    );
  }
}

class _History extends StatelessWidget {
  const _History({required this.order});

  final Map<String, dynamic> order;

  @override
  Widget build(BuildContext context) {
    final s = context.watch<AppState>();
    final items = (order['history'] as List?)?.cast<Map<String, dynamic>>() ?? const [];
    if (items.isEmpty) return const SizedBox.shrink();
    return Theme(
      data: Theme.of(context).copyWith(dividerColor: Colors.transparent),
      child: ExpansionTile(
        tilePadding: EdgeInsets.zero,
        title: Text(s.t('hist_title')),
        children: [
          for (final h in items)
            ListTile(
              dense: true,
              contentPadding: EdgeInsets.zero,
              title: Text(
                s.t('hist_line', {
                  'when': localTime(h['at']),
                  'status': s.tOr('ostatus_${h['status']}', '${h['status']}'),
                  'role': s.tOr('hist_role_${h['by_role']}', '${h['by_role']}'),
                }),
              ),
              subtitle: h['note'] == null ? null : Text('${h['note']}'),
            ),
        ],
      ),
    );
  }
}

class _Reputation extends StatefulWidget {
  const _Reputation({required this.buyerId});

  final String buyerId;

  @override
  State<_Reputation> createState() => _ReputationState();
}

class _ReputationState extends State<_Reputation> {
  bool _open = false;

  @override
  Widget build(BuildContext context) {
    final s = context.watch<AppState>();
    return Column(
      crossAxisAlignment: CrossAxisAlignment.stretch,
      children: [
        SwitchListTile(
          contentPadding: EdgeInsets.zero,
          value: _open,
          title: Text(s.t('rep_show')),
          onChanged: (v) => setState(() => _open = v),
        ),
        if (_open)
          KsLoad<Map<String, dynamic>>(
            load: () => s.api.getMap('/api/buyers/${widget.buyerId}/reputation'),
            builder: (context, r, _) => Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Text(
                  r['average_stars'] == null
                      ? s.t('rep_none')
                      // no ★ character: the web font cannot draw it (3 Dec 2026)
                      : s.t('rep_avg', {'avg': formatNumber(asDouble(r['average_stars'])), 'n': r['ratings_count']}),
                ),
                _muted(s.t('rep_completed', {'n': r['orders_completed']})),
                _muted(s.t('rep_unpaid', {'n': r['orders_with_unpaid_balance']})),
                for (final c in (r['recent_comments'] as List? ?? const []).cast<Map<String, dynamic>>())
                  StarComment(c),
              ],
            ),
          ),
      ],
    );
  }
}

/// Payment records of one order, and the form to record a payment (records only; no money moves).
class PaymentsBlock extends StatefulWidget {
  const PaymentsBlock({super.key, required this.order, required this.onChanged, this.startOpen = false});

  final Map<String, dynamic> order;
  final VoidCallback onChanged;
  final bool startOpen;

  @override
  State<PaymentsBlock> createState() => _PaymentsBlockState();
}

class _PaymentsBlockState extends State<PaymentsBlock> {
  late bool _open = widget.startOpen;

  @override
  Widget build(BuildContext context) {
    final s = context.watch<AppState>();
    final order = widget.order;
    final id = order['id'] as String;
    return Column(
      crossAxisAlignment: CrossAxisAlignment.stretch,
      children: [
        SwitchListTile(
          contentPadding: EdgeInsets.zero,
          value: _open,
          title: Text(s.t('pay_show')),
          onChanged: (v) => setState(() => _open = v),
        ),
        if (_open)
          KsLoad<List<dynamic>>(
            load: () => s.api.getList('/api/orders/$id/payments'),
            builder: (context, list, reload) {
              final payments = list.cast<Map<String, dynamic>>();
              final open = asDouble(order['balance']) - asDouble(order['awaiting_confirmation']);
              return Column(
                crossAxisAlignment: CrossAxisAlignment.stretch,
                children: [
                  Text(s.t('pay_title'), style: const TextStyle(fontWeight: FontWeight.w700)),
                  if (payments.isEmpty) _muted(s.t('pay_none')),
                  for (final p in payments) _PaymentLine(payment: p, onChanged: widget.onChanged),
                  if (const ['accepted', 'delivered'].contains(order['status']))
                    open <= 0.001
                        ? _muted(s.t('pay_fully_covered'))
                        : _RecordPayment(order: order, open: open, onChanged: widget.onChanged),
                ],
              );
            },
          ),
      ],
    );
  }
}

class _PaymentLine extends StatelessWidget {
  const _PaymentLine({required this.payment, required this.onChanged});

  final Map<String, dynamic> payment;
  final VoidCallback onChanged;

  @override
  Widget build(BuildContext context) {
    final s = context.watch<AppState>();
    final p = payment;
    final line = s.t('pay_line', {
      'amount': formatNumber(asDouble(p['amount'])),
      'method': s.tOr('pay_method_${p['method']}', '${p['method']}'),
      'date': p['paid_on'],
    });
    return Padding(
      padding: const EdgeInsets.symmetric(vertical: 4),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.stretch,
        children: [
          Text('$line — ${s.tOr('pay_status_${p['status']}', '${p['status']}')}'),
          if (p['reference'] != null) _muted(s.t('pay_ref', {'ref': p['reference']})),
          if (p['reason'] != null) _muted(s.t('ord_reason', {'reason': p['reason']})),
          if (s.role == 'farmer' && p['status'] == 'recorded')
            Wrap(
              spacing: 8,
              runSpacing: 8,
              children: [
                FilledButton(
                  style: FilledButton.styleFrom(minimumSize: const Size(0, 44)),
                  onPressed: () async {
                    if (await runAction(context, () => s.api.post('/api/payments/${p['id']}/confirm'))) {
                      onChanged();
                    }
                  },
                  child: Text(s.t('pay_confirm')),
                ),
                OutlinedButton(
                  style: OutlinedButton.styleFrom(minimumSize: const Size(0, 44)),
                  onPressed: () async {
                    final why = await askText(
                      context,
                      title: s.t('pay_reject'),
                      label: s.t('pay_reject_reason'),
                      minLength: 3,
                    );
                    if (why == null || !context.mounted) return;
                    if (await runAction(
                      context,
                      () => s.api.post('/api/payments/${p['id']}/reject', {'reason': why}),
                    )) {
                      onChanged();
                    }
                  },
                  child: Text(s.t('pay_reject')),
                ),
              ],
            ),
        ],
      ),
    );
  }
}

class _RecordPayment extends StatefulWidget {
  const _RecordPayment({required this.order, required this.open, required this.onChanged});

  final Map<String, dynamic> order;
  final double open;
  final VoidCallback onChanged;

  @override
  State<_RecordPayment> createState() => _RecordPaymentState();
}

class _RecordPaymentState extends State<_RecordPayment> {
  late final _amount = TextEditingController(text: widget.open.toStringAsFixed(2));
  final _reference = TextEditingController();
  String _method = 'cash';
  DateTime _paidOn = DateTime.now();
  String? _error;

  Future<void> _save() async {
    final s = context.read<AppState>();
    final amount = double.tryParse(_amount.text.trim());
    if (amount == null || amount <= 0 || amount > widget.open + 0.001) {
      setState(() => _error = '${s.t('pay_amount')}: 0.01–${formatNumber(widget.open)}');
      return;
    }
    setState(() => _error = null);
    final ok = await runAction(
      context,
      () => s.api.post('/api/orders/${widget.order['id']}/payments', {
        'amount': double.parse(amount.toStringAsFixed(2)),
        'method': _method,
        'paid_on': isoDate(_paidOn),
        'reference': _reference.text.trim().isEmpty ? null : _reference.text.trim(),
      }),
    );
    if (ok) widget.onChanged();
  }

  @override
  Widget build(BuildContext context) {
    final s = context.watch<AppState>();
    return Column(
      crossAxisAlignment: CrossAxisAlignment.stretch,
      children: [
        const SizedBox(height: 8),
        Text(s.t('pay_record_title'), style: const TextStyle(fontWeight: FontWeight.w700)),
        _muted(s.t('pay_record_help')),
        const SizedBox(height: 8),
        KsPair(
          KsNumberField(controller: _amount, label: s.t('pay_amount')),
          KsDropdown<String>(
            label: s.t('pay_method'),
            value: _method,
            items: payMethods,
            itemLabel: (m) => s.tOr('pay_method_$m', m),
            onChanged: (m) => _method = m,
          ),
        ),
        const SizedBox(height: 8),
        KsPair(
          KsDateField(
            label: s.t('pay_date'),
            value: _paidOn,
            last: DateTime.now(),
            onChanged: (d) => setState(() => _paidOn = d ?? _paidOn),
          ),
          TextField(
            controller: _reference,
            maxLength: 60,
            decoration: InputDecoration(labelText: s.t('pay_reference'), counterText: ''),
          ),
        ),
        if (_error != null)
          Padding(
            padding: const EdgeInsets.only(top: 6),
            child: Text(_error!, style: const TextStyle(color: KsColors.red)),
          ),
        const SizedBox(height: 8),
        FilledButton(onPressed: _save, child: Text(s.t('pay_record_btn'))),
      ],
    );
  }
}

/// Buyer's Pay tab: every order that has (or can have) payments.
class PayScreen extends StatefulWidget {
  const PayScreen({super.key});

  @override
  State<PayScreen> createState() => _PayScreenState();
}

class _PayScreenState extends State<PayScreen> {
  int _round = 0;

  @override
  Widget build(BuildContext context) {
    final s = context.watch<AppState>();
    return KsPage(
      refresh: true,
      title: s.t('payments_title'),
      body: KsLoad<Map<String, dynamic>>(
        key: ValueKey('pay-$_round'),
        load: () => s.api.getMap('/api/orders', query: {'limit': 50}),
        builder: (context, page, reload) {
          final items = (page['items'] as List)
              .cast<Map<String, dynamic>>()
              .where((o) => const ['accepted', 'delivered', 'completed'].contains(o['status']))
              .toList();
          return KsBody(
            onRefresh: reload,
            children: [
              Text(s.t('payments_sub'), style: const TextStyle(color: KsColors.muted)),
              if (items.isEmpty) KsNote(s.t('payments_none'), kind: KsKind.blue),
              KsGrid(
                maxColumns: 2,
                children: [
                  for (final o in items)
                    KsCard(
                      children: [
                        KsTitleRow(
                          title: '${o['code']} · ${cropName(s, o['crop'] as String)}',
                          chipText: s.tOr('pay_${o['payment_status']}', '${o['payment_status']}'),
                          status: '${o['payment_status']}',
                          sub: money(s, o['amount_due']),
                        ),
                        Wrap(
                          spacing: 16,
                          children: [
                            Text(s.t('order_paid', {'paid': formatNumber(asDouble(o['paid']))})),
                            Text(s.t('order_balance', {'balance': formatNumber(asDouble(o['balance']))})),
                          ],
                        ),
                        PaymentsBlock(order: o, onChanged: () => setState(() => _round++)),
                      ],
                    ),
                ],
              ),
              KsNote(s.t('payments_note'), title: s.t('payments_note_title'), kind: KsKind.blue),
            ],
          );
        },
      ),
    );
  }
}

/// Used by the farmer and buyer homes: the newest order in one line.
class RecentOrder extends StatelessWidget {
  const RecentOrder({super.key});

  @override
  Widget build(BuildContext context) {
    final s = context.watch<AppState>();
    return Column(
      crossAxisAlignment: CrossAxisAlignment.stretch,
      children: [
        KsSection(s.t('home_recent_order')),
        const SizedBox(height: 10),
        KsLoad<Map<String, dynamic>>(
          load: () => s.api.getMap('/api/orders', query: {'limit': 1}),
          builder: (context, page, _) {
            final items = (page['items'] as List).cast<Map<String, dynamic>>();
            if (items.isEmpty) return _muted(s.t('home_no_orders'));
            final o = items.first;
            return KsCard(
              children: [
                KsTitleRow(
                  leading: CropBadge(o['crop'] as String),
                  title: '${o['code']} · ${cropName(s, o['crop'] as String)}',
                  chipText: s.tOr('ostatus_${o['status']}', '${o['status']}'),
                  status: '${o['status']}',
                  sub:
                      '${formatNumber(asDouble(o['quantity']))} ${s.unitLabel(o['unit'] as String)} · ${money(s, o['amount_due'])}',
                ),
              ],
            );
          },
        ),
      ],
    );
  }
}

/// Used by Browse and the buyer home.
String listingLine(AppState s, Map<String, dynamic> item) =>
    '${item['farmer_name']} · ${item['district']} · ${formatNumber(asDouble(item['quantity_remaining']))} ${s.unitLabel(item['unit'] as String)}';

String listingTitle(AppState s, Map<String, dynamic> item) => cropTitle(s, item);
