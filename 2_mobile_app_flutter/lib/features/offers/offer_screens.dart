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
import '../prices/price_dashboard.dart' show itemName;

/// Price offers (bargaining): a buyer offers a lower price; the farmer accepts, counters or declines; and so on.
/// Each side makes at most 3 offers; an offer with no answer for 48 hours ends. When one side accepts, the backend
/// makes an order at the agreed price. No money moves: it only agrees a price.
/// The rules live in the backend (1_backend_server/app/offer_rules.py); this screen only shows what it allows.
/// Status: Proposed (3 Dec 2026, the student's request; needs supervisor approval). Implemented.

const maxOffersEach = 3; // same as MAX_OFFERS_EACH in the backend

String _rs(AppState s, Object? v) => money(s, v);

/// Lowest first offer: half the listed price, rounded up to the paisa (as the backend checks it).
double minFirstOffer(double listed) => ((listed * 100 * 50 / 100).ceil()) / 100;

// ---------------------------------------------------------------- Kalimati reference

/// Today's Kalimati wholesale prices for [crop], clearly labelled as a Kathmandu wholesale reference and NOT the
/// farm-gate price in Ilam or Jhapa.
class KalimatiReference extends StatelessWidget {
  const KalimatiReference({super.key, required this.crop});

  final String crop;

  @override
  Widget build(BuildContext context) {
    final s = context.watch<AppState>();
    return KsLoad<Map<String, dynamic>>(
      load: () => s.api.getMap('/api/prices/latest', query: {'crop': crop}),
      builder: (context, data, _) {
        final items = (data['items'] as List? ?? const []).cast<Map<String, dynamic>>();
        return Container(
          padding: const EdgeInsets.all(12),
          decoration: BoxDecoration(
            color: const Color(0xFFEAF3FA),
            borderRadius: BorderRadius.circular(12),
            border: Border.all(color: const Color(0xFFCFE3F1)),
          ),
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              Row(
                children: [
                  const Icon(Icons.storefront_outlined, size: 18, color: Color(0xFF326E9B)),
                  const SizedBox(width: 6),
                  Expanded(
                    child: Text(
                      s.t('kal_ref_title'),
                      style: const TextStyle(fontWeight: FontWeight.w700, color: Color(0xFF326E9B)),
                    ),
                  ),
                ],
              ),
              const SizedBox(height: 6),
              if (items.isEmpty)
                Text(s.t('kal_ref_none'), style: const TextStyle(color: KsColors.muted))
              else
                for (final i in items.take(4))
                  Text(
                    s.t('kal_ref_line', {
                      'name': itemName(s, i),
                      'low': _rs(s, i['price_min']),
                      'high': _rs(s, i['price_max']),
                      'unit': s.unitLabel('${i['unit']}'),
                    }),
                  ),
              const SizedBox(height: 6),
              Text(
                s.t('kal_ref_note', {'date': '${data['price_date_bs'] ?? '-'}'}),
                style: const TextStyle(color: KsColors.muted, fontSize: 12.5),
              ),
            ],
          ),
        );
      },
    );
  }
}

// ---------------------------------------------------------------- make an offer (buyer)

/// Buyer: offer a lower price for a quantity on [item] (a listing). Returns true when the offer was sent.
Future<bool?> showOfferSheet(BuildContext context, Map<String, dynamic> item) => showModalBottomSheet<bool>(
  context: context,
  isScrollControlled: true,
  useSafeArea: true,
  showDragHandle: true,
  builder: (c) => Padding(
    padding: EdgeInsets.only(bottom: MediaQuery.viewInsetsOf(c).bottom),
    child: _OfferForm(item: item),
  ),
);

class _OfferForm extends StatefulWidget {
  const _OfferForm({required this.item});

  final Map<String, dynamic> item;

  @override
  State<_OfferForm> createState() => _OfferFormState();
}

class _OfferFormState extends State<_OfferForm> {
  late final double listed = asDouble(widget.item['price_per_unit']);
  late final double remaining = asDouble(widget.item['quantity_remaining']);
  late final _qty = TextEditingController(text: formatNumber(remaining < 10 ? remaining : 10).replaceAll(',', ''));
  late final _price = TextEditingController();
  final _note = TextEditingController();
  bool _busy = false;
  String? _error;

