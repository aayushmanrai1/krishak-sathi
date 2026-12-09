import 'package:flutter/material.dart';
import 'package:provider/provider.dart';
import 'package:url_launcher/url_launcher.dart';

import '../../api/api_client.dart';
import '../../i18n/numbers.dart';
import '../../state/app_state.dart';
import '../../theme.dart';
import '../../widgets/common.dart';
import '../../widgets/ks_widgets.dart';
import '../../widgets/ui.dart';
import '../listings/listing_widgets.dart';

/// Farm-input order REQUESTS (backend: app/routers/input_orders.py, rules: app/input_order_rules.py).
/// A farmer asks a shop from the input-shop directory for seed, compost ...; the admin passes it on by phone
/// (shops have no accounts) and keeps the status up to date. No prices or money in the app.
/// Status: PROPOSED, Implemented 25 Nov 2026.

const inputUnits = ['kg', 'g', 'packet', 'bag', 'litre', 'piece', 'bottle'];
const inputStatuses = ['requested', 'forwarded', 'ready', 'collected', 'not_available', 'cancelled'];

/// What the admin may change a request to (same table as the backend's ADMIN_TRANSITIONS).
const adminNext = {
  'requested': ['forwarded', 'not_available', 'cancelled'],
  'forwarded': ['ready', 'not_available', 'cancelled'],
  'ready': ['collected', 'cancelled'],
};
const _farmerCanCancel = {'requested', 'forwarded'};

/// Opens the request form for [shop] (a bottom sheet on phones, a dialog on wider screens).
/// Returns true when a request was sent.
Future<bool?> showInputRequestSheet(BuildContext context, Map<String, dynamic> shop) =>
    showSheet<bool>(context, _InputRequestForm(shop: shop));

class _ItemRow {
  final name = TextEditingController();
  final qty = TextEditingController();
  String unit = 'kg';
}

class _InputRequestForm extends StatefulWidget {
  const _InputRequestForm({required this.shop});

  final Map<String, dynamic> shop;

  @override
  State<_InputRequestForm> createState() => _InputRequestFormState();
}

class _InputRequestFormState extends State<_InputRequestForm> {
  final _rows = <_ItemRow>[];

  @override
  void initState() {
    super.initState();
    // Items worked out by the input calculator come in ready to send (25 Nov 2026).
    final draft = context.read<AppState>().inputDraft;
    for (final item in draft ?? const <Map<String, Object>>[]) {
      final row = _ItemRow()
        ..name.text = '${item['name']}'
        ..qty.text = formatNumber(asDouble(item['quantity'])).replaceAll(',', '')
        ..unit = inputUnits.contains(item['unit']) ? item['unit'] as String : 'kg';
      _rows.add(row);
    }
    if (_rows.isEmpty) _rows.add(_ItemRow());
  }

  final _note = TextEditingController();
  DateTime? _pickup;
  String? _error;
  bool _busy = false;

  Future<void> _send() async {
    final s = context.read<AppState>();
    final items = <Map<String, Object>>[];
    for (final r in _rows) {
      final name = r.name.text.trim();
      final qty = double.tryParse(r.qty.text.trim());
      if (name.isEmpty && r.qty.text.trim().isEmpty) continue; // an empty extra row
      if (name.length < 2 || qty == null || qty <= 0) {
        setState(() => _error = s.t('inp_need_item'));
        return;
      }
      items.add({'name': name, 'quantity': qty, 'unit': r.unit});
    }
    if (items.isEmpty) {
      setState(() => _error = s.t('inp_need_item'));
      return;
    }
    setState(() {
      _error = null;
      _busy = true;
    });
    try {
      final out =
          await s.api.post('/api/input-orders', {
                'shop_id': widget.shop['id'],
                'items': items,
                'pickup_by': _pickup == null ? null : isoDate(_pickup!),
                'note': _note.text.trim().isEmpty ? null : _note.text.trim(),
              })
              as Map<String, dynamic>;
      if (!mounted) return;
      s.setInputDraft(null);
      showDone(context, s.t('inp_sent', {'code': out['code']}));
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
    return ListView(
      shrinkWrap: true,
      padding: const EdgeInsets.fromLTRB(20, 8, 20, 24),
      children: KsBody.spacedList([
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
              child: Text(
                s.t('inp_form_title', {'shop': widget.shop['name']}),
                style: const TextStyle(fontSize: 18, fontWeight: FontWeight.w800, color: KsColors.forest),
              ),
            ),
          ],
        ),
        Text(s.t('inp_form_help'), style: const TextStyle(color: KsColors.muted, height: 1.35)),
        for (final (i, r) in _rows.indexed)
          Container(
            padding: const EdgeInsets.all(12),
            decoration: BoxDecoration(color: KsColors.background, borderRadius: BorderRadius.circular(14)),
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.stretch,
              children: [
                Row(
                  children: [
                    Expanded(
                      child: TextField(
                        controller: r.name,
                        decoration: InputDecoration(labelText: s.t('inp_item_name'), hintText: s.t('inp_item_hint')),
                      ),
                    ),
                    if (_rows.length > 1)
                      IconButton(
                        tooltip: s.t('inp_remove_item'),
                        icon: const Icon(Icons.close_rounded),
                        onPressed: () => setState(() => _rows.removeAt(i)),
                      ),
                  ],
                ),
                const SizedBox(height: 10),
                Row(
                  children: [
                    Expanded(
                      child: KsNumberField(controller: r.qty, label: s.t('inp_qty')),
                    ),
                    const SizedBox(width: 10),
                    Expanded(
                      child: KsDropdown<String>(
                        label: s.t('inp_unit'),
                        value: r.unit,
                        items: inputUnits,
                        itemLabel: (u) => s.t('inp_unit_$u'),
                        onChanged: (u) => setState(() => r.unit = u),
                      ),
                    ),
                  ],
                ),
              ],
            ),
          ),
        if (_rows.length < 10)
          OutlinedButton.icon(
            icon: const Icon(Icons.add_rounded),
            label: Text(s.t('inp_add_item')),
            onPressed: () => setState(() => _rows.add(_ItemRow())),
          ),
        KsDateField(
          label: s.t('inp_pickup'),
          value: _pickup,
          first: DateTime.now(),
          last: DateTime.now().add(const Duration(days: 120)),
          onChanged: (d) => setState(() => _pickup = d),
        ),
        TextField(
          controller: _note,
          maxLength: 300,
          decoration: InputDecoration(labelText: s.t('inp_note')),
        ),
        if (_error != null) KsNote(_error!, kind: KsKind.red),
        FilledButton.icon(
          icon: const Icon(Icons.send_rounded),
          label: Text(s.t('inp_send')),
          onPressed: _busy ? null : _send,
        ),
      ]),
    );
  }
}

