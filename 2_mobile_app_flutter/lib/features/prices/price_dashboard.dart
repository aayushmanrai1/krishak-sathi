import 'package:flutter/material.dart';
import 'package:provider/provider.dart';

import '../../i18n/numbers.dart';
import '../../i18n/strings.dart';
import '../../state/app_state.dart';
import '../../theme.dart';
import '../../widgets/common.dart';
import '../../widgets/item_art.dart';
import '../../widgets/ks_widgets.dart';
import '../../widgets/ui.dart';
import '../../widgets/veg_art.dart';
import '../listings/listing_widgets.dart';
import 'prices_screen.dart';

/// The 5-crop price dashboard, and the admin's price entry.
/// Status: Implemented (24 Nov 2026). Redesigned the same day after user testing, taking ideas from the
/// ShareHub app's market screens: a market summary with up/down counts, crop cards with price and change,
/// one crop in focus with a large price, a touchable trend chart with range buttons, and a colour-coded
/// table. Second pass the same evening: drawn vegetable pictures instead of emojis, softer cards, a
/// smooth chart line, and wider layouts on tablets and computers.
/// 3 Dec 2026: no combined crop price any more (it was an average of varieties, a number Kalimati never shows).
/// Every variety is shown with its exact Kalimati price; the chart follows the variety the user picks.
/// 3 Dec 2026: the Up / Down / Same / No data boxes can be tapped. Each opens the list of varieties in that
/// group (biggest change first); tapping one shows its price and chart below. Status: Implemented, Tested
/// (flutter test, pretend backend).

const _upBg = Color(0xFFE6F4EA);
const _downBg = Color(0xFFFCEAE7);
const _sameBg = Color(0xFFF1F4F1);

/// 'up', 'down', 'same' or 'none' for a change in percent (null when there is no earlier day).
String trendOf(Object? pct) {
  if (pct == null) return 'none';
  final v = asDouble(pct);
  if (v.abs() < 0.05) return 'same';
  return v > 0 ? 'up' : 'down';
}

Color trendColour(String t) => switch (t) {
  'up' => KsColors.green,
  'down' => KsColors.red,
  _ => KsColors.muted,
};

String pctText(Object? pct) {
  if (pct == null) return '–';
  final v = asDouble(pct);
  return '${v > 0 ? '+' : ''}${v.toStringAsFixed(1)}%';
}

/// Every Kalimati variety of a crop card, exactly as Kalimati printed it (3 Dec 2026: no combined crop price).
/// The backend sends them A–Z by Nepali name; with [language] 'en' they are put A–Z by the English name the reader sees.
List<Map<String, dynamic>> varietiesOf(Map<String, dynamic>? card, [String? language]) {
  final all = ((card?['items'] as List?) ?? const []).cast<Map<String, dynamic>>();
  if (language != 'en') return all;
  String key(Map<String, dynamic> v) => itemNameIn('en', v).toLowerCase();
  return [...all]..sort((a, b) => key(a).compareTo(key(b)));
}

/// The variety with [key], or the first variety in [language]'s order when none was chosen yet.
Map<String, dynamic>? pickVariety(Map<String, dynamic>? card, String? key, [String? language]) {
  final all = varietiesOf(card, language);
  if (all.isEmpty) return null;
  return all.firstWhere((v) => v['item_key'] == key, orElse: () => all.first);
}

/// A Kalimati item's name in the app's language: Kalimati's own English name (from its English price page) in English,
/// the Nepali name in Nepali, and the Nepali name when no English name is known yet (3 Dec 2026).
String itemName(AppState s, Map<String, dynamic> item) => itemNameIn(s.language, item);

String itemNameIn(String? language, Map<String, dynamic> item) {
  final english = item['item_name_en'] as String?;
  return language == 'en' && english != null && english.isNotEmpty ? english : '${item['item_name_ne']}';
}

/// "Rs 15–70": a crop's lowest and highest Kalimati price (both exact Kalimati numbers).
String cropRange(AppState s, Map<String, dynamic> card) =>
    '${s.t('rs')} ${formatNumber(asDouble(card['low']))}–${formatNumber(asDouble(card['high']))}';

/// Title of a main-crop card: the crop's name, or the Kalimati item's name in the app's language.
String pickTitle(AppState s, Map<String, dynamic> card) {
  if (card['kind'] == 'item') {
    return card['item_name_ne'] == null ? '${card['item_key'] ?? ''}' : itemName(s, card);
  }
  return cropName(s, card['crop'] as String);
}

/// The pick text of one Kalimati item: `item:<item_key>` (see app/price_pick_rules.py in the backend).
String itemPick(Map<String, dynamic> item) => 'item:${item['item_key']}';

/// A card for one Kalimati item, made in the app from an all_items row (for an item that is not a main crop).
Map<String, dynamic> itemCard(Map<String, dynamic> item) => {
  'pick': itemPick(item),
  'kind': 'item',
  'crop': item['crop_group'],
  'item_key': item['item_key'],
  'item_name_ne': item['item_name_ne'],
  'item_name_en': item['item_name_en'],
  'status': 'ok',
  'unit': item['unit'],
  'price_date_bs': item['price_date_bs'],
  'low': item['price_min'],
  'high': item['price_max'],
  'varieties': 1,
  'items': [item],
};

/// The dashboard's address with the user's own main crops ('?pick=' alone when the list is empty).
Future<Map<String, dynamic>> loadDashboard(AppState s) =>
    s.api.getMap('/api/prices/dashboard', query: {'pick': s.pricePicks});

/// Picture for a crop or Kalimati item: the drawn vegetable for the 5 crops (and their varieties); for other items
/// the closest emoji ([item] gives the names, see widgets/item_art.dart), or a market basket when none fits.
class PickBadge extends StatelessWidget {
  const PickBadge({super.key, required this.crop, required this.label, this.size = 44, this.item});

  final String? crop;
  final String label;
  final double size;
  final Map<String, dynamic>? item; // has item_name_en / item_name_ne

  @override
  Widget build(BuildContext context) {
    if (crop != null) return CropBadge(crop!, size: size, semanticLabel: label);
    final emoji = item == null ? null : itemEmoji(item!);
    return Semantics(
      label: label,
      excludeSemantics: true,
      child: Container(
        width: size,
        height: size,
        decoration: BoxDecoration(color: KsColors.mint, borderRadius: BorderRadius.circular(size * 0.3)),
        alignment: Alignment.center,
        child: emoji == null
            ? Icon(Icons.shopping_basket_rounded, size: size * 0.5, color: KsColors.leaf)
            : Text(emoji, style: TextStyle(fontSize: size * 0.56, height: 1)),
      ),
    );
  }
}

/// Star to keep a crop or item among the user's main crops, or take it out.
class PickStar extends StatelessWidget {
  const PickStar({super.key, required this.pick, this.compact = false});

  final String pick;
  final bool compact; // a smaller button, for table rows

  @override
  Widget build(BuildContext context) {
    final s = context.watch<AppState>();
    final on = s.isPricePick(pick);
    return IconButton(
      visualDensity: compact ? VisualDensity.compact : null,
      padding: compact ? EdgeInsets.zero : null,
      constraints: compact ? const BoxConstraints(minWidth: 32, minHeight: 32) : null,
      tooltip: s.t(on ? 'pd_pick_remove' : 'pd_pick_add'),
      icon: Icon(on ? Icons.star_rounded : Icons.star_border_rounded, color: on ? KsColors.gold : KsColors.muted),
      onPressed: () async {
        try {
          final changed = await s.togglePricePick(pick);
          if (!changed && context.mounted) await showPicksFull(context);
        } catch (e) {
          if (context.mounted) showFailed(context, e);
        }
      },
    );
  }
}

/// One Kalimati item on its own page, with exactly the same detail as a main crop: Kalimati average, change since
/// its own previous market day, lowest / highest, star, and its own price chart. Opened from All items (4 Dec 2026,
/// the student's request: "when we click any crop it should show the detail like the 5 main crops").
class PriceItemPage extends StatefulWidget {
  const PriceItemPage({super.key, required this.item});

  final Map<String, dynamic> item; // one row of /api/prices/latest

  static Future<void> open(BuildContext context, Map<String, dynamic> item) =>
      Navigator.of(context).push(MaterialPageRoute<void>(builder: (_) => PriceItemPage(item: item)));

  @override
  State<PriceItemPage> createState() => _PriceItemPageState();
}

class _PriceItemPageState extends State<PriceItemPage> {
  int _days = 14;

  @override
  Widget build(BuildContext context) {
    final s = context.watch<AppState>();
    return KsPage(
      title: itemName(s, widget.item),
      body: KsBody(
        maxWidth: 760,
        children: [
          KsNote(s.t('prices_note'), kind: KsKind.blue),
          _FocusCard(
            card: itemCard(widget.item),
            variety: widget.item['item_key'] as String?,
            onVariety: (_) {},
            days: _days,
            onDays: (d) => setState(() => _days = d),
          ),
        ],
      ),
    );
  }
}