  double get _q => double.tryParse(_qty.text.trim()) ?? 0;
  double get _p => double.tryParse(_price.text.trim()) ?? 0;

  Future<void> _send() async {
    final s = context.read<AppState>();
    final low = minFirstOffer(listed);
    if (_q <= 0 || _q > remaining) {
      setState(() => _error = s.t('offer_bad_qty', {'max': formatNumber(remaining)}));
      return;
    }
    if (_p < low || _p >= listed) {
      setState(() => _error = s.t('offer_bad_price', {'low': _rs(s, low), 'high': _rs(s, listed - 0.01)}));
      return;
    }
    setState(() {
      _busy = true;
      _error = null;
    });
    try {
      final r =
          await s.api.post('/api/offers', {
                'listing_id': widget.item['id'],
                'quantity': double.parse(_q.toStringAsFixed(2)),
                'price': double.parse(_p.toStringAsFixed(2)),
                'note': _note.text.trim().isEmpty ? null : _note.text.trim(),
              })
              as Map<String, dynamic>;
      if (!mounted) return;
      showDone(context, s.t('offer_sent', {'code': r['code']}));
      Navigator.pop(context, true);
    } on ApiException catch (e) {
      if (mounted) setState(() => _error = errorText(s, e));
    } finally {
      if (mounted) setState(() => _busy = false);
    }
  }

  @override
  Widget build(BuildContext context) {
    final s = context.watch<AppState>();
    final item = widget.item;
    final unit = s.unitLabel(item['unit'] as String);
    return SingleChildScrollView(
      padding: const EdgeInsets.fromLTRB(20, 8, 20, 24),
      child: Column(
        mainAxisSize: MainAxisSize.min,
        crossAxisAlignment: CrossAxisAlignment.stretch,
        children: [
          Row(
            children: [
              CropBadge(item['crop'] as String, size: 44),
              const SizedBox(width: 12),
              Expanded(
                child: Text(
                  s.t('offer_sheet_title'),
                  style: const TextStyle(fontSize: 18, fontWeight: FontWeight.w800),
                ),
              ),
            ],
          ),
          const SizedBox(height: 8),
          Text(
            s.t('offer_listed', {'price': _rs(s, listed), 'unit': unit}),
            style: const TextStyle(fontWeight: FontWeight.w700),
          ),
          Text(
            s.t('offer_min', {'price': _rs(s, minFirstOffer(listed)), 'unit': unit}),
            style: const TextStyle(color: KsColors.muted, fontSize: 13),
          ),
          const SizedBox(height: 12),
          KalimatiReference(crop: item['crop'] as String),
          const SizedBox(height: 12),
          KsNumberField(controller: _qty, label: s.t('offer_qty', {'unit': unit})),
          const SizedBox(height: 12),
          TextField(
            controller: _price,
            keyboardType: const TextInputType.numberWithOptions(decimal: true),
            decoration: InputDecoration(labelText: s.t('offer_price', {'unit': unit})),
            onChanged: (_) => setState(() {}),
          ),
          if (_p > 0 && _q > 0)
            Padding(
              padding: const EdgeInsets.only(top: 6),
              child: Text(
                s.t('offer_total', {'amount': _rs(s, _p * _q)}),
                style: const TextStyle(fontWeight: FontWeight.w600),
              ),
            ),
          const SizedBox(height: 12),
          TextField(
            controller: _note,
            maxLength: 100,
            decoration: InputDecoration(labelText: s.t('offer_note')),
          ),
          KsNote(s.t('offer_no_money'), kind: KsKind.blue),
          const SizedBox(height: 8),
          if (_error != null)
            Padding(
              padding: const EdgeInsets.only(bottom: 8),
              child: Text(_error!, style: const TextStyle(color: KsColors.red)),
            ),
          FilledButton.icon(
            icon: const Icon(Icons.handshake_outlined),
            onPressed: _busy ? null : _send,
            label: Text(s.t('offer_send')),
          ),
        ],
      ),
    );
  }
}

// ---------------------------------------------------------------- my offers

class OffersScreen extends StatefulWidget {
  const OffersScreen({super.key});

  @override
  State<OffersScreen> createState() => _OffersScreenState();
}

class _OffersScreenState extends State<OffersScreen> {
  String _state = 'open';
  int _round = 0;

