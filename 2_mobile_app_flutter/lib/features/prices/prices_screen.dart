import 'package:flutter/material.dart';
import 'package:provider/provider.dart';

import '../../api/models.dart';
import '../../i18n/numbers.dart';
import '../../state/app_state.dart';
import '../../theme.dart';
import '../../widgets/common.dart';
import '../../widgets/ks_widgets.dart';
import 'price_dashboard.dart';

/// Market prices as a full screen. GET /api/prices/latest needs no login.
/// Status: Implemented. Phase 1 replaces the all-items list with the 5-crop dashboard + chart (views_prices.py).
class PricesScreen extends StatelessWidget {
  const PricesScreen({super.key});

  @override
  Widget build(BuildContext context) {
    final s = context.watch<AppState>();
    return KsPage(title: s.t('prices_title'), body: const PricesView());
  }
}

/// Latest Kalimati prices with search and pull-to-refresh. [header] is shown above the list.
class PricesView extends StatefulWidget {
  const PricesView({super.key, this.header});

  final Widget? header;

  @override
  State<PricesView> createState() => _PricesViewState();
}

class _PricesViewState extends State<PricesView> {
  late Future<LatestPrices> _future = _load();
  String _search = '';

  Future<LatestPrices> _load() => context.read<AppState>().api.latestPrices();

  Future<void> _reload() async {
    final next = _load();
    setState(() {
      _future = next;
    });
    try {
      await next;
    } catch (_) {
      // shown by the FutureBuilder
    }
  }

  // Also reload when the screen's Refresh button is pressed (RefreshScope in widgets/common.dart).
  RefreshSignal? _signal;
  void _onRefresh() => _reload();

  @override
  void didChangeDependencies() {
    super.didChangeDependencies();
    final signal = RefreshScope.of(context);
    if (signal != _signal) {
      _signal?.removeListener(_onRefresh);
      _signal = signal?..addListener(_onRefresh);
    }
  }

  @override
  void dispose() {
    _signal?.removeListener(_onRefresh);
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    final s = context.watch<AppState>();
    return FutureBuilder<LatestPrices>(
      future: _future,
      builder: (context, snap) {
        final children = <Widget>[if (widget.header != null) widget.header!];
        if (snap.connectionState != ConnectionState.done) {
          children.add(
            const Padding(
              padding: EdgeInsets.all(32),
              child: Center(child: CircularProgressIndicator()),
            ),
          );
        } else if (snap.hasError) {
          children.add(ErrorRetry(message: errorText(s, snap.error!), onRetry: _reload));
        } else {
          children.addAll(_pricesList(s, snap.data!));
        }
        return RefreshIndicator(
          onRefresh: _reload,
          child: ListView(
            physics: const AlwaysScrollableScrollPhysics(),
            padding: const EdgeInsets.fromLTRB(16, 12, 16, 24),
            children: [
              Center(
                child: ConstrainedBox(
                  constraints: const BoxConstraints(maxWidth: 900),
                  child: Column(crossAxisAlignment: CrossAxisAlignment.stretch, children: children),
                ),
              ),
            ],
          ),
        );
      },
    );
  }

  List<Widget> _pricesList(AppState s, LatestPrices prices) {
    if (prices.items.isEmpty) {
      return [
        Padding(
          padding: const EdgeInsets.all(24),
          child: Text(s.t('hero_prices_none'), textAlign: TextAlign.center),
        ),
      ];
    }
    final query = _search.trim().toLowerCase();
    // Search finds an item by its Nepali or English name, whichever language the app is in.
    final shown = query.isEmpty
        ? [...prices.items]
        : prices.items
              .where((p) => p.nameNe.toLowerCase().contains(query) || (p.nameEn ?? '').toLowerCase().contains(query))
              .toList();
    // In English the list is in English A–Z order (the backend sends it in Nepali order).
    if (s.language == 'en') {
      shown.sort((a, b) => _shownName(s, a).toLowerCase().compareTo(_shownName(s, b).toLowerCase()));
    }
    return [
      Text(s.t('prices_source'), style: const TextStyle(color: KsColors.muted, fontSize: 13)),
      if (prices.dateBs != null)
        Text(s.t('prices_date', {'date': prices.dateBs}), style: const TextStyle(fontWeight: FontWeight.w600)),
      const SizedBox(height: 8),
      if (prices.isStale) ...[KsNote(s.t('prices_stale'), icon: Icons.warning_amber), const SizedBox(height: 8)],
      KsNote(s.t('prices_note'), kind: KsKind.blue, icon: Icons.info_outline),
      const SizedBox(height: 12),
      TextField(
        decoration: InputDecoration(labelText: s.t('search_item'), prefixIcon: const Icon(Icons.search)),
        onChanged: (v) => setState(() => _search = v),
      ),
      const SizedBox(height: 12),
      if (shown.isEmpty)
        Padding(
          padding: const EdgeInsets.all(16),
          child: Text(s.t('no_match'), textAlign: TextAlign.center),
        ),
      if (shown.isNotEmpty) _PriceTable(items: shown),
    ];
  }
}

