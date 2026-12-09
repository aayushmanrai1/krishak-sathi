import 'package:flutter/material.dart';
import 'package:provider/provider.dart';

import '../../i18n/numbers.dart';
import '../../state/app_state.dart';
import '../../theme.dart';
import '../../widgets/avatar.dart';
import '../../widgets/common.dart';
import '../../widgets/ks_widgets.dart';
import '../../widgets/ui.dart';
import '../../widgets/veg_art.dart';
import '../offers/offer_screens.dart';
import '../offers/trust_widgets.dart';

/// Shared by Browse, Near me and the buyer home.
const crops = ['tomato', 'potato', 'cauliflower', 'cabbage', 'green_beans'];
const listingUnits = ['kg', 'crate', 'quintal'];

String cropTitle(AppState s, Map<String, dynamic> item) {
  final variety = item['variety'];
  return '${cropName(s, item['crop'] as String)}'
      '${variety != null && '$variety'.isNotEmpty ? ' · $variety' : ''}';
}

/// One listing for sale. [extra] is drawn inside the card (Near me: distance and Road distance).
class ListingCard extends StatelessWidget {
  const ListingCard({super.key, required this.item, this.canOrder = false, this.extra, this.onOrdered});

  final Map<String, dynamic> item;
  final bool canOrder;
  final Widget? extra;
  final VoidCallback? onOrdered;

  @override
  Widget build(BuildContext context) {
    final s = context.watch<AppState>();
    final unit = s.unitLabel(item['unit'] as String);
    final price = formatNumber(asDouble(item['price_per_unit']));
    final left = formatNumber(asDouble(item['quantity_remaining']));
    final photos = (item['photo_ids'] as List?)?.cast<String>() ?? const [];
    final crop = item['crop'] as String;
    final approx = item['location_is_approximate'] == true;
    return KsCard(
      padding: EdgeInsets.zero,
      children: [
        // Swipe through all photos; each says when it was added (3 Dec 2026, Proposed).
        if (photos.isNotEmpty) ListingPhotos(item: item),
        Padding(
          padding: EdgeInsets.fromLTRB(16, photos.isEmpty ? 16 : 4, 16, 12),
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.stretch,
            children: KsBody.spacedList([
              Row(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  CropBadge(crop, size: 52, semanticLabel: cropName(s, crop)),
                  const SizedBox(width: 12),
                  Expanded(
                    child: Column(
                      crossAxisAlignment: CrossAxisAlignment.start,
                      children: [
                        Text(
                          cropTitle(s, item),
                          style: const TextStyle(fontSize: 17, fontWeight: FontWeight.w800, color: KsColors.ink),
                        ),
                        const SizedBox(height: 2),
                        Row(
                          children: [
                            // the farmer's profile picture, or initials (Proposed, 4 Dec 2026)
                            PersonAvatar(userId: item['farmer_id'] as String?, name: '${item['farmer_name']}', size: 20),
                            const SizedBox(width: 5),
                            Flexible(
                              child: Text(
                                '${item['farmer_name']}',
                                overflow: TextOverflow.ellipsis,
                                style: const TextStyle(color: KsColors.muted, fontSize: 13),
                              ),
                            ),
                          ],
                        ),
                        const SizedBox(height: 2),
                        FarmerStars(item: item), // the farmer's rating from buyers (3 Dec 2026, Proposed)
                      ],
                    ),
                  ),
                  const SizedBox(width: 8),
                  KsPriceTag(price: '${s.t('rs')} $price', unit: '/ $unit'),
                ],
              ),
              Wrap(
                spacing: 6,
                runSpacing: 6,
                children: [
                  KsInfoPill(Icons.inventory_2_outlined, '$left $unit'),
                  KsInfoPill(Icons.place_outlined, place(item) + (approx ? ' (${s.t('location_approx')})' : '')),
                  KsInfoPill(Icons.event_outlined, '${s.t('lbl_ready')}: ${item['ready_date']}'),
                ],
              ),
              if ((item['notes'] ?? '').toString().isNotEmpty)
                Text('${item['notes']}', style: const TextStyle(color: KsColors.muted, height: 1.35)),
              ?extra,
              ExpansionTile(
                tilePadding: EdgeInsets.zero,
                dense: true,
                title: Text(s.t('details'), style: const TextStyle(fontWeight: FontWeight.w600, fontSize: 14)),
                children: [
                  KsRows([
                    (s.t('lbl_farmer'), '${item['farmer_name']}'),
                    (s.t('lbl_location'), place(item) + (approx ? ' (${s.t('location_approx')})' : '')),
                    (s.t('lbl_available'), '$left $unit'),
                    (s.t('lbl_price'), '${s.t('rs')} $price / $unit'),
                    (s.t('lbl_ready'), '${item['ready_date']}'),
                  ]),
                  if (item['farmer_id'] != null) FarmerReputation(farmerId: '${item['farmer_id']}'),
                ],
              ),
              if (canOrder)
                asDouble(item['quantity_remaining']) < 0.01
                    ? Text(s.t('sold_out'), style: const TextStyle(color: KsColors.muted))
                    : Row(
                        children: [
                          Expanded(
                            child: FilledButton.icon(
                              icon: const Icon(Icons.shopping_basket_outlined),
                              label: Text(s.t('order_this')),
                              onPressed: () async {
                                final sent = await showOrderSheet(context, item);
                                if (sent == true) onOrdered?.call();
                              },
                            ),
                          ),
                          const SizedBox(width: 8),
                          // Bargaining (3 Dec 2026, Proposed): offer a lower price; the farmer answers.
                          Expanded(
                            child: OutlinedButton.icon(
                              icon: const Icon(Icons.handshake_outlined),
                              label: Text(s.t('offer_make')),
                              onPressed: () async {
                                final sent = await showOfferSheet(context, item);
                                if (sent == true) onOrdered?.call();
                              },
                            ),
                          ),
                        ],
                      ),
              if (canOrder && item['id'] != null)
                Align(
                  alignment: Alignment.centerLeft,
                  child: TextButton.icon(
                    style: TextButton.styleFrom(foregroundColor: KsColors.muted),
                    icon: const Icon(Icons.flag_outlined, size: 18),
                    label: Text(s.t('report_listing')),
                    onPressed: () => showReportSheet(
                      context,
                      kind: 'listing',
                      targetId: '${item['id']}',
                      title: s.t('report_listing'),
                    ),
                  ),
                ),
            ]),
          ),
        ),
      ],
    );
  }
}