/// "You already have 5 main crops": a small window, so it shows above the sheets too (a message bar would be hidden).
Future<void> showPicksFull(BuildContext context) {
  final s = context.read<AppState>();
  return showDialog<void>(
    context: context,
    builder: (c) => AlertDialog(
      icon: const Icon(Icons.star_rounded, color: KsColors.gold),
      title: Text(s.t('pd_picks_full_title', {'n': AppState.maxPricePicks})),
      content: Text(s.t('pd_picks_full', {'n': AppState.maxPricePicks})),
      actions: [TextButton(onPressed: () => Navigator.of(c).pop(), child: Text(s.t('act_close')))],
    ),
  );
}

class PriceDashboardView extends StatefulWidget {
  const PriceDashboardView({super.key, this.header});

  final Widget? header;

  @override
  State<PriceDashboardView> createState() => _PriceDashboardViewState();
}

/// Loads the dashboard for the user's main crops. When the list changes (a star, the Edit sheet) the new answer
/// replaces the old one without emptying the screen, so the page does not jump back to the top.
class _PriceDashboardViewState extends State<PriceDashboardView> {
  String? _pick; // the card in focus ('crop:tomato' or 'item:<key>'); null = the first main crop
  int _days = 14;
  final Map<String, String> _variety = {}; // pick -> item_key of the variety the user chose
  final _focusKey = GlobalKey();
  Map<String, dynamic>? _data;
  Object? _error;
  String? _loadedFor;
  RefreshSignal? _signal;

  void _choose(String pick, [String? itemKey]) => setState(() {
    _pick = pick;
    if (itemKey != null) _variety[pick] = itemKey;
  });

  Future<void> _load() async {
    final s = context.read<AppState>();
    final forPicks = s.pricePicks.join('\n');
    _loadedFor = forPicks;
    try {
      final data = await loadDashboard(s);
      // An older, slower answer must not replace a newer one (found in the browser, 3 Dec 2026: the first load
      // finished after the load for a just-added item, and the new card disappeared).
      if (!mounted || _loadedFor != forPicks) return;
      setState(() {
        _data = data;
        _error = null;
      });
    } catch (e) {
      if (mounted && _loadedFor == forPicks) setState(() => _error = e);
    }
  }

  void _onRefresh() => _load();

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

  /// An item from the Up / Down / Same lists: show it in the main crop it belongs to, or on its own.
  void _chooseItem(Map<String, dynamic> item, List<Map<String, dynamic>> cards) {
    final key = item['item_key'] as String;
    final home = cards.where(
      (c) => (c['kind'] == 'item' && c['item_key'] == key) || (c['kind'] != 'item' && c['crop'] == item['crop_group']),
    );
    _choose(home.isEmpty ? itemPick(item) : home.first['pick'] as String, key);
    WidgetsBinding.instance.addPostFrameCallback((_) {
      final c = _focusKey.currentContext;
      if (c != null && c.mounted) {
        Scrollable.ensureVisible(c, duration: const Duration(milliseconds: 300), alignment: 0.05);
      }
    });
  }

  @override
  Widget build(BuildContext context) {
    final s = context.watch<AppState>();
    if (_loadedFor != s.pricePicks.join('\n')) {
      _load(); // first time, and after the list changed
    }
    final data = _data;
    if (data == null) {
      return _error == null
          ? const Padding(
              padding: EdgeInsets.all(32),
              child: Center(child: CircularProgressIndicator()),
            )
          : ErrorRetry(message: errorText(s, _error!), onRetry: _load);
    }
    final cards = (data['crops'] as List).cast<Map<String, dynamic>>();
    final allItems = ((data['all_items'] as List?) ?? const []).cast<Map<String, dynamic>>();
    final byPick = {for (final c in cards) c['pick'] as String: c};
    Map<String, dynamic>? selected = _pick == null ? (cards.isEmpty ? null : cards.first) : byPick[_pick];
    if (selected == null && _pick != null && _pick!.startsWith('item:')) {
      final key = _pick!.substring(5);
      final row = allItems.where((i) => i['item_key'] == key);
      if (row.isNotEmpty) {
        selected = itemCard(row.first); // an item that is not (yet) a main crop
      }
    }
    selected ??= cards.isEmpty ? null : cards.first;
    final focusPick = selected?['pick'] as String?;
    void edit() => showSheet<void>(context, _EditPicksSheet(allItems: allItems, cards: cards));
    final focus = selected == null
        ? KsCard(
            key: _focusKey,
            children: [
              KsNote(s.t('pd_no_picks'), kind: KsKind.gray),
              FilledButton.icon(
                onPressed: edit,
                icon: const Icon(Icons.add_rounded),
                label: Text(s.t('pd_edit_picks')),
              ),
            ],
          )
        : _FocusCard(
            key: _focusKey,
            card: selected,
            variety: _variety[focusPick],
            onVariety: (key) => _choose(focusPick!, key),
            days: _days,
            onDays: (d) => setState(() => _days = d),
          );
    final table = _CropTable(cards: cards, selected: focusPick, chosen: _variety, onSelect: _choose);
    return KsBody(
      maxWidth: 1180,
      onRefresh: _load,
      children: [
        ?widget.header,
        _MarketSummary(items: allItems, date: data['price_date_bs'] as String?, onSelect: (i) => _chooseItem(i, cards)),
        KsNote(s.t('prices_note'), kind: KsKind.blue),
        if (data['includes_demo_data'] == true) KsNote(s.t('demo_warning')),
        if (data['is_stale'] == true) KsNote(s.t('prices_stale'), icon: Icons.schedule),
        Row(
          children: [
            Expanded(
              child: Text(
                s.t('pd_my_crops'),
                style: const TextStyle(fontWeight: FontWeight.w800, fontSize: 18, color: KsColors.forest),
              ),
            ),
            // Flexible: the Nepali label is long; on a narrow phone it wraps instead of running off the screen.
            Flexible(
              child: TextButton.icon(
                onPressed: edit,
                icon: const Icon(Icons.edit_rounded, size: 18),
                label: Text(s.t('pd_edit_picks'), textAlign: TextAlign.end),
              ),
            ),
          ],
        ),
        if (cards.isNotEmpty) CropPriceStrip(cards: cards, selected: focusPick, onSelect: _choose, onEdit: edit),
        LayoutBuilder(
          builder: (context, box) => box.maxWidth >= 900 && cards.isNotEmpty
              ? Row(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    Expanded(flex: 3, child: focus),
                    const SizedBox(width: 16),
                    Expanded(flex: 2, child: table),
                  ],
                )
              : Column(
                  crossAxisAlignment: CrossAxisAlignment.stretch,
                  children: [
                    focus,
                    if (cards.isNotEmpty) ...[const SizedBox(height: 16), table],
                  ],
                ),
        ),
      ],
    );
  }
}

/// Every Kalimati item of the day sorted into 'up', 'down', 'same' and 'none' (no earlier market day to compare
/// with), each against its own previous market day. Up and down are sorted biggest change first.
Map<String, List<Map<String, dynamic>>> _groupByTrend(List<Map<String, dynamic>> items) {
  final groups = <String, List<Map<String, dynamic>>>{'up': [], 'down': [], 'same': [], 'none': []};
  for (final i in items) {
    groups[trendOf(i['change_vs_previous_pct'])]!.add(i);
  }
  double pct(Map<String, dynamic> i) => asDouble(i['change_vs_previous_pct']);
  groups['up']!.sort((a, b) => pct(b).compareTo(pct(a)));
  groups['down']!.sort((a, b) => pct(a).compareTo(pct(b)));
  return groups;
}

/// Green header: market and date, then how many of ALL Kalimati items (since 3 Dec 2026, was the 5 crops) went
/// up, down or stayed the same, each against its own previous market day. Tapping a box lists those items.
class _MarketSummary extends StatelessWidget {
  const _MarketSummary({required this.items, required this.date, required this.onSelect});

  final List<Map<String, dynamic>> items;
  final String? date;
  final ValueChanged<Map<String, dynamic>> onSelect;