/// Farmer: the requests I sent and where each one stands.
class MyInputRequestsScreen extends StatefulWidget {
  const MyInputRequestsScreen({super.key});

  @override
  State<MyInputRequestsScreen> createState() => _MyInputRequestsScreenState();
}

class _MyInputRequestsScreenState extends State<MyInputRequestsScreen> {
  int _round = 0;

  @override
  Widget build(BuildContext context) {
    final s = context.watch<AppState>();
    return KsPage(
      refresh: true,
      title: s.t('inp_my_title'),
      body: KsLoad<Map<String, dynamic>>(
        key: ValueKey('inp-$_round'),
        load: () => s.api.getMap('/api/input-orders', query: {'limit': 50}),
        builder: (context, data, reload) {
          final items = (data['items'] as List).cast<Map<String, dynamic>>();
          return KsBody(
            onRefresh: reload,
            children: [
              if (items.isEmpty) KsNote(s.t('inp_none'), kind: KsKind.blue),
              KsGrid(
                maxColumns: 2,
                children: [
                  for (final o in items) InputRequestCard(order: o, onChanged: () => setState(() => _round++)),
                ],
              ),
            ],
          );
        },
      ),
    );
  }
}

/// Admin: every request, filtered by status, with the next allowed steps.
class AdminInputRequestsScreen extends StatefulWidget {
  const AdminInputRequestsScreen({super.key});

  @override
  State<AdminInputRequestsScreen> createState() => _AdminInputRequestsScreenState();
}

class _AdminInputRequestsScreenState extends State<AdminInputRequestsScreen> {
  String _status = 'requested';
  int _round = 0;

  @override
  Widget build(BuildContext context) {
    final s = context.watch<AppState>();
    return KsPage(
      refresh: true,
      title: s.t('inp_title'),
      body: KsLoad<Map<String, dynamic>>(
        key: ValueKey('ainp-$_status-$_round'),
        load: () => s.api.getMap('/api/input-orders', query: {'limit': 100, 'status': _status}),
        builder: (context, data, reload) {
          final items = (data['items'] as List).cast<Map<String, dynamic>>();
          return KsBody(
            onRefresh: reload,
            children: [
              KsNote(s.t('inp_admin_help'), kind: KsKind.blue),
              KsDropdown<String>(
                label: s.t('inp_filter'),
                value: _status,
                items: const ['', ...inputStatuses],
                itemLabel: (v) => v.isEmpty ? s.t('inp_all') : s.t('inp_status_$v'),
                onChanged: (v) => setState(() => _status = v),
              ),
              if (items.isEmpty) KsNote(s.t('inp_admin_none'), kind: KsKind.gray),
              KsGrid(
                maxColumns: 2,
                children: [
                  for (final o in items)
                    InputRequestCard(order: o, admin: true, onChanged: () => setState(() => _round++)),
                ],
              ),
            ],
          );
        },
      ),
    );
  }
}

/// One request: shop, items, pick-up date, status, history, and the actions this person may take.
class InputRequestCard extends StatelessWidget {
  const InputRequestCard({super.key, required this.order, required this.onChanged, this.admin = false});

  final Map<String, dynamic> order;
  final VoidCallback onChanged;
  final bool admin;