  void _refresh() => setState(() => _round++);

  @override
  Widget build(BuildContext context) {
    final s = context.watch<AppState>();
    return KsPage(
      refresh: true,
      title: s.t('offers_title'),
      body: KsLoad<Map<String, dynamic>>(
        key: ValueKey('offers-$_state-$_round'),
        load: () => s.api.getMap('/api/offers', query: {'state': _state, 'limit': 30}),
        builder: (context, data, reload) {
          final items = (data['items'] as List).cast<Map<String, dynamic>>();
          return KsBody(
            onRefresh: reload,
            maxWidth: 760,
            children: [
              Text(s.t('offers_help'), style: const TextStyle(color: KsColors.muted)),
              SegmentedButton<String>(
                segments: [
                  ButtonSegment(value: 'open', label: Text(s.t('offers_open'))),
                  ButtonSegment(value: 'closed', label: Text(s.t('offers_closed'))),
                ],
                selected: {_state},
                onSelectionChanged: (v) => setState(() => _state = v.first),
              ),
              if (items.isEmpty) KsNote(s.t(_state == 'open' ? 'offers_none_open' : 'offers_none'), kind: KsKind.blue),
              for (final o in items) OfferCard(offer: o, onChanged: _refresh),
            ],
          );
        },
      ),
    );
  }
}

/// A button for Orders and Home: "Price offers (2 waiting for you)".
class OffersButton extends StatelessWidget {
  const OffersButton({super.key, this.onBack});

  /// Called after the offers screen closes (Orders reloads, so the "waiting for you" count is fresh).
  final VoidCallback? onBack;

  @override
  Widget build(BuildContext context) {
    final s = context.watch<AppState>();
    return FutureBuilder<Map<String, dynamic>>(
      future: s.api.getMap('/api/offers', query: {'state': 'open', 'limit': 1}).catchError((_) => <String, dynamic>{}),
      builder: (context, snap) {
        final n = (snap.data?['waiting_for_me'] as num?)?.toInt() ?? 0;
        return OutlinedButton.icon(
          icon: Badge(isLabelVisible: n > 0, label: Text('$n'), child: const Icon(Icons.handshake_outlined)),
          label: Text(n > 0 ? s.t('offers_btn_waiting', {'n': n}) : s.t('offers_btn')),
          onPressed: () async {
            await openScreenAndWait(context, 'offers');
            onBack?.call();
          },
        );
      },
    );
  }
}

/// One bargain: the moves so far, whose turn it is, and the steps the person may take now.
class OfferCard extends StatelessWidget {
  const OfferCard({super.key, required this.offer, required this.onChanged});

  final Map<String, dynamic> offer;
  final VoidCallback onChanged;