  @override
  Widget build(BuildContext context) {
    final s = context.watch<AppState>();
    final groups = _groupByTrend(items);
    Widget tile(String trend, IconData icon, Color dot, String label) => Expanded(
      child: Material(
        color: const Color(0x1FFFFFFF),
        borderRadius: BorderRadius.circular(14),
        clipBehavior: Clip.antiAlias,
        child: InkWell(
          onTap: () async {
            final picked = await showSheet<Map<String, dynamic>>(
              context,
              _TrendGroupList(trend: trend, icon: icon, colour: dot, entries: groups[trend]!),
            );
            if (picked != null) onSelect(picked);
          },
          child: Padding(
            padding: const EdgeInsets.symmetric(vertical: 10, horizontal: 8),
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Row(
                  children: [
                    Container(
                      width: 20,
                      height: 20,
                      decoration: BoxDecoration(color: dot, shape: BoxShape.circle),
                      child: Icon(icon, size: 14, color: Colors.white),
                    ),
                    const SizedBox(width: 4),
                    // the count gets smaller rather than spilling over on a 320 px phone (found 4 Dec 2026)
                    Expanded(
                      child: Align(
                        alignment: Alignment.centerRight,
                        child: FittedBox(
                          fit: BoxFit.scaleDown,
                          child: Text(
                            '${groups[trend]!.length}',
                            style: const TextStyle(
                              color: Colors.white,
                              fontSize: 22,
                              fontWeight: FontWeight.w800,
                              height: 1,
                            ),
                          ),
                        ),
                      ),
                    ),
                  ],
                ),
                const SizedBox(height: 6),
                // The small arrow only when there is room: on a phone it would cut the label ("No d…").
                LayoutBuilder(
                  builder: (context, box) => Row(
                    children: [
                      Expanded(
                        child: Text(
                          label,
                          maxLines: 1,
                          overflow: TextOverflow.ellipsis,
                          style: const TextStyle(color: Color(0xDDFFFFFF), fontSize: 12, fontWeight: FontWeight.w600),
                        ),
                      ),
                      if (box.maxWidth >= 90)
                        const Icon(Icons.chevron_right_rounded, size: 16, color: Color(0xAAFFFFFF)),
                    ],
                  ),
                ),
              ],
            ),
          ),
        ),
      ),
    );
    return KsGradientPanel(
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Row(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              Container(
                width: 40,
                height: 40,
                decoration: BoxDecoration(color: const Color(0x26FFFFFF), borderRadius: BorderRadius.circular(12)),
                child: const Icon(Icons.storefront_rounded, color: Colors.white),
              ),
              const SizedBox(width: 12),
              Expanded(
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    Text(
                      s.t('pd_summary_title'),
                      style: const TextStyle(
                        color: Colors.white,
                        fontSize: 19,
                        fontWeight: FontWeight.w800,
                        letterSpacing: -0.2,
                      ),
                    ),
                    Text(s.t('prices_source'), style: const TextStyle(color: Color(0xCCFFFFFF), fontSize: 12)),
                    if (date != null) ...[
                      const SizedBox(height: 8),
                      Container(
                        padding: const EdgeInsets.symmetric(horizontal: 10, vertical: 5),
                        decoration: BoxDecoration(
                          color: const Color(0x26FFFFFF),
                          borderRadius: BorderRadius.circular(999),
                        ),
                        child: Row(
                          mainAxisSize: MainAxisSize.min,
                          children: [
                            const Icon(Icons.calendar_today_rounded, size: 13, color: Colors.white),
                            const SizedBox(width: 6),
                            Flexible(
                              child: Text(
                                s.t('prices_date', {'date': date!}),
                                style: const TextStyle(
                                  color: Colors.white,
                                  fontWeight: FontWeight.w700,
                                  fontSize: 12.5,
                                ),
                              ),
                            ),
                          ],
                        ),
                      ),
                    ],
                  ],
                ),
              ),
            ],
          ),
          const SizedBox(height: 16),
          Row(
            children: [
              tile('up', Icons.arrow_upward_rounded, const Color(0xFF4CC17A), s.t('pd_up')),
              const SizedBox(width: 8),
              tile('down', Icons.arrow_downward_rounded, const Color(0xFFF0705F), s.t('pd_down')),
              const SizedBox(width: 8),
              tile('same', Icons.drag_handle_rounded, const Color(0xFF6FA8D6), s.t('pd_same')),
              const SizedBox(width: 8),
              tile('none', Icons.remove_rounded, const Color(0xFF9AA8A0), s.t('pd_no_data')),
            ],
          ),
          const SizedBox(height: 8),
          Text(
            s.t('pd_counted_by_variety', {'n': items.length}),
            style: const TextStyle(color: Color(0xCCFFFFFF), fontSize: 11.5),
          ),
        ],
      ),
    );
  }
}

/// The varieties behind one Up / Down / Same / No data box: picture, name, crop, Kalimati average and change.
/// Tapping a line closes the list and returns it, so the dashboard can show that variety.
class _TrendGroupList extends StatelessWidget {
  const _TrendGroupList({required this.trend, required this.icon, required this.colour, required this.entries});

  final String trend;
  final IconData icon;
  final Color colour;
  final List<Map<String, dynamic>> entries;

  @override
  Widget build(BuildContext context) {
    final s = context.watch<AppState>();
    return Column(
      mainAxisSize: MainAxisSize.min,
      crossAxisAlignment: CrossAxisAlignment.stretch,
      children: [
        Padding(
          padding: const EdgeInsets.fromLTRB(20, 8, 20, 4),
          child: Row(
            children: [
              Container(
                width: 28,
                height: 28,
                decoration: BoxDecoration(color: colour, shape: BoxShape.circle),
                child: Icon(icon, size: 18, color: Colors.white),
              ),
              const SizedBox(width: 10),
              Expanded(
                child: Text(
                  s.t('pd_list_$trend', {'n': entries.length}),
                  style: const TextStyle(fontSize: 18, fontWeight: FontWeight.w800, color: KsColors.ink),
                ),
              ),
            ],
          ),
        ),
        Padding(
          padding: const EdgeInsets.fromLTRB(20, 0, 20, 8),
          child: Text(
            '${s.t('pd_list_help')} ${s.t('prices_note')}',
            style: const TextStyle(fontSize: 12.5, color: KsColors.muted),
          ),
        ),
        if (entries.isEmpty)
          Padding(
            padding: const EdgeInsets.fromLTRB(20, 16, 20, 28),
            child: Text(s.t('pd_list_empty'), style: const TextStyle(color: KsColors.muted)),
          )
        else
          Flexible(
            child: ListView.separated(
              shrinkWrap: true,
              padding: const EdgeInsets.fromLTRB(8, 0, 8, 16),
              itemCount: entries.length,
              separatorBuilder: (_, _) => const Divider(height: 1, color: KsColors.lineSoft),
              itemBuilder: (context, i) => _line(context, s, entries[i]),
            ),
          ),
      ],
    );
  }

  Widget _line(BuildContext context, AppState s, Map<String, dynamic> v) {
    final pct = v['change_vs_previous_pct'];
    final t = trendOf(pct);
    final crop = v['crop_group'] as String?;
    final detail = pct == null ? s.t('pd_list_no_prev') : s.t('pd_vs_prev', {'date': v['previous_date_bs'] ?? ''});
    return ListTile(
      contentPadding: const EdgeInsets.only(left: 12, right: 2),
      leading: PickBadge(crop: crop, label: itemName(s, v), size: 40, item: v),
      title: Text(
        itemName(s, v),
        style: const TextStyle(fontWeight: FontWeight.w700, color: KsColors.ink),
      ),
      subtitle: Text(
        crop == null ? detail : '${cropName(s, crop)} · $detail',
        style: const TextStyle(fontSize: 12.5, color: KsColors.muted),
      ),
      trailing: Row(
        mainAxisSize: MainAxisSize.min,
        children: [
          Column(
            mainAxisAlignment: MainAxisAlignment.center,
            crossAxisAlignment: CrossAxisAlignment.end,
            children: [
              Text(
                v['price_avg'] == null
                    ? '${formatNumber(asDouble(v['price_min']))}–${formatNumber(asDouble(v['price_max']))}'
                    : '${s.t('rs')} ${formatNumber(asDouble(v['price_avg']))}',
                style: const TextStyle(fontWeight: FontWeight.w800, color: KsColors.ink),
              ),
              Text(
                pctText(pct),
                style: TextStyle(color: trendColour(t), fontWeight: FontWeight.w800, fontSize: 12.5),
              ),
            ],
          ),
          PickStar(pick: itemPick(v)),
        ],
      ),
      onTap: () => Navigator.of(context).pop<Map<String, dynamic>>(v),
    );
  }
}

/// The user's main crops as small cards with picture, Kalimati's lowest–highest price and the number of varieties
/// (a single Kalimati item shows its own lowest–highest). Scrolls sideways on a phone; fills the width on a tablet or
/// computer when there are few. With [onEdit], an Edit card comes last. Used on the price screen and the homes.
class CropPriceStrip extends StatelessWidget {
  const CropPriceStrip({super.key, required this.cards, this.selected, required this.onSelect, this.onEdit});

  final List<Map<String, dynamic>> cards;
  final String? selected;
  final ValueChanged<String> onSelect;
  final VoidCallback? onEdit;

  @override
  Widget build(BuildContext context) {
    final tiles = <Widget Function(BuildContext)>[
      for (final c in cards) (context) => _card(context, c),
      if (onEdit != null) _editCard,
    ];
    return LayoutBuilder(
      builder: (context, box) {
        const gap = 10.0;
        if (box.maxWidth >= 700 && tiles.length <= 6) {
          return Row(
            children: [
              for (var i = 0; i < tiles.length; i++) ...[
                if (i > 0) const SizedBox(width: gap),
                Expanded(child: tiles[i](context)),
              ],
            ],
          );
        }
        return SizedBox(
          height: 132,
          child: ListView.separated(
            scrollDirection: Axis.horizontal,
            clipBehavior: Clip.none,
            itemCount: tiles.length,
            separatorBuilder: (_, _) => const SizedBox(width: gap),
            itemBuilder: (context, i) => SizedBox(width: 142, child: tiles[i](context)),
          ),
        );
      },
    );
  }