/// Shows a form in a bottom sheet on phones and a dialog on wide screens.
Future<T?> showSheet<T>(BuildContext context, Widget child) {
  if (Bp.tablet(context)) {
    return showDialog<T>(
      context: context,
      builder: (c) => Dialog(
        child: ConstrainedBox(constraints: const BoxConstraints(maxWidth: 560, maxHeight: 720), child: child),
      ),
    );
  }
  return showModalBottomSheet<T>(
    context: context,
    isScrollControlled: true,
    useSafeArea: true,
    showDragHandle: true,
    builder: (c) => Padding(
      padding: EdgeInsets.only(bottom: MediaQuery.viewInsetsOf(c).bottom),
      child: child,
    ),
  );
}

/// Order a listing: 1. fill in, 2. review, 3. send (the farmer must still accept).
Future<bool?> showOrderSheet(BuildContext context, Map<String, dynamic> item) =>
    showSheet<bool>(context, _OrderForm(item: item));

class _OrderForm extends StatefulWidget {
  const _OrderForm({required this.item});

  final Map<String, dynamic> item;

  @override
  State<_OrderForm> createState() => _OrderFormState();
}

class _OrderFormState extends State<_OrderForm> {
  late final double remaining = asDouble(widget.item['quantity_remaining']);
  late final _qty = TextEditingController(text: formatNumber(remaining < 1 ? remaining : 1));
  final _note = TextEditingController();
  DateTime? _neededBy;
  bool _review = false;
  bool _busy = false;
  String? _error;

  double get _quantity => double.tryParse(_qty.text.trim()) ?? 0;

  void _toReview() {
    final s = context.read<AppState>();
    if (_quantity <= 0 || _quantity > remaining) {
      final label = s.t('order_qty', {'unit': s.unitLabel(widget.item['unit'] as String)});
      setState(() => _error = '$label (0.01–${formatNumber(remaining)})');
      return;
    }
    setState(() {
      _error = null;
      _review = true;
    });
  }

  Future<void> _send() async {
    final s = context.read<AppState>();
    setState(() => _busy = true);
    try {
      final result =
          await s.api.post('/api/orders', {
                'listing_id': widget.item['id'],
                'quantity': double.parse(_quantity.toStringAsFixed(2)),
                'needed_by': _neededBy == null ? null : isoDate(_neededBy!),
                'note': _note.text.trim().isEmpty ? null : _note.text.trim(),
              })
              as Map<String, dynamic>;
      if (!mounted) return;
      showDone(
        context,
        s.t('order_sent', {'code': result['code'], 'amount': formatNumber(asDouble(result['amount_due']))}),
      );
      Navigator.pop(context, true);
    } catch (e) {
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
    final total = _quantity * asDouble(item['price_per_unit']);
    return ListView(
      shrinkWrap: true,
      padding: const EdgeInsets.fromLTRB(20, 8, 20, 24),
      children: [
        Row(
          children: [
            CropBadge(item['crop'] as String, size: 44),
            const SizedBox(width: 12),
            Expanded(
              child: Text(cropTitle(s, item), style: const TextStyle(fontSize: 18, fontWeight: FontWeight.w800)),
            ),
          ],
        ),
        const SizedBox(height: 12),
        if (!_review) ...[
          KsNumberField(controller: _qty, label: s.t('order_qty', {'unit': unit})),
          const SizedBox(height: 12),
          KsDateField(
            label: s.t('order_needed_by'),
            value: _neededBy,
            first: DateTime.now(),
            onChanged: (d) => setState(() => _neededBy = d),
          ),
          const SizedBox(height: 12),
          TextField(
            controller: _note,
            maxLength: 300,
            decoration: InputDecoration(labelText: s.t('order_note')),
          ),
          const SizedBox(height: 8),
          FilledButton(onPressed: _toReview, child: Text(s.t('order_review'))),
        ] else ...[
          KsRows([
            (s.t('lbl_farmer'), '${item['farmer_name']}'),
            (s.t('lbl_vegetable'), cropName(s, item['crop'] as String)),
            (s.t('lbl_quantity'), '${formatNumber(_quantity)} $unit'),
            (s.t('lbl_price'), '${money(s, item['price_per_unit'])} / $unit'),
            (s.t('lbl_total'), money(s, total)),
            if (_neededBy != null) (s.t('lbl_needed'), isoDate(_neededBy!)),
          ]),
          const SizedBox(height: 12),
          KsNote(s.t('order_confirm_note'), title: s.t('order_confirm_title')),
          const SizedBox(height: 12),
          FilledButton(onPressed: _busy ? null : _send, child: Text(s.t('order_send'))),
          const SizedBox(height: 8),
          OutlinedButton(
            onPressed: _busy ? null : () => setState(() => _review = false),
            child: Text(s.t('order_edit')),
          ),
        ],
        if (_error != null)
          Padding(
            padding: const EdgeInsets.only(top: 10),
            child: Text(_error!, style: const TextStyle(color: KsColors.red)),
          ),
      ],
    );
  }
}