  @override
  Widget build(BuildContext context) {
    final s = context.watch<AppState>();
    final o = offer;
    final unit = s.unitLabel(o['unit'] as String);
    final status = o['status'] as String;
    final side = o['my_side'] as String?;
    final other = side == 'farmer' ? o['buyer_name'] : o['farmer_name'];
    final names = {'buyer': o['buyer_name'], 'farmer': o['farmer_name']};
    final moves = (o['moves'] as List).cast<Map<String, dynamic>>();
    const muted = TextStyle(color: KsColors.muted, fontSize: 13);
    return KsCard(
      children: [
        KsTitleRow(
          leading: CropBadge(o['crop'] as String, size: 44),
          title:
              '${o['code']} · ${cropName(s, o['crop'] as String)}${o['variety'] != null ? ' · ${o['variety']}' : ''}',
          chipText: s.tOr('ofstatus_$status', status),
          status: const {'open': 'requested', 'agreed': 'accepted', 'declined': 'rejected'}[status] ?? 'cancelled',
          sub: side == null ? '${o['buyer_name']} → ${o['farmer_name']}' : s.t('offer_with', {'name': other}),
          // the other side's profile picture (Proposed, 4 Dec 2026)
          subLeading: side == null
              ? null
              : PersonAvatar(userId: (side == 'farmer' ? o['buyer_id'] : o['farmer_id']) as String?, name: '$other'),
        ),
        Text(
          s.t('offer_listed_line', {
            'qty': formatNumber(asDouble(o['quantity'])),
            'unit': unit,
            'price': _rs(s, o['listed_price']),
          }),
        ),
        for (final m in moves)
          Padding(
            padding: const EdgeInsets.only(top: 2),
            child: Row(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Icon(
                  m['by'] == 'buyer' ? Icons.storefront_outlined : Icons.agriculture_outlined,
                  size: 16,
                  color: KsColors.muted,
                ),
                const SizedBox(width: 6),
                Expanded(
                  child: Text.rich(
                    TextSpan(
                      children: [
                        TextSpan(
                          text: s.t('offer_move', {
                            'who': names[m['by']],
                            'role': s.t('hist_role_${m['by']}'),
                            'price': _rs(s, m['price']),
                            'unit': unit,
                          }),
                          style: const TextStyle(fontWeight: FontWeight.w600),
                        ),
                        if (m['note'] != null) TextSpan(text: ' · ${m['note']}', style: muted),
                      ],
                    ),
                  ),
                ),
              ],
            ),
          ),
        if (status == 'open' && o['expires_at'] != null)
          Text(
            o['can_answer'] == true
                ? s.t('offer_turn_mine', {'when': localTime(o['expires_at'])})
                : s.t('offer_turn_other', {
                    'name': side == null ? names[o['turn']] : other,
                    'when': localTime(o['expires_at']),
                  }),
            style: TextStyle(
              color: o['can_answer'] == true ? KsColors.greenDark : KsColors.muted,
              fontWeight: FontWeight.w600,
            ),
          ),
        if (o['end_note'] != null) Text(s.t('offer_end_note', {'note': o['end_note']}), style: muted),
        if (o['order_code'] != null) KsNote(s.t('offer_order_made', {'code': o['order_code']}), kind: KsKind.green),
        if (status == 'open' && side != null) _OfferActions(offer: o, onChanged: onChanged),
      ],
    );
  }
}

class _OfferActions extends StatelessWidget {
  const _OfferActions({required this.offer, required this.onChanged});

  final Map<String, dynamic> offer;
  final VoidCallback onChanged;

  @override
  Widget build(BuildContext context) {
    final s = context.watch<AppState>();
    final o = offer;
    final id = o['id'];
    final side = o['my_side'] as String;
    final unit = s.unitLabel(o['unit'] as String);
    final onTable = asDouble(o['price_on_table']);
    final left = (o['my_offers_left'] as num?)?.toInt() ?? 0;
    final buttons = <Widget>[];

    if (o['can_answer'] == true) {
      buttons.add(
        FilledButton.icon(
          icon: const Icon(Icons.check_circle_outline),
          label: Text(s.t('offer_accept', {'price': _rs(s, onTable)})),
          onPressed: () async {
            final qty = asDouble(o['quantity']);
            final ok = await confirmDialog(
              context,
              s.t('offer_accept_title'),
              s.t('offer_accept_body', {
                'qty': formatNumber(qty),
                'unit': unit,
                'price': _rs(s, onTable),
                'total': _rs(s, qty * onTable),
              }),
              confirm: s.t('offer_accept_yes'),
            );
            if (!ok || !context.mounted) return;
            try {
              final r = await s.api.post('/api/offers/$id/accept') as Map<String, dynamic>;
              if (context.mounted) showDone(context, s.t('offer_agreed', {'code': r['order_code']}));
              onChanged();
              s.ordersChanged(); // the Orders page shows the new order, wherever Price offers was opened from
            } on ApiException catch (e) {
              if (context.mounted) showFailed(context, e);
            }
          },
        ),
      );
      if (left > 0) {
        buttons.add(
          OutlinedButton.icon(
            icon: const Icon(Icons.swap_vert_rounded),
            label: Text(s.t('offer_counter')),
            onPressed: () async {
              final sent = await showModalBottomSheet<bool>(
                context: context,
                isScrollControlled: true,
                useSafeArea: true,
                showDragHandle: true,
                builder: (c) => Padding(
                  padding: EdgeInsets.only(bottom: MediaQuery.viewInsetsOf(c).bottom),
                  child: _CounterForm(offer: o),
                ),
              );
              if (sent == true) onChanged();
            },
          ),
        );
      }
    }
    buttons.add(
      OutlinedButton(
        onPressed: () async {
          final why = await askText(
            context,
            title: s.t(side == 'farmer' ? 'offer_decline' : 'offer_withdraw'),
            label: s.t('offer_end_reason'),
            maxLength: 100, // the backend keeps offer notes to 100 characters (offer_rules.NOTE_MAX)
          );
          if (why == null || !context.mounted) return;
          final path = side == 'farmer' ? 'decline' : 'withdraw';
          if (await runAction(context, () => s.api.post('/api/offers/$id/$path', {'note': why.isEmpty ? null : why}))) {
            onChanged();
          }
        },
        child: Text(s.t(side == 'farmer' ? 'offer_decline' : 'offer_withdraw')),
      ),
    );

    return Column(
      crossAxisAlignment: CrossAxisAlignment.stretch,
      children: [
        if (o['can_answer'] == true && left == 0)
          Text(s.t('offer_no_moves_left'), style: const TextStyle(color: KsColors.muted, fontSize: 13)),
        Wrap(spacing: 8, runSpacing: 8, children: buttons),
      ],
    );
  }
}