  Widget _editCard(BuildContext context) {
    final s = context.watch<AppState>();
    return Material(
      color: Colors.white,
      borderRadius: BorderRadius.circular(18),
      clipBehavior: Clip.antiAlias,
      child: InkWell(
        onTap: onEdit,
        child: DottedFrame(
          child: Column(
            mainAxisAlignment: MainAxisAlignment.center,
            children: [
              const Icon(Icons.add_circle_outline_rounded, color: KsColors.green, size: 30),
              const SizedBox(height: 6),
              // narrow tablet tiles in Nepali: up to 3 lines, then "…" (it overflowed by 16 px, found 4 Dec 2026)
              Flexible(
                child: Text(
                  s.t('pd_edit_picks'),
                  maxLines: 3,
                  overflow: TextOverflow.ellipsis,
                  textAlign: TextAlign.center,
                  style: const TextStyle(color: KsColors.green, fontWeight: FontWeight.w800, fontSize: 13),
                ),
              ),
            ],
          ),
        ),
      ),
    );
  }

  Widget _card(BuildContext context, Map<String, dynamic> c) {
    final s = context.watch<AppState>();
    final pick = c['pick'] as String;
    final ok = c['status'] == 'ok';
    final isSelected = pick == selected;
    final title = pickTitle(s, c);
    return AnimatedContainer(
      duration: const Duration(milliseconds: 180),
      height: 132,
      decoration: BoxDecoration(
        color: isSelected ? const Color(0xFFF3FAF5) : Colors.white,
        borderRadius: BorderRadius.circular(18),
        border: Border.all(color: isSelected ? KsColors.green : KsColors.lineSoft, width: isSelected ? 2 : 1),
        boxShadow: KsShadows.card,
      ),
      child: Material(
        type: MaterialType.transparency,
        child: InkWell(
          borderRadius: BorderRadius.circular(18),
          onTap: () => onSelect(pick),
          child: Padding(
            padding: const EdgeInsets.all(12),
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Row(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    PickBadge(crop: c['crop'] as String?, label: title, size: 40, item: c),
                    const SizedBox(width: 6),
                    if (ok)
                      Expanded(
                        child: Align(
                          alignment: Alignment.topRight,
                          child: c['kind'] == 'item'
                              ? _ChangeDot(change: varietiesOf(c).first['change_vs_previous_pct'])
                              : FittedBox(
                                  fit: BoxFit.scaleDown,
                                  child: Container(
                                    padding: const EdgeInsets.symmetric(horizontal: 8, vertical: 3),
                                    decoration: BoxDecoration(color: _sameBg, borderRadius: BorderRadius.circular(20)),
                                    child: Text(
                                      s.t('varieties', {'n': varietiesOf(c).length}),
                                      style: const TextStyle(
                                        color: KsColors.muted,
                                        fontWeight: FontWeight.w700,
                                        fontSize: 11.5,
                                      ),
                                    ),
                                  ),
                                ),
                        ),
                      ),
                  ],
                ),
                const Spacer(),
                Text(
                  title,
                  maxLines: 1,
                  overflow: TextOverflow.ellipsis,
                  style: const TextStyle(fontWeight: FontWeight.w600, fontSize: 13, color: KsColors.muted),
                ),
                const SizedBox(height: 2),
                FittedBox(
                  fit: BoxFit.scaleDown,
                  alignment: Alignment.centerLeft,
                  child: Text(
                    ok ? cropRange(s, c) : s.t('pd_no_data'),
                    maxLines: 1,
                    style: TextStyle(
                      fontWeight: FontWeight.w800,
                      fontSize: ok ? 18 : 14,
                      letterSpacing: -0.3,
                      color: ok ? KsColors.ink : KsColors.muted,
                    ),
                  ),
                ),
              ],
            ),
          ),
        ),
      ),
    );
  }
}

/// The change of one item as small coloured text (on the item cards of the strip).
class _ChangeDot extends StatelessWidget {
  const _ChangeDot({required this.change});

  final Object? change;

  @override
  Widget build(BuildContext context) {
    final t = trendOf(change);
    return FittedBox(
      fit: BoxFit.scaleDown,
      child: Container(
        padding: const EdgeInsets.symmetric(horizontal: 8, vertical: 3),
        decoration: BoxDecoration(
          color: switch (t) {
            'up' => _upBg,
            'down' => _downBg,
            _ => _sameBg,
          },
          borderRadius: BorderRadius.circular(20),
        ),
        child: Text(
          pctText(change),
          style: TextStyle(color: trendColour(t), fontWeight: FontWeight.w800, fontSize: 11.5),
        ),
      ),
    );
  }
}

/// A light dashed-looking frame (a plain thin border; Flutter has no dashed border built in).
class DottedFrame extends StatelessWidget {
  const DottedFrame({super.key, required this.child});

  final Widget child;

  @override
  Widget build(BuildContext context) => Container(
    height: 132,
    decoration: BoxDecoration(
      borderRadius: BorderRadius.circular(18),
      border: Border.all(color: KsColors.leaf, width: 1.2),
    ),
    padding: const EdgeInsets.all(10),
    child: child,
  );
}

/// Choose the main crops: the current ones (★ takes one out), then everything else to add, with a search box.
/// Any Kalimati item can be kept; this is only for following prices (selling stays the 5 approved crops).
class _EditPicksSheet extends StatefulWidget {
  const _EditPicksSheet({required this.allItems, required this.cards});

  final List<Map<String, dynamic>> allItems;
  final List<Map<String, dynamic>> cards;

  @override
  State<_EditPicksSheet> createState() => _EditPicksSheetState();
}

class _EditPicksSheetState extends State<_EditPicksSheet> {
  String _search = '';

  @override
  Widget build(BuildContext context) {
    final s = context.watch<AppState>();
    // Everything that can be a main crop: the 5 crops, then every Kalimati item of the day (A–Z in English).
    final options = <Map<String, dynamic>>[
      for (final c in crops) {'pick': 'crop:$c', 'kind': 'crop', 'crop': c},
      for (final i in varietiesOf({'items': widget.allItems}, s.language)) itemCard(i),
    ];
    final byPick = {
      for (final o in options) o['pick'] as String: o,
      for (final c in widget.cards) c['pick'] as String: c,
    };
    final mine = [
      for (final p in s.pricePicks)
        byPick[p] ?? {'pick': p, 'kind': 'item', 'item_key': p.substring(p.indexOf(':') + 1)},
    ];
    final q = _search.trim().toLowerCase();
    bool matches(Map<String, dynamic> o) {
      if (q.isEmpty) return true;
      final names = o['kind'] == 'crop'
          ? [cropName(s, o['crop'] as String), tr('en', 'crop_${o['crop']}'), tr('ne', 'crop_${o['crop']}')]
          : ['${o['item_name_ne'] ?? ''}', '${o['item_name_en'] ?? ''}'];
      return names.any((n) => n.toLowerCase().contains(q));
    }

    final others = [
      for (final o in options)
        if (!s.isPricePick(o['pick'] as String) && matches(o)) o,
    ];
    Widget line(Map<String, dynamic> o) {
      final title = pickTitle(s, o);
      final sub = o['kind'] == 'crop'
          ? s.t('pd_whole_crop')
          : [
              if (o['crop'] != null) cropName(s, o['crop'] as String),
              if (o['status'] == 'ok')
                '${s.t('rs')} ${formatNumber(asDouble(o['low']))}–${formatNumber(asDouble(o['high']))}',
            ].join(' · ');
      return ListTile(
        contentPadding: const EdgeInsets.only(left: 12, right: 2),
        leading: PickBadge(crop: o['crop'] as String?, label: title, size: 36, item: o),
        title: Text(
          title,
          style: const TextStyle(fontWeight: FontWeight.w700, color: KsColors.ink),
        ),
        subtitle: sub.isEmpty ? null : Text(sub, style: const TextStyle(fontSize: 12.5, color: KsColors.muted)),
        trailing: PickStar(pick: o['pick'] as String),
      );
    }

    Widget head(String text) => Padding(
      padding: const EdgeInsets.fromLTRB(20, 14, 20, 4),
      child: Text(
        text,
        style: const TextStyle(fontWeight: FontWeight.w800, fontSize: 15, color: KsColors.forest),
      ),
    );
    return Column(
      mainAxisSize: MainAxisSize.min,
      crossAxisAlignment: CrossAxisAlignment.stretch,
      children: [
        Padding(
          padding: const EdgeInsets.fromLTRB(20, 8, 20, 4),
          child: Text(
            s.t('pd_edit_title'),
            style: const TextStyle(fontSize: 18, fontWeight: FontWeight.w800, color: KsColors.ink),
          ),
        ),
        Padding(
          padding: const EdgeInsets.fromLTRB(20, 0, 20, 8),
          child: Text(s.t('pd_edit_help'), style: const TextStyle(fontSize: 12.5, color: KsColors.muted)),
        ),
        Padding(
          padding: const EdgeInsets.symmetric(horizontal: 16),
          child: TextField(
            decoration: InputDecoration(labelText: s.t('search_item'), prefixIcon: const Icon(Icons.search)),
            onChanged: (v) => setState(() => _search = v),
          ),
        ),
        Flexible(
          child: ListView(
            shrinkWrap: true,
            padding: const EdgeInsets.fromLTRB(8, 0, 8, 16),
            children: [
              if (q.isEmpty) ...[
                head(s.t('pd_my_crops_n', {'n': mine.length, 'max': AppState.maxPricePicks})),
                if (s.pricePicksFull)
                  Padding(
                    padding: const EdgeInsets.fromLTRB(16, 0, 16, 4),
                    child: KsNote(s.t('pd_picks_full', {'n': AppState.maxPricePicks}), kind: KsKind.gray),
                  ),
                if (mine.isEmpty)
                  Padding(
                    padding: const EdgeInsets.fromLTRB(20, 4, 20, 8),
                    child: Text(s.t('pd_no_picks'), style: const TextStyle(color: KsColors.muted)),
                  ),
                for (final o in mine) line(o),
              ],
              head(s.t('pd_add_more')),
              if (others.isEmpty)
                Padding(
                  padding: const EdgeInsets.fromLTRB(20, 4, 20, 8),
                  child: Text(s.t('no_match'), style: const TextStyle(color: KsColors.muted)),
                ),
              for (final o in others) line(o),
            ],
          ),
        ),
      ],
    );
  }
}