  @override
  Widget build(BuildContext context) {
    final s = context.watch<AppState>();
    final status = order['status'] as String;
    final id = order['id'] as String;
    final items = (order['items'] as List).cast<Map<String, dynamic>>();
    final history = (order['history'] as List? ?? const []).cast<Map<String, dynamic>>();
    final shopPhone = order['shop_phone'] as String?;

    Future<void> setStatus(String next) async {
      String? note;
      if (next == 'not_available' || next == 'cancelled') {
        note = await askText(context, title: s.t('inp_set_$next'), label: s.t('inp_reason_needed'), minLength: 3);
        if (note == null) return;
      }
      if (!context.mounted) return;
      if (await runAction(
        context,
        () => s.api.post('/api/admin/input-orders/$id/status', {'status': next, 'note': note}),
      )) {
        onChanged();
      }
    }

    Future<void> cancel() async {
      final why = await askText(context, title: s.t('inp_cancel'), label: s.t('inp_cancel_reason'));
      if (why == null || !context.mounted) return;
      if (await runAction(
        context,
        () => s.api.post('/api/input-orders/$id/cancel', {'reason': why.isEmpty ? null : why}),
      )) {
        onChanged();
      }
    }

    return KsCard(
      children: [
        KsTitleRow(
          leading: Container(
            width: 48,
            height: 48,
            decoration: BoxDecoration(color: KsColors.amberBg, borderRadius: BorderRadius.circular(14)),
            child: const Icon(Icons.inventory_2_rounded, color: KsColors.gold),
          ),
          title: '${order['code']}',
          chipText: s.t('inp_status_$status'),
          status: status,
          sub: s.t('inp_shop_line', {'shop': order['shop_name'], 'district': order['shop_district']}),
        ),
        Wrap(
          spacing: 6,
          runSpacing: 6,
          children: [
            for (final it in items)
              KsInfoPill(
                Icons.grass_rounded,
                '${it['name']} · ${formatNumber(asDouble(it['quantity']))} ${s.t('inp_unit_${it['unit']}')}',
              ),
          ],
        ),
        if (order['pickup_by'] != null)
          Row(
            children: [
              const Icon(Icons.event_rounded, size: 18, color: KsColors.muted),
              const SizedBox(width: 6),
              Text(s.t('inp_pickup_line', {'date': order['pickup_by']})),
            ],
          ),
        if (order['note'] != null) Text('${order['note']}', style: const TextStyle(color: KsColors.muted)),
        if (order['status_note'] != null)
          KsNote(
            s.t('inp_status_note', {'note': order['status_note']}),
            kind: status == 'not_available' || status == 'cancelled' ? KsKind.red : KsKind.blue,
          ),
        if (admin)
          Row(
            children: [
              const Icon(Icons.person_rounded, size: 18, color: KsColors.green),
              const SizedBox(width: 6),
              Expanded(
                child: SelectableText(
                  s.t('inp_farmer_line', {'name': order['farmer_name'], 'phone': order['farmer_phone'] ?? '–'}),
                ),
              ),
            ],
          ),
        Text(s.t('inp_price_note'), style: const TextStyle(color: KsColors.muted, fontSize: 12.5)),
        Wrap(
          spacing: 8,
          runSpacing: 8,
          children: [
            if (shopPhone != null && (admin || status != 'cancelled'))
              OutlinedButton.icon(
                style: OutlinedButton.styleFrom(minimumSize: const Size(0, 44)),
                icon: const Icon(Icons.phone_rounded),
                label: Text(s.t('inp_call_shop')),
                onPressed: () => launchUrl(Uri(scheme: 'tel', path: shopPhone)),
              ),
            if (!admin && _farmerCanCancel.contains(status))
              OutlinedButton(
                style: OutlinedButton.styleFrom(minimumSize: const Size(0, 44), foregroundColor: KsColors.red),
                onPressed: cancel,
                child: Text(s.t('inp_cancel')),
              ),
            if (admin)
              for (final next in adminNext[status] ?? const <String>[])
                (next == 'not_available' || next == 'cancelled')
                    ? OutlinedButton(
                        style: OutlinedButton.styleFrom(minimumSize: const Size(0, 44), foregroundColor: KsColors.red),
                        onPressed: () => setStatus(next),
                        child: Text(s.t('inp_set_$next')),
                      )
                    : FilledButton(
                        style: FilledButton.styleFrom(minimumSize: const Size(0, 44)),
                        onPressed: () => setStatus(next),
                        child: Text(s.t('inp_set_$next')),
                      ),
          ],
        ),
        if (history.isNotEmpty)
          ExpansionTile(
            tilePadding: EdgeInsets.zero,
            dense: true,
            title: Text(s.t('inp_history'), style: const TextStyle(fontWeight: FontWeight.w600, fontSize: 14)),
            children: [
              KsRows([
                for (final h in history)
                  (localTime(h['at']), s.t('inp_status_${h['status']}') + (h['note'] == null ? '' : ' · ${h['note']}')),
              ]),
            ],
          ),
      ],
    );
  }
}