/// A new price strictly between the two sides' last prices (the backend checks the same).
class _CounterForm extends StatefulWidget {
  const _CounterForm({required this.offer});

  final Map<String, dynamic> offer;

  @override
  State<_CounterForm> createState() => _CounterFormState();
}

class _CounterFormState extends State<_CounterForm> {
  final _price = TextEditingController();
  final _note = TextEditingController();
  bool _busy = false;
  String? _error;

  double _last(String side) {
    final moves = (widget.offer['moves'] as List).cast<Map<String, dynamic>>();
    for (final m in moves.reversed) {
      if (m['by'] == side) return asDouble(m['price']);
    }
    return side == 'farmer' ? asDouble(widget.offer['listed_price']) : 0;
  }

  Future<void> _send() async {
    final s = context.read<AppState>();
    final low = _last('buyer') + 0.01;
    final high = _last('farmer') - 0.01;
    final p = double.tryParse(_price.text.trim()) ?? 0;
    if (p < low || p > high) {
      setState(() => _error = s.t('offer_bad_price', {'low': _rs(s, low), 'high': _rs(s, high)}));
      return;
    }
    setState(() => _busy = true);
    try {
      await s.api.post('/api/offers/${widget.offer['id']}/counter', {
        'price': double.parse(p.toStringAsFixed(2)),
        'note': _note.text.trim().isEmpty ? null : _note.text.trim(),
      });
      if (!mounted) return;
      showDone(context, s.t('offer_counter_sent'));
      Navigator.pop(context, true);
    } on ApiException catch (e) {
      if (mounted) setState(() => _error = errorText(s, e));
    } finally {
      if (mounted) setState(() => _busy = false);
    }
  }

  @override
  Widget build(BuildContext context) {
    final s = context.watch<AppState>();
    final o = widget.offer;
    final unit = s.unitLabel(o['unit'] as String);
    return SingleChildScrollView(
      padding: const EdgeInsets.fromLTRB(20, 8, 20, 24),
      child: Column(
        mainAxisSize: MainAxisSize.min,
        crossAxisAlignment: CrossAxisAlignment.stretch,
        children: [
          Text(s.t('offer_counter'), style: const TextStyle(fontSize: 18, fontWeight: FontWeight.w800)),
          const SizedBox(height: 6),
          Text(
            s.t('offer_counter_range', {
              'low': _rs(s, _last('buyer')),
              'high': _rs(s, _last('farmer')),
              'unit': unit,
              'n': o['my_offers_left'],
            }),
          ),
          const SizedBox(height: 12),
          KalimatiReference(crop: o['crop'] as String),
          const SizedBox(height: 12),
          TextField(
            controller: _price,
            autofocus: true,
            keyboardType: const TextInputType.numberWithOptions(decimal: true),
            decoration: InputDecoration(labelText: s.t('offer_price', {'unit': unit})),
          ),
          const SizedBox(height: 12),
          TextField(
            controller: _note,
            maxLength: 100,
            decoration: InputDecoration(labelText: s.t('offer_note')),
          ),
          if (_error != null)
            Padding(
              padding: const EdgeInsets.only(bottom: 8),
              child: Text(_error!, style: const TextStyle(color: KsColors.red)),
            ),
          FilledButton(onPressed: _busy ? null : _send, child: Text(s.t('offer_send'))),
        ],
      ),
    );
  }
}