/// One crop: every Kalimati variety with its own price (tap one), then the chosen variety's Kalimati average,
/// its change since its own previous market day, its lowest/highest and its trend chart.
class _FocusCard extends StatelessWidget {
  const _FocusCard({
    super.key,
    required this.card,
    required this.variety,
    required this.onVariety,
    required this.days,
    required this.onDays,
  });

  final Map<String, dynamic> card;
  final String? variety;
  final ValueChanged<String> onVariety;
  final int days;
  final ValueChanged<int> onDays;

  @override
  Widget build(BuildContext context) {
    final s = context.watch<AppState>();
    final crop = card['crop'] as String?;
    final pick = card['pick'] as String;
    final title = pickTitle(s, card);
    final ok = card['status'] == 'ok';
    final head = Row(
      children: [
        PickBadge(crop: crop, label: title, size: 56, item: card),
        const SizedBox(width: 12),
        Expanded(
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              Text(
                title,
                style: const TextStyle(
                  fontWeight: FontWeight.w800,
                  fontSize: 20,
                  color: KsColors.forest,
                  letterSpacing: -0.3,
                ),
              ),
              if (ok)
                Text(
                  s.t('prices_date', {'date': card['price_date_bs']}),
                  style: const TextStyle(color: KsColors.muted, fontSize: 12.5),
                ),
            ],
          ),
        ),
        PickStar(pick: pick),
      ],
    );
    final v = ok ? pickVariety(card, variety, s.language) : null;
    if (v == null) {
      return KsCard(
        children: [
          head,
          KsNote(s.t('no_data'), kind: KsKind.gray),
        ],
      );
    }
    final key = v['item_key'] as String;
    final unit = s.unitLabel(v['unit'] as String);
    final change = v['change_vs_previous_pct'];
    final trend = trendOf(change);
    final avg = v['price_avg'];
    final prevDate = v['previous_date_bs'];
    final prevAvg = v['previous_avg'];
    return KsCard(
      padding: const EdgeInsets.all(18),
      children: [
        head,
        // A single Kalimati item (kind 'item') has nothing to choose from: no variety list.
        if (varietiesOf(card).length > 1) ...[
          Text(
            s.t('pd_pick_variety'),
            style: const TextStyle(color: KsColors.muted, fontSize: 12.5, fontWeight: FontWeight.w600),
          ),
          _VarietyList(items: varietiesOf(card, s.language), selected: key, onTap: onVariety),
          const Divider(height: 8),
        ],
        Row(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            Expanded(
              child: Text(
                itemName(s, v),
                style: const TextStyle(fontWeight: FontWeight.w800, fontSize: 17, color: KsColors.forest),
              ),
            ),
            const SizedBox(width: 8),
            _ChangeBadge(change: change),
          ],
        ),
        Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            Text(
              s.t('pd_kalimati_avg').toUpperCase(),
              style: const TextStyle(
                color: KsColors.muted,
                fontSize: 11.5,
                fontWeight: FontWeight.w700,
                letterSpacing: 0.8,
              ),
            ),
            Wrap(
              crossAxisAlignment: WrapCrossAlignment.end,
              spacing: 6,
              children: [
                Text(
                  avg == null
                      ? '${s.t('rs')} ${formatNumber(asDouble(v['price_min']))}–${formatNumber(asDouble(v['price_max']))}'
                      : money(s, avg),
                  style: const TextStyle(
                    fontSize: 34,
                    fontWeight: FontWeight.w800,
                    letterSpacing: -0.8,
                    color: KsColors.ink,
                  ),
                ),
                Padding(
                  padding: const EdgeInsets.only(bottom: 7),
                  child: Text(s.t('pd_per_unit', {'unit': unit}), style: const TextStyle(color: KsColors.muted)),
                ),
              ],
            ),
            if (avg == null) Text(s.t('pd_no_avg'), style: const TextStyle(color: KsColors.muted, fontSize: 12.5)),
            Text(
              [
                s.t('prices_date', {'date': v['price_date_bs']}),
                if (prevDate != null && prevAvg != null)
                  s.t('pd_prev_avg', {'avg': formatNumber(asDouble(prevAvg)), 'date': prevDate})
                else if (prevDate != null)
                  s.t('pd_vs_prev', {'date': prevDate}),
              ].join(' · '),
              style: TextStyle(color: trend == 'none' ? KsColors.muted : trendColour(trend), fontSize: 12.5),
            ),
          ],
        ),
        Row(
          children: [
            Expanded(
              child: _MiniStat(
                icon: Icons.south_rounded,
                colour: KsColors.blue,
                label: s.t('lowest'),
                value: money(s, v['price_min']),
              ),
            ),
            const SizedBox(width: 10),
            Expanded(
              child: _MiniStat(
                icon: Icons.north_rounded,
                colour: KsColors.gold,
                label: s.t('highest'),
                value: money(s, v['price_max']),
              ),
            ),
          ],
        ),
        const Divider(height: 8),
        Text(
          s.t('pd_chart_title'),
          style: const TextStyle(fontWeight: FontWeight.w800, fontSize: 16, color: KsColors.forest),
        ),
        _RangeButtons(days: days, onDays: onDays),
        KsLoad<Map<String, dynamic>>(
          key: ValueKey('hist-$key-$days'),
          load: () => s.api.getMap(
            '/api/prices/history',
            query: {'crop': crop, 'item': key, 'days': days},
          ), // crop null: any item
          builder: (context, h, _) {
            final points = (h['points'] as List).cast<Map<String, dynamic>>();
            if (points.isEmpty) {
              return Text(s.t('no_data'), style: const TextStyle(color: KsColors.muted));
            }
            final avgs = [
              for (final p in points)
                if (p['avg'] != null) asDouble(p['avg']),
            ];
            final overall = avgs.length < 2 || avgs.first == 0 ? null : (avgs.last - avgs.first) / avgs.first * 100;
            final colour = trendColour(trendOf(overall)) == KsColors.muted
                ? KsColors.green
                : trendColour(trendOf(overall));
            return Column(
              crossAxisAlignment: CrossAxisAlignment.stretch,
              children: [
                if (overall != null)
                  Row(
                    children: [
                      Icon(
                        overall >= 0 ? Icons.trending_up_rounded : Icons.trending_down_rounded,
                        size: 18,
                        color: colour,
                      ),
                      const SizedBox(width: 6),
                      Expanded(
                        child: Text(
                          s.t('pd_change_over', {'pct': pctText(overall), 'n': points.length}),
                          style: TextStyle(color: colour, fontWeight: FontWeight.w700, fontSize: 13),
                        ),
                      ),
                    ],
                  ),
                const SizedBox(height: 8),
                SizedBox(
                  height: Bp.tablet(context) ? 260 : 210,
                  child: PriceChart(points: points, colour: colour),
                ),
                const SizedBox(height: 8),
                Wrap(
                  spacing: 16,
                  runSpacing: 4,
                  children: [
                    _legend(
                      Container(
                        width: 16,
                        height: 3,
                        decoration: BoxDecoration(color: colour, borderRadius: BorderRadius.circular(2)),
                      ),
                      s.t('pd_kalimati_avg'),
                    ),
                    _legend(
                      Container(
                        width: 16,
                        height: 10,
                        decoration: BoxDecoration(
                          color: colour.withValues(alpha: 0.15),
                          borderRadius: BorderRadius.circular(3),
                        ),
                      ),
                      s.t('pd_band'),
                    ),
                  ],
                ),
                const SizedBox(height: 4),
                Text(s.t('pd_chart_help'), style: const TextStyle(color: KsColors.muted, fontSize: 12)),
              ],
            );
          },
        ),
      ],
    );
  }

  Widget _legend(Widget mark, String label) => Row(
    mainAxisSize: MainAxisSize.min,
    children: [
      mark,
      const SizedBox(width: 6),
      // a long (Nepali) label wraps instead of running off a small phone (found 4 Dec 2026)
      Flexible(
        child: Text(label, style: const TextStyle(fontSize: 12, color: KsColors.muted)),
      ),
    ],
  );
}

/// Every variety of one crop, one row each: name, Kalimati lowest–highest, Kalimati average, change. Tap to choose.
class _VarietyList extends StatelessWidget {
  const _VarietyList({required this.items, required this.selected, required this.onTap});