String _shownName(AppState s, PriceItem p) => s.language == 'en' && (p.nameEn ?? '').isNotEmpty ? p.nameEn! : p.nameNe;

/// Every Kalimati item as a table: dark header, then one row per item with alternating shading.
/// Redesigned 24 Nov 2026 (same style as the main-crops table). 3 Dec 2026 (Proposed): each item's change since its
/// own previous market day, and a star to keep it in the user's main crops (so it need not be searched again).
class _PriceTable extends StatelessWidget {
  const _PriceTable({required this.items});

  final List<PriceItem> items;

  @override
  Widget build(BuildContext context) {
    final s = context.watch<AppState>();
    const head = TextStyle(color: Colors.white, fontWeight: FontWeight.w700, fontSize: 12);
    return LayoutBuilder(
      builder: (context, box) {
        // On a narrow phone the Low–High column is left out to make room for the change.
        final showRange = box.maxWidth >= 420;
        Widget cells(Widget name, Widget range, Widget avg, Widget change) => Row(
          children: [
            Expanded(flex: 6, child: name),
            if (showRange)
              Expanded(
                flex: 4,
                child: Align(alignment: Alignment.centerRight, child: range),
              ),
            Expanded(
              flex: 3,
              child: Align(alignment: Alignment.centerRight, child: avg),
            ),
            Expanded(
              flex: 3,
              child: Align(alignment: Alignment.centerRight, child: change),
            ),
          ],
        );
        return Column(
          crossAxisAlignment: CrossAxisAlignment.stretch,
          children: [
            Text(
              s.t('pd_items_count', {'n': items.length}),
              style: const TextStyle(color: KsColors.muted, fontSize: 12),
            ),
            const SizedBox(height: 6),
            DecoratedBox(
              decoration: BoxDecoration(borderRadius: BorderRadius.circular(18), boxShadow: KsShadows.card),
              child: ClipRRect(
                borderRadius: BorderRadius.circular(18),
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.stretch,
                  children: [
                    Container(
                      decoration: const BoxDecoration(gradient: ksHeaderGradient),
                      padding: const EdgeInsets.fromLTRB(84, 10, 12, 10),
                      child: cells(
                        Text(s.t('pd_item'), style: head),
                        Text(s.t('pd_table_range'), style: head),
                        Text(s.t('pd_avg'), style: head),
                        Text(s.t('pd_table_change'), style: head),
                      ),
                    ),
                    for (var i = 0; i < items.length; i++)
                      // Tap a row: the item's own detail page, the same as a main crop's (4 Dec 2026).
                      Material(
                        color: i.isEven ? Colors.white : const Color(0xFFF5F9F5),
                        child: InkWell(
                          onTap: () => PriceItemPage.open(context, items[i].raw),
                          child: Padding(
                            padding: const EdgeInsets.fromLTRB(6, 6, 12, 6),
                            child: Row(
                              children: [
                                PickStar(pick: 'item:${items[i].itemKey}', compact: true),
                                const SizedBox(width: 4),
                                PickBadge(
                                  crop: items[i].cropGroup,
                                  label: _shownName(s, items[i]),
                                  size: 30,
                                  item: {'item_name_en': items[i].nameEn, 'item_name_ne': items[i].nameNe},
                                ),
                                const SizedBox(width: 8),
                                Expanded(
                                  child: cells(
                                    Column(
                                      crossAxisAlignment: CrossAxisAlignment.start,
                                      children: [
                                        // Kalimati's own English name in English (since 3 Dec 2026); Nepali when none.
                                        Text(
                                          _shownName(s, items[i]),
                                          style: const TextStyle(fontWeight: FontWeight.w600),
                                        ),
                                        Text(
                                          s.t('pd_per_unit', {'unit': s.unitLabel(items[i].unit)}),
                                          style: const TextStyle(color: KsColors.muted, fontSize: 11),
                                        ),
                                      ],
                                    ),
                                    Text('${formatNumber(items[i].min)}–${formatNumber(items[i].max)}'),
                                    Text(
                                      items[i].avg == null ? '–' : formatNumber(items[i].avg!),
                                      style: const TextStyle(fontWeight: FontWeight.w800, color: KsColors.green),
                                    ),
                                    Text(
                                      pctText(items[i].change),
                                      style: TextStyle(
                                        color: trendColour(trendOf(items[i].change)),
                                        fontWeight: FontWeight.w800,
                                        fontSize: 12.5,
                                      ),
                                    ),
                                  ),
                                ),
                              ],
                            ),
                          ),
                        ),
                      ),
                  ],
                ),
              ),
            ),
          ],
        );
      },
    );
  }
}