  final List<Map<String, dynamic>> items;
  final String selected;
  final ValueChanged<String> onTap;

  @override
  Widget build(BuildContext context) {
    final s = context.watch<AppState>();
    return Container(
      decoration: BoxDecoration(
        borderRadius: BorderRadius.circular(14),
        border: Border.all(color: KsColors.lineSoft),
      ),
      clipBehavior: Clip.antiAlias,
      child: Column(crossAxisAlignment: CrossAxisAlignment.stretch, children: [for (final v in items) _row(s, v)]),
    );
  }

  Widget _row(AppState s, Map<String, dynamic> v) {
    final key = v['item_key'] as String;
    final isSelected = key == selected;
    final t = trendOf(v['change_vs_previous_pct']);
    return Material(
      color: isSelected ? const Color(0xFFF3FAF5) : Colors.white,
      child: InkWell(
        onTap: () => onTap(key),
        child: Container(
          decoration: BoxDecoration(
            border: Border(
              left: BorderSide(color: isSelected ? KsColors.green : Colors.transparent, width: 4),
              bottom: const BorderSide(color: KsColors.lineSoft),
            ),
          ),
          padding: const EdgeInsets.fromLTRB(10, 10, 12, 10),
          child: Row(
            children: [
              Expanded(
                child: Text(
                  itemName(s, v),
                  maxLines: 2,
                  style: TextStyle(
                    fontWeight: isSelected ? FontWeight.w800 : FontWeight.w600,
                    fontSize: 13.5,
                    color: KsColors.ink,
                  ),
                ),
              ),
              SizedBox(
                width: 66,
                child: FittedBox(
                  fit: BoxFit.scaleDown,
                  alignment: Alignment.centerRight,
                  child: Text(
                    '${formatNumber(asDouble(v['price_min']))}–${formatNumber(asDouble(v['price_max']))}',
                    style: const TextStyle(fontSize: 12.5, color: KsColors.muted, fontWeight: FontWeight.w600),
                  ),
                ),
              ),
              SizedBox(
                width: 56,
                child: FittedBox(
                  fit: BoxFit.scaleDown,
                  alignment: Alignment.centerRight,
                  child: Text(
                    v['price_avg'] == null ? '–' : formatNumber(asDouble(v['price_avg'])),
                    style: const TextStyle(fontWeight: FontWeight.w800, color: KsColors.ink),
                  ),
                ),
              ),
              SizedBox(
                width: 58,
                child: FittedBox(
                  fit: BoxFit.scaleDown,
                  alignment: Alignment.centerRight,
                  child: Text(
                    pctText(v['change_vs_previous_pct']),
                    style: TextStyle(color: trendColour(t), fontWeight: FontWeight.w800, fontSize: 12.5),
                  ),
                ),
              ),
            ],
          ),
        ),
      ),
    );
  }
}

class _ChangeBadge extends StatelessWidget {
  const _ChangeBadge({required this.change});

  final Object? change;

  @override
  Widget build(BuildContext context) {
    final t = trendOf(change);
    final icon = switch (t) {
      'up' => Icons.arrow_drop_up_rounded,
      'down' => Icons.arrow_drop_down_rounded,
      _ => Icons.remove_rounded,
    };
    return Container(
      padding: const EdgeInsets.fromLTRB(4, 4, 10, 4),
      decoration: BoxDecoration(
        color: switch (t) {
          'up' => _upBg,
          'down' => _downBg,
          _ => _sameBg,
        },
        borderRadius: BorderRadius.circular(20),
      ),
      child: Row(
        mainAxisSize: MainAxisSize.min,
        children: [
          Icon(icon, color: trendColour(t), size: 22),
          Text(
            pctText(change),
            style: TextStyle(color: trendColour(t), fontWeight: FontWeight.w800, fontSize: 14),
          ),
        ],
      ),
    );
  }
}

class _MiniStat extends StatelessWidget {
  const _MiniStat({required this.icon, required this.colour, required this.label, required this.value});

  final IconData icon;
  final Color colour;
  final String label;
  final String value;

  @override
  Widget build(BuildContext context) => Container(
    padding: const EdgeInsets.symmetric(horizontal: 12, vertical: 10),
    decoration: BoxDecoration(color: KsColors.background, borderRadius: BorderRadius.circular(14)),
    child: Row(
      children: [
        Container(
          width: 30,
          height: 30,
          decoration: BoxDecoration(color: colour.withValues(alpha: 0.14), borderRadius: BorderRadius.circular(9)),
          child: Icon(icon, size: 17, color: colour),
        ),
        const SizedBox(width: 10),
        Expanded(
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              Text(label, style: const TextStyle(color: KsColors.muted, fontSize: 12)),
              Text(
                value,
                style: const TextStyle(fontWeight: FontWeight.w800, fontSize: 16, color: KsColors.ink),
              ),
            ],
          ),
        ),
      ],
    ),
  );
}

/// 1 week / 2 weeks / 1 month / 2 months (the backend allows up to 60 market days).
class _RangeButtons extends StatelessWidget {
  const _RangeButtons({required this.days, required this.onDays});

  final int days;
  final ValueChanged<int> onDays;

  @override
  Widget build(BuildContext context) {
    final s = context.watch<AppState>();
    return Container(
      padding: const EdgeInsets.all(4),
      decoration: BoxDecoration(color: KsColors.background, borderRadius: BorderRadius.circular(12)),
      child: Row(
        children: [
          for (final d in const [7, 14, 30, 60])
            Expanded(
              child: AnimatedContainer(
                duration: const Duration(milliseconds: 160),
                decoration: BoxDecoration(
                  color: d == days ? Colors.white : Colors.transparent,
                  borderRadius: BorderRadius.circular(9),
                  boxShadow: d == days ? KsShadows.card : null,
                ),
                child: Material(
                  type: MaterialType.transparency,
                  child: InkWell(
                    borderRadius: BorderRadius.circular(9),
                    onTap: () => onDays(d),
                    child: Padding(
                      padding: const EdgeInsets.symmetric(vertical: 9, horizontal: 2),
                      child: Text(
                        s.t('pd_range_$d'),
                        textAlign: TextAlign.center,
                        maxLines: 1,
                        overflow: TextOverflow.ellipsis,
                        style: TextStyle(
                          fontSize: 13,
                          fontWeight: d == days ? FontWeight.w800 : FontWeight.w600,
                          color: d == days ? KsColors.green : KsColors.muted,
                        ),
                      ),
                    ),
                  ),
                ),
              ),
            ),
        ],
      ),
    );
  }
}

/// Every variety of the five crops, grouped by crop and coloured by its own change. Tap a crop or a variety to show
/// it above.
class _CropTable extends StatelessWidget {
  const _CropTable({required this.cards, required this.selected, required this.chosen, required this.onSelect});

  final List<Map<String, dynamic>> cards;
  final String? selected; // a pick
  final Map<String, String> chosen; // pick -> item_key
  final void Function(String pick, [String? itemKey]) onSelect;

  @override
  Widget build(BuildContext context) {
    final s = context.watch<AppState>();
    const head = TextStyle(color: Color(0xE6FFFFFF), fontWeight: FontWeight.w700, fontSize: 12, letterSpacing: 0.3);
    final byPick = {for (final c in cards) c['pick'] as String: c};
    final shown = pickVariety(byPick[selected], chosen[selected], s.language)?['item_key'];
    return LayoutBuilder(
      builder: (context, box) {
        // On a narrow phone the Low–High column is left out (the variety list above shows it).
        final showRange = box.maxWidth >= 420;
        Widget cells(List<Widget> c) => Row(
          children: [
            Expanded(flex: 6, child: c[0]),
            Expanded(
              flex: 3,
              child: Align(alignment: Alignment.centerRight, child: c[1]),
            ),
            Expanded(
              flex: 3,
              child: Align(alignment: Alignment.centerRight, child: c[2]),
            ),
            if (showRange)
              Expanded(
                flex: 4,
                child: Align(alignment: Alignment.centerRight, child: c[3]),
              ),
          ],
        );
        return Column(
          crossAxisAlignment: CrossAxisAlignment.stretch,
          children: [
            Padding(
              padding: const EdgeInsets.only(bottom: 10),
              child: Text(
                s.t('pd_all_crops'),
                style: const TextStyle(
                  fontWeight: FontWeight.w800,
                  fontSize: 18,
                  color: KsColors.forest,
                  letterSpacing: -0.2,
                ),
              ),
            ),
            Container(
              decoration: BoxDecoration(borderRadius: BorderRadius.circular(18), boxShadow: KsShadows.card),
              child: ClipRRect(
                borderRadius: BorderRadius.circular(18),
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.stretch,
                  children: [
                    Container(
                      decoration: const BoxDecoration(gradient: ksHeaderGradient),
                      padding: const EdgeInsets.symmetric(horizontal: 14, vertical: 12),
                      child: cells([
                        Text(s.t('pd_item'), style: head),
                        Text(s.t('pd_avg'), style: head),
                        Text(s.t('pd_table_change'), style: head),
                        Text(s.t('pd_table_range'), style: head),
                      ]),
                    ),
                    for (final c in cards) ...[
                      _cropRow(s, c),
                      // a single Kalimati item is its own row; a crop lists its varieties under it
                      if (c['kind'] != 'item')
                        for (final v in varietiesOf(c, s.language))
                          _varietyRow(
                            s,
                            c['pick'] as String,
                            v,
                            c['pick'] == selected && v['item_key'] == shown,
                            cells,
                          ),
                    ],
                  ],
                ),
              ),
            ),
          ],
        );
      },
    );
  }

  /// A main crop's own row: picture, name and Kalimati's lowest–highest (and, for a single item, its change).
  Widget _cropRow(AppState s, Map<String, dynamic> c) {
    final ok = c['status'] == 'ok';
    final pick = c['pick'] as String;
    final title = pickTitle(s, c);
    final single = c['kind'] == 'item' && ok ? varietiesOf(c).first : null;
    return Material(
      color: Colors.white,
      child: InkWell(
        onTap: () => onSelect(pick, single?['item_key'] as String?),
        child: Container(
          decoration: BoxDecoration(
            border: Border(
              left: BorderSide(color: pick == selected ? KsColors.green : Colors.transparent, width: 4),
              bottom: const BorderSide(color: KsColors.lineSoft),
            ),
          ),
          padding: const EdgeInsets.fromLTRB(10, 8, 14, 8),
          child: Row(
            children: [
              PickBadge(crop: c['crop'] as String?, label: title, size: 30, item: c),
              const SizedBox(width: 8),
              Expanded(
                child: Text(
                  title,
                  style: const TextStyle(fontWeight: FontWeight.w800, fontSize: 14, color: KsColors.forest),
                ),
              ),
              Text(
                ok ? cropRange(s, c) : s.t('pd_no_data'),
                style: const TextStyle(fontSize: 12.5, color: KsColors.muted, fontWeight: FontWeight.w700),
              ),
              if (single != null) ...[
                const SizedBox(width: 8),
                Text(
                  pctText(single['change_vs_previous_pct']),
                  style: TextStyle(
                    color: trendColour(trendOf(single['change_vs_previous_pct'])),
                    fontWeight: FontWeight.w800,
                    fontSize: 12.5,
                  ),
                ),
              ],
            ],
          ),
        ),
      ),
    );
  }

  Widget _varietyRow(
    AppState s,
    String crop,
    Map<String, dynamic> v,
    bool isSelected,
    Widget Function(List<Widget>) cells,
  ) {
    final t = trendOf(v['change_vs_previous_pct']);
    final bg = switch (t) {
      'up' => _upBg,
      'down' => _downBg,
      _ => _sameBg,
    };
    return Material(
      color: isSelected ? Color.alphaBlend(const Color(0x14216B45), bg) : bg,
      child: InkWell(
        onTap: () => onSelect(crop, v['item_key'] as String),
        child: Container(
          decoration: BoxDecoration(
            border: Border(
              left: BorderSide(color: isSelected ? KsColors.green : Colors.transparent, width: 4),
              bottom: const BorderSide(color: Colors.white, width: 1.5),
            ),
          ),
          padding: const EdgeInsets.fromLTRB(22, 9, 14, 9),
          child: cells([
            Text(
              itemName(s, v),
              maxLines: 2,
              style: const TextStyle(fontWeight: FontWeight.w600, fontSize: 13, color: KsColors.ink),
            ),
            Text(
              v['price_avg'] == null ? '–' : formatNumber(asDouble(v['price_avg'])),
              style: const TextStyle(fontWeight: FontWeight.w800, color: KsColors.ink),
            ),
            Text(
              pctText(v['change_vs_previous_pct']),
              style: TextStyle(color: trendColour(t), fontWeight: FontWeight.w800),
            ),
            Text(
              '${formatNumber(asDouble(v['price_min']))}–${formatNumber(asDouble(v['price_max']))}',
              style: const TextStyle(fontSize: 12.5, color: KsColors.muted, fontWeight: FontWeight.w600),
            ),
          ]),
        ),
      ),
    );
  }
}

/// Trend chart: a shaded lowest–highest band, the Kalimati average as a filled line, and a marker you can
/// move with a finger or the mouse to read one day. Drawn by hand, so no chart package is needed.
class PriceChart extends StatefulWidget {
  const PriceChart({super.key, required this.points, this.colour = KsColors.green});

  final List<Map<String, dynamic>> points;
  final Color colour;

  @override
  State<PriceChart> createState() => _PriceChartState();
}

class _PriceChartState extends State<PriceChart> {
  int? _index;

  void _pick(Offset at, double width) {
    final n = widget.points.length;
    if (n == 0) return;
    final i = n == 1
        ? 0
        : (((at.dx - _ChartPainter.left) / (width - _ChartPainter.left - _ChartPainter.right)) * (n - 1)).round();
    setState(() => _index = i.clamp(0, n - 1));
  }

  @override
  Widget build(BuildContext context) {
    final s = context.watch<AppState>();
    return LayoutBuilder(
      builder: (context, box) => MouseRegion(
        onHover: (e) => _pick(e.localPosition, box.maxWidth),
        child: GestureDetector(
          onTapDown: (d) => _pick(d.localPosition, box.maxWidth),
          onHorizontalDragUpdate: (d) => _pick(d.localPosition, box.maxWidth),
          child: CustomPaint(
            painter: _ChartPainter(widget.points, widget.colour, _index, s.t('rs')),
            size: Size.infinite,
          ),
        ),
      ),
    );
  }
}

class _ChartPainter extends CustomPainter {
  _ChartPainter(this.points, this.colour, this.index, this.rs);

  static const left = 40.0, right = 8.0, bottom = 20.0, top = 8.0;

  final List<Map<String, dynamic>> points;
  final Color colour;
  final int? index;
  final String rs;

  @override
  void paint(Canvas canvas, Size size) {
    final w = size.width - left - right, h = size.height - bottom - top;
    final values = [
      for (final p in points) ...[asDouble(p['low']), asDouble(p['high'])],
    ];
    var lo = values.reduce((a, b) => a < b ? a : b), hi = values.reduce((a, b) => a > b ? a : b);
    final pad = (hi - lo) * 0.1;
    hi += pad;
    lo -= pad;
    if (hi - lo < 1) {
      hi += 1;
      lo -= 1;
    }
    double x(int i) => left + (points.length == 1 ? w / 2 : w * i / (points.length - 1));
    double y(double v) => top + h - (v - lo) / (hi - lo) * h;
    final text = TextPainter(textDirection: TextDirection.ltr);
    final grid = Paint()
      ..color = KsColors.lineSoft
      ..strokeWidth = 1;
    for (var g = 0; g <= 3; g++) {
      final v = lo + (hi - lo) * g / 3;
      canvas.drawLine(Offset(left, y(v)), Offset(left + w, y(v)), grid);
      text
        ..text = TextSpan(
          text: formatNumber(v.roundToDouble()),
          style: const TextStyle(fontSize: 10, color: KsColors.muted),
        )
        ..layout();
      text.paint(canvas, Offset(left - text.width - 6, y(v) - 6));
    }
    final labelAt = {0, (points.length - 1) ~/ 2, points.length - 1};
    for (final i in labelAt) {
      final date = '${points[i]['price_date_bs']}';
      text
        ..text = TextSpan(
          text: date.length > 5 ? date.substring(5) : date,
          style: const TextStyle(fontSize: 10, color: KsColors.muted),
        )
        ..layout();
      text.paint(canvas, Offset((x(i) - text.width / 2).clamp(0, size.width - text.width), size.height - 14));
    }

    final highs = [for (var i = 0; i < points.length; i++) Offset(x(i), y(asDouble(points[i]['high'])))];
    final lows = [for (var i = 0; i < points.length; i++) Offset(x(i), y(asDouble(points[i]['low'])))];
    // The Kalimati average, only on days that have one (a hand-entered price may have none: never invented).
    final typicals = [
      for (var i = 0; i < points.length; i++)
        if (points[i]['avg'] != null) Offset(x(i), y(asDouble(points[i]['avg']))),
    ];

    // Lowest–highest band.
    final band = Path()..moveTo(highs.first.dx, highs.first.dy);
    _smooth(band, highs);
    band.lineTo(lows.last.dx, lows.last.dy);
    _smooth(band, lows.reversed.toList());
    band.close();
    canvas.drawPath(band, Paint()..color = colour.withValues(alpha: 0.10));

    if (typicals.isEmpty) return _marker(canvas, size, x, y, w, h, text);

    // Kalimati average: a smooth line with a fading fill under it.
    final line = Path()..moveTo(typicals.first.dx, typicals.first.dy);
    _smooth(line, typicals);
    final fill = Path.from(line)
      ..lineTo(typicals.last.dx, top + h)
      ..lineTo(typicals.first.dx, top + h)
      ..close();
    canvas.drawPath(
      fill,
      Paint()
        ..shader = LinearGradient(
          begin: Alignment.topCenter,
          end: Alignment.bottomCenter,
          colors: [colour.withValues(alpha: 0.28), colour.withValues(alpha: 0.0)],
        ).createShader(Rect.fromLTWH(left, top, w, h)),
    );
    canvas.drawPath(
      line,
      Paint()
        ..color = colour
        ..strokeWidth = 3
        ..style = PaintingStyle.stroke
        ..strokeCap = StrokeCap.round
        ..strokeJoin = StrokeJoin.round,
    );
    if (points.length <= 14) {
      for (final o in typicals) {
        canvas.drawCircle(o, 3.4, Paint()..color = Colors.white);
        canvas.drawCircle(
          o,
          3.4,
          Paint()
            ..color = colour
            ..style = PaintingStyle.stroke
            ..strokeWidth = 2,
        );
      }
    }

    _marker(canvas, size, x, y, w, h, text);
  }

  /// The day under the finger or mouse: its date, Kalimati average (if any) and lowest–highest.
  void _marker(
    Canvas canvas,
    Size size,
    double Function(int) x,
    double Function(double) y,
    double w,
    double h,
    TextPainter text,
  ) {
    final i = index;
    if (i == null || i >= points.length) return;
    final p = points[i];
    final hasAvg = p['avg'] != null;
    final at = Offset(
      x(i),
      y(hasAvg ? asDouble(p['avg']) : (asDouble(p['low']) + asDouble(p['high'])) / 2), // position only, no number
    );
    canvas.drawLine(Offset(at.dx, top), Offset(at.dx, top + h), Paint()..color = KsColors.ink.withValues(alpha: 0.4));
    canvas.drawCircle(at, 6, Paint()..color = Colors.white);
    canvas.drawCircle(at, 4.5, Paint()..color = colour);
    text
      ..text = TextSpan(
        style: const TextStyle(fontSize: 11, color: Colors.white, height: 1.3),
        children: [
          TextSpan(
            text: '${p['price_date_bs']}\n',
            style: const TextStyle(fontWeight: FontWeight.w700),
          ),
          if (hasAvg)
            TextSpan(
              text: '$rs ${formatNumber(asDouble(p['avg']))}\n',
              style: const TextStyle(fontSize: 13, fontWeight: FontWeight.w800),
            ),
          TextSpan(text: '${formatNumber(asDouble(p['low']))}–${formatNumber(asDouble(p['high']))}'),
        ],
      )
      ..layout();
    final boxW = text.width + 16, boxH = text.height + 10;
    final bx = (at.dx + 10 + boxW > size.width) ? at.dx - 10 - boxW : at.dx + 10;
    final by = top.toDouble();
    canvas.drawRRect(
      RRect.fromRectAndRadius(Rect.fromLTWH(bx, by, boxW, boxH), const Radius.circular(8)),
      Paint()..color = KsColors.ink.withValues(alpha: 0.88),
    );
    text.paint(canvas, Offset(bx + 8, by + 5));
  }

  /// Adds a smooth curve through [p] (starting from p.first, already the current point). The curve's
  /// slope at each point is the average of its neighbours, and flat where the line turns, so it never
  /// swings above a high or below a low.
  static void _smooth(Path path, List<Offset> p) {
    if (p.length < 2) return;
    final slopes = List<double>.filled(p.length, 0);
    for (var i = 0; i < p.length; i++) {
      final before = i > 0 ? (p[i].dy - p[i - 1].dy) / (p[i].dx - p[i - 1].dx) : null;
      final after = i < p.length - 1 ? (p[i + 1].dy - p[i].dy) / (p[i + 1].dx - p[i].dx) : null;
      if (before == null) {
        slopes[i] = after!;
      } else if (after == null) {
        slopes[i] = before;
      } else {
        slopes[i] = before * after <= 0 ? 0 : (before + after) / 2;
      }
    }
    for (var i = 0; i < p.length - 1; i++) {
      final dx = (p[i + 1].dx - p[i].dx) / 3;
      path.cubicTo(
        p[i].dx + dx,
        p[i].dy + slopes[i] * dx,
        p[i + 1].dx - dx,
        p[i + 1].dy - slopes[i + 1] * dx,
        p[i + 1].dx,
        p[i + 1].dy,
      );
    }
  }

  @override
  bool shouldRepaint(covariant _ChartPainter old) => old.points != points || old.index != index || old.colour != colour;
}

/// Prices for everyone: the 5-crop dashboard and every Kalimati item.
class PricesTabs extends StatelessWidget {
  const PricesTabs({super.key, this.titleKey = 'prices_title', this.header});

  /// Text key of the page title (the admin's Prices tab has its own).
  final String titleKey;

  /// Shown above the Main crops dashboard (the admin's "enter a price by hand" button).
  final Widget? header;

  @override
  Widget build(BuildContext context) {
    final s = context.watch<AppState>();
    return RefreshScope(
      child: DefaultTabController(
        length: 2,
        child: Scaffold(
          appBar: AppBar(
            title: KsTitle(s.t(titleKey)),
            actions: const [RefreshButton()],
            bottom: TabBar(
              tabs: [
                Tab(text: s.t('price_dashboard_tab')),
                Tab(text: s.t('price_all_items_tab')),
              ],
            ),
          ),
          body: TabBarView(
            children: [
              PriceDashboardView(header: header),
              const PricesView(),
            ],
          ),
        ),
      ),
    );
  }
}

/// Admin Prices tab: the same Main crops / All items tabs as farmers and buyers (All items added 4 Dec 2026, so the
/// admin can also tap any item for its details), plus a button to enter a Kalimati price by hand when the reader fails.
class AdminPricesScreen extends StatelessWidget {
  const AdminPricesScreen({super.key});

  @override
  Widget build(BuildContext context) {
    final s = context.watch<AppState>();
    return PricesTabs(
      titleKey: 'adm_prices_title',
      header: OutlinedButton.icon(
        icon: const Icon(Icons.edit_note),
        label: Text(s.t('adm_price_form')),
        onPressed: () => showDialog<void>(
          context: context,
          builder: (_) => const Dialog(child: _ManualPrice()),
        ),
      ),
    );
  }
}

class _ManualPrice extends StatefulWidget {
  const _ManualPrice();

  @override
  State<_ManualPrice> createState() => _ManualPriceState();
}

class _ManualPriceState extends State<_ManualPrice> {
  final _ne = TextEditingController();
  final _en = TextEditingController();
  final _lo = TextEditingController();
  final _hi = TextEditingController();
  final _date = TextEditingController();
  final _note = TextEditingController();
  String _unit = 'kg';
  String? _error;

  Future<void> _save() async {
    final s = context.read<AppState>();
    if (!RegExp(r'^\d{4}-\d{2}-\d{2}$').hasMatch(_date.text.trim())) {
      setState(() => _error = s.t('adm_price_bad_date'));
      return;
    }
    final ok = await runAction(
      context,
      () => s.api.post('/api/admin/market-prices', {
        'item_name_ne': _ne.text.trim(),
        'item_name_en': _en.text.trim().isEmpty ? null : _en.text.trim(),
        'unit': _unit,
        'price_min': double.tryParse(_lo.text.trim()) ?? 0,
        'price_max': double.tryParse(_hi.text.trim()) ?? 0,
        'price_date_bs': _date.text.trim(),
        'source_note': _note.text.trim().isEmpty ? null : _note.text.trim(),
      }),
      done: s.t('adm_price_saved'),
    );
    if (ok && mounted) Navigator.pop(context);
  }

  @override
  Widget build(BuildContext context) {
    final s = context.watch<AppState>();
    return ConstrainedBox(
      constraints: const BoxConstraints(maxWidth: 520),
      child: ListView(
        shrinkWrap: true,
        padding: const EdgeInsets.all(20),
        children: [
          Text(s.t('adm_price_form'), style: const TextStyle(fontSize: 18, fontWeight: FontWeight.w700)),
          const SizedBox(height: 6),
          Text(s.t('adm_price_help'), style: const TextStyle(color: KsColors.muted)),
          const SizedBox(height: 12),
          TextField(
            controller: _ne,
            decoration: InputDecoration(labelText: s.t('adm_price_item_ne')),
          ),
          const SizedBox(height: 10),
          TextField(
            controller: _en,
            decoration: InputDecoration(labelText: s.t('adm_price_item_en')),
          ),
          const SizedBox(height: 10),
          KsDropdown<String>(
            label: s.t('adm_price_unit'),
            value: _unit,
            items: const ['kg', 'dozen', 'piece'],
            itemLabel: s.unitLabel,
            onChanged: (u) => _unit = u,
          ),
          const SizedBox(height: 10),
          KsPair(
            KsNumberField(controller: _lo, label: s.t('adm_price_min')),
            KsNumberField(controller: _hi, label: s.t('adm_price_max')),
          ),
          const SizedBox(height: 10),
          TextField(
            controller: _date,
            decoration: InputDecoration(labelText: s.t('adm_price_date'), hintText: '2083-08-05'),
          ),
          const SizedBox(height: 10),
          TextField(
            controller: _note,
            decoration: InputDecoration(labelText: s.t('adm_price_source')),
          ),
          if (_error != null)
            Padding(
              padding: const EdgeInsets.only(top: 8),
              child: Text(_error!, style: const TextStyle(color: KsColors.red)),
            ),
          const SizedBox(height: 12),
          FilledButton(onPressed: _save, child: Text(s.t('adm_price_save'))),
        ],
      ),
    );
  }
}
