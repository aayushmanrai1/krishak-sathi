import 'dart:typed_data';

import 'package:flutter/material.dart';
import 'package:provider/provider.dart';

import '../api/api_client.dart';
import '../i18n/numbers.dart';
import '../state/app_state.dart';
import '../theme.dart';
import 'common.dart';
import 'ks_widgets.dart';

/// Shared helpers for all screens: responsive layout, loading, messages, formatting.
/// Status: Implemented (24 Nov 2026).

// ---------------------------------------------------------------- responsive layout

/// Width classes, as in Material 3: phone < 600, tablet 600–1023, wide ≥ 1024.
class Bp {
  static bool wide(BuildContext context) => MediaQuery.sizeOf(context).width >= 1024;
  static bool tablet(BuildContext context) => MediaQuery.sizeOf(context).width >= 600;

  /// Side rail instead of a bottom bar from this width.
  static bool rail(BuildContext context) => MediaQuery.sizeOf(context).width >= 840;

  /// Number of card columns for a given content width.
  static int columns(double width) => width >= 1000 ? 3 : (width >= 640 ? 2 : 1);
}

/// A scrolling page body: centred, never wider than [maxWidth], with pull-to-refresh when [onRefresh] is given.
class KsBody extends StatelessWidget {
  const KsBody({super.key, required this.children, this.maxWidth = 1100, this.onRefresh});

  final List<Widget> children;
  final double maxWidth;
  final Future<void> Function()? onRefresh;

  @override
  Widget build(BuildContext context) {
    final list = ListView(
      physics: const AlwaysScrollableScrollPhysics(),
      padding: EdgeInsets.symmetric(horizontal: Bp.tablet(context) ? 24 : 16, vertical: 12),
      children: [
        Center(
          child: ConstrainedBox(
            constraints: BoxConstraints(maxWidth: maxWidth),
            child: Column(crossAxisAlignment: CrossAxisAlignment.stretch, children: spacedList(children)),
          ),
        ),
        const SizedBox(height: 24),
      ],
    );
    return onRefresh == null ? list : RefreshIndicator(onRefresh: onRefresh!, child: list);
  }

  static List<Widget> spacedList(List<Widget> items) => [
    for (var i = 0; i < items.length; i++) ...[if (i > 0) const SizedBox(height: 12), items[i]],
  ];
}

/// Cards side by side when there is room: 1 column on a phone, 2 on a tablet, 3 on a wide screen.
class KsGrid extends StatelessWidget {
  const KsGrid({super.key, required this.children, this.maxColumns = 3});

  final List<Widget> children;
  final int maxColumns;

  @override
  Widget build(BuildContext context) {
    return LayoutBuilder(
      builder: (context, box) {
        final cols = Bp.columns(box.maxWidth).clamp(1, maxColumns);
        const gap = 12.0;
        final w = (box.maxWidth - gap * (cols - 1)) / cols;
        return Wrap(
          spacing: gap,
          runSpacing: gap,
          children: [for (final c in children) SizedBox(width: w, child: c)],
        );
      },
    );
  }
}

/// Two widgets side by side on a tablet or wider, one under the other on a phone.
class KsPair extends StatelessWidget {
  const KsPair(this.a, this.b, {super.key});

  final Widget a;
  final Widget b;

  @override
  Widget build(BuildContext context) {
    return LayoutBuilder(
      builder: (context, box) {
        if (box.maxWidth < 520) return Column(children: [a, const SizedBox(height: 12), b]);
        return Row(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            Expanded(child: a),
            const SizedBox(width: 12),
            Expanded(child: b),
          ],
        );
      },
    );
  }
}

/// A section heading, with an optional action on the right (for example "See all").
class KsSection extends StatelessWidget {
  const KsSection(this.text, {super.key, this.action});

  final String text;
  final Widget? action;

  @override
  Widget build(BuildContext context) => Padding(
    padding: const EdgeInsets.only(top: 6),
    child: Row(
      children: [
        Expanded(
          child: Text(
            text,
            style: const TextStyle(
              fontSize: 18,
              fontWeight: FontWeight.w800,
              color: KsColors.forest,
              letterSpacing: -0.2,
            ),
          ),
        ),
        ?action,
      ],
    ),
  );
}

/// White card with rounded corners and a soft shadow.
class KsCard extends StatelessWidget {
  const KsCard({super.key, required this.children, this.padding = const EdgeInsets.all(16), this.onTap});

  final List<Widget> children;
  final EdgeInsets padding;

  /// Makes the whole card tappable (an update that opens its page, 4 Dec 2026).
  final VoidCallback? onTap;

  @override
  Widget build(BuildContext context) {
    final content = Padding(
      padding: padding,
      child: Column(crossAxisAlignment: CrossAxisAlignment.stretch, children: KsBody.spacedList(children)),
    );
    return Container(
      decoration: BoxDecoration(
        color: Colors.white,
        borderRadius: BorderRadius.circular(18),
        border: Border.all(color: KsColors.lineSoft),
        boxShadow: KsShadows.card,
      ),
      child: Material(
        type: MaterialType.transparency,
        child: onTap == null
            ? content
            : InkWell(borderRadius: BorderRadius.circular(18), onTap: onTap, child: content),
      ),
    );
  }
}

/// A label with a big number, like st.metric, on a soft tile.
class KsMetric extends StatelessWidget {
  const KsMetric(this.label, this.value, {super.key, this.delta, this.icon, this.colour});

  final String label;
  final String value;
  final String? delta;
  final IconData? icon;
  final Color? colour;

  @override
  Widget build(BuildContext context) {
    final c = colour ?? KsColors.green;
    return Container(
      padding: const EdgeInsets.all(12),
      decoration: BoxDecoration(
        color: Color.alphaBlend(c.withValues(alpha: 0.06), Colors.white),
        borderRadius: BorderRadius.circular(14),
        border: Border.all(color: c.withValues(alpha: 0.12)),
      ),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Row(
            children: [
              if (icon != null) ...[Icon(icon, size: 16, color: c), const SizedBox(width: 6)],
              Expanded(
                child: Text(
                  label,
                  maxLines: 2,
                  overflow: TextOverflow.ellipsis,
                  style: const TextStyle(color: KsColors.muted, fontSize: 12.5, fontWeight: FontWeight.w600),
                ),
              ),
            ],
          ),
          const SizedBox(height: 4),
          FittedBox(
            fit: BoxFit.scaleDown,
            alignment: Alignment.centerLeft,
            child: Text(
              value,
              style: const TextStyle(
                fontSize: 21,
                fontWeight: FontWeight.w800,
                color: KsColors.ink,
                letterSpacing: -0.3,
              ),
            ),
          ),
          if (delta != null)
            Text(
              delta!,
              style: TextStyle(
                fontSize: 12,
                color: delta!.startsWith('-') ? KsColors.red : KsColors.green,
                fontWeight: FontWeight.w700,
              ),
            ),
        ],
      ),
    );
  }
}

/// Metrics in a row that wraps on small screens.
class KsMetrics extends StatelessWidget {
  const KsMetrics(this.items, {super.key});

  final List<KsMetric> items;

  @override
  Widget build(BuildContext context) => LayoutBuilder(
    builder: (context, box) {
      final per = box.maxWidth >= 520 ? items.length : (items.length == 3 ? 3 : 2);
      const gap = 10.0;
      final w = (box.maxWidth - gap * (per - 1)) / per;
      return Wrap(
        spacing: gap,
        runSpacing: gap,
        children: [for (final m in items) SizedBox(width: w, child: m)],
      );
    },
  );
}

/// A big shortcut on a home screen: coloured icon, label, arrow. Several of them go in a [KsActionGrid].
class KsActionTile extends StatelessWidget {
  const KsActionTile({super.key, required this.label, required this.icon, required this.onTap, this.colour});

  final String label;
  final IconData icon;
  final VoidCallback onTap;
  final Color? colour;

  @override
  Widget build(BuildContext context) {
    final c = colour ?? KsColors.green;
    return Container(
      decoration: BoxDecoration(
        color: Colors.white,
        borderRadius: BorderRadius.circular(18),
        border: Border.all(color: KsColors.lineSoft),
        boxShadow: KsShadows.card,
      ),
      child: Material(
        type: MaterialType.transparency,
        child: InkWell(
          borderRadius: BorderRadius.circular(18),
          onTap: onTap,
          child: Padding(
            padding: const EdgeInsets.all(14),
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              mainAxisAlignment: MainAxisAlignment.spaceBetween,
              children: [
                Row(
                  children: [
                    Container(
                      width: 40,
                      height: 40,
                      decoration: BoxDecoration(
                        color: c.withValues(alpha: 0.12),
                        borderRadius: BorderRadius.circular(12),
                      ),
                      child: Icon(icon, color: c, size: 22),
                    ),
                    const Spacer(),
                    const Icon(Icons.arrow_forward_ios_rounded, size: 14, color: KsColors.muted),
                  ],
                ),
                Text(
                  label,
                  maxLines: 2,
                  overflow: TextOverflow.ellipsis,
                  style: const TextStyle(
                    fontWeight: FontWeight.w700,
                    fontSize: 14.5,
                    color: KsColors.ink,
                    height: 1.25,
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

/// Shortcut tiles: 2 across on a phone, 3 on a tablet, up to 5 on a wide screen.
class KsActionGrid extends StatelessWidget {
  const KsActionGrid({super.key, required this.children});

  final List<Widget> children;

  @override
  Widget build(BuildContext context) => LayoutBuilder(
    builder: (context, box) {
      final cols = box.maxWidth >= 900 ? children.length.clamp(1, 5) : (box.maxWidth >= 560 ? 3 : 2);
      const gap = 12.0;
      final w = (box.maxWidth - gap * (cols - 1)) / cols;
      // Same height for every tile, room for a two-line label.
      return Wrap(
        spacing: gap,
        runSpacing: gap,
        children: [for (final c in children) SizedBox(width: w, height: 122, child: c)],
      );
    },
  );
}

// ---------------------------------------------------------------- loading

/// Loads data once (and again on pull-to-refresh or "Try again") and builds the screen from it.
class KsLoad<T> extends StatefulWidget {
  const KsLoad({super.key, required this.load, required this.builder});

  final Future<T> Function() load;
  final Widget Function(BuildContext context, T data, Future<void> Function() reload) builder;

  @override
  State<KsLoad<T>> createState() => _KsLoadState<T>();
}

class _KsLoadState<T> extends State<KsLoad<T>> {
  late Future<T> _future = widget.load();
  RefreshSignal? _signal;

  // Load again when the screen's Refresh button is pressed (see KsPage.refresh).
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

  Future<void> _reload() async {
    final next = widget.load();
    setState(() {
      _future = next;
    });
    try {
      await next;
    } catch (_) {
      // shown by the builder below
    }
  }

  @override
  Widget build(BuildContext context) {
    return FutureBuilder<T>(
      future: _future,
      builder: (context, snap) {
        if (snap.connectionState != ConnectionState.done) {
          return const Padding(
            padding: EdgeInsets.all(32),
            child: Center(child: CircularProgressIndicator()),
          );
        }
        if (snap.hasError) {
          return ErrorRetry(message: errorText(context.read<AppState>(), snap.error!), onRetry: _reload);
        }
        return widget.builder(context, snap.data as T, _reload);
      },
    );
  }
}

// ---------------------------------------------------------------- messages and actions

void showDone(BuildContext context, String text) {
  ScaffoldMessenger.of(context)
    ..hideCurrentSnackBar()
    ..showSnackBar(SnackBar(content: Text(text), behavior: SnackBarBehavior.floating));
}

void showFailed(BuildContext context, Object error) {
  final s = context.read<AppState>();
  ScaffoldMessenger.of(context)
    ..hideCurrentSnackBar()
    ..showSnackBar(
      SnackBar(content: Text(errorText(s, error)), backgroundColor: KsColors.red, behavior: SnackBarBehavior.floating),
    );
}

/// Runs a backend call; shows [done] (default "Done.") or the error. Returns true when it worked.
Future<bool> runAction(BuildContext context, Future<Object?> Function() call, {String? done}) async {
  final s = context.read<AppState>();
  try {
    await call();
    if (context.mounted) showDone(context, done ?? s.t('ord_done'));
    return true;
  } on ApiException catch (e) {
    if (context.mounted) showFailed(context, e);
    return false;
  }
}

/// A small dialog asking for a short text (a reason, a note). Returns null when cancelled.
Future<String?> askText(
  BuildContext context, {
  required String title,
  required String label,
  int minLength = 0,
  String? help,
  String? confirm,
  int maxLength = 300, // keep it at or below the backend's limit for this text
}) {
  final s = context.read<AppState>();
  final controller = TextEditingController();
  return showDialog<String>(
    context: context,
    builder: (dialogContext) {
      String? error;
      return StatefulBuilder(
        builder: (context, setState) {
          return AlertDialog(
            title: Text(title),
            content: SizedBox(
              width: 420,
              child: Column(
                mainAxisSize: MainAxisSize.min,
                crossAxisAlignment: CrossAxisAlignment.stretch,
                children: [
                  if (help != null) ...[
                    Text(help, style: const TextStyle(color: KsColors.muted)),
                    const SizedBox(height: 8),
                  ],
                  TextField(
                    controller: controller,
                    autofocus: true,
                    maxLength: maxLength,
                    maxLines: 3,
                    minLines: 1,
                    // errorMaxLines: the "write at least ..." message wraps instead of being cut off next to the
                    // character count (found in the browser, 3 Dec 2026)
                    decoration: InputDecoration(labelText: label, errorText: error, errorMaxLines: 3),
                  ),
                ],
              ),
            ),
            actions: [
              TextButton(onPressed: () => Navigator.pop(dialogContext), child: Text(s.t('sec_back'))),
              FilledButton(
                style: FilledButton.styleFrom(minimumSize: const Size(96, 44)),
                onPressed: () {
                  final text = controller.text.trim();
                  if (text.length < minLength) {
                    setState(() => error = s.t('admin_reason_needed'));
                    return;
                  }
                  Navigator.pop(dialogContext, text);
                },
                child: Text(confirm ?? title),
              ),
            ],
          );
        },
      );
    },
  );
}

/// [confirm] is the text of the yes button; without it the button repeats [title].
Future<bool> confirmDialog(BuildContext context, String title, String body, {String? confirm}) async {
  final s = context.read<AppState>();
  final ok = await showDialog<bool>(
    context: context,
    builder: (c) => AlertDialog(
      title: Text(title),
      content: Text(body),
      actions: [
        TextButton(onPressed: () => Navigator.pop(c, false), child: Text(s.t('sec_back'))),
        FilledButton(
          style: FilledButton.styleFrom(minimumSize: const Size(96, 44)),
          onPressed: () => Navigator.pop(c, true),
          child: Text(confirm ?? title),
        ),
      ],
    ),
  );
  return ok ?? false;
}

// ---------------------------------------------------------------- formatting

double asDouble(Object? v) => v is num ? v.toDouble() : double.tryParse('$v') ?? 0;

String money(AppState s, Object? amount) => '${s.t('rs')} ${formatNumber(asDouble(amount))}';

/// Nepal Standard Time is always UTC+5:45 (no daylight saving).
String localTime(Object? iso) {
  final text = '$iso';
  final parsed = DateTime.tryParse(text.endsWith('Z') || text.contains('+') ? text : '${text}Z');
  if (parsed == null) return text.length >= 16 ? text.substring(0, 16).replaceFirst('T', ' ') : text;
  final nepal = parsed.toUtc().add(const Duration(hours: 5, minutes: 45));
  String two(int n) => n.toString().padLeft(2, '0');
  return '${nepal.year}-${two(nepal.month)}-${two(nepal.day)} ${two(nepal.hour)}:${two(nepal.minute)}';
}

String isoDate(DateTime d) => '${d.year}-${d.month.toString().padLeft(2, '0')}-${d.day.toString().padLeft(2, '0')}';

String place(Map<String, dynamic> m) =>
    [m['municipality'], m['district']].where((p) => p != null && '$p'.isNotEmpty).join(', ');

String cropName(AppState s, String crop) => s.tOr('crop_$crop', crop);

/// A status chip in the right colour, with its text from [prefix] + status (ostatus_, status_, pay_, ...).
KsChip statusChip(AppState s, String prefix, String status) => KsChip(s.tOr('$prefix$status', status), status: status);

// ---------------------------------------------------------------- listing photos

/// A listing photo, downloaded with the login token and kept in memory.
class KsPhoto extends StatelessWidget {
  const KsPhoto(this.photoId, {super.key, this.size = 120, this.fill = false, this.radius = 12});

  final String photoId;
  final double size;

  /// Fill the available width at 16:9 instead of a fixed [size].
  final bool fill;
  final double radius;

  static final Map<String, Future<Uint8List?>> _cache = {};

  static void forget(String id) => _cache.remove(id);

  @override
  Widget build(BuildContext context) {
    final api = context.read<AppState>().api;
    final future = _cache.putIfAbsent(photoId, () => api.getBytes('/api/photos/$photoId'));
    final picture = FutureBuilder<Uint8List?>(
      future: future,
      builder: (context, snap) {
        if (snap.data == null) {
          return const ColoredBox(
            color: KsColors.mint,
            child: Center(child: Icon(Icons.image_outlined, color: KsColors.muted)),
          );
        }
        return Image.memory(snap.data!, fit: BoxFit.cover);
      },
    );
    return ClipRRect(
      borderRadius: BorderRadius.circular(radius),
      child: fill
          ? AspectRatio(aspectRatio: 16 / 9, child: picture)
          : SizedBox(width: size, height: size * 0.75, child: picture),
    );
  }
}

/// A small grey pill with an icon and a short text (quantity, date, place).
class KsInfoPill extends StatelessWidget {
  const KsInfoPill(this.icon, this.text, {super.key});

  final IconData icon;
  final String text;

  @override
  Widget build(BuildContext context) => Container(
    padding: const EdgeInsets.symmetric(horizontal: 9, vertical: 5),
    decoration: BoxDecoration(color: KsColors.background, borderRadius: BorderRadius.circular(10)),
    child: Row(
      mainAxisSize: MainAxisSize.min,
      children: [
        Icon(icon, size: 14, color: KsColors.muted),
        const SizedBox(width: 5),
        Flexible(
          child: Text(
            text,
            style: const TextStyle(fontSize: 12.5, fontWeight: FontWeight.w600, color: KsColors.ink),
          ),
        ),
      ],
    ),
  );
}

/// Price with its unit, large: "Rs 60" over "per kg".
class KsPriceTag extends StatelessWidget {
  const KsPriceTag({super.key, required this.price, required this.unit, this.big = true});

  final String price;
  final String unit;
  final bool big;

  @override
  Widget build(BuildContext context) => Column(
    crossAxisAlignment: CrossAxisAlignment.end,
    mainAxisSize: MainAxisSize.min,
    children: [
      Text(
        price,
        style: TextStyle(
          fontSize: big ? 20 : 16,
          fontWeight: FontWeight.w800,
          color: KsColors.green,
          letterSpacing: -0.3,
        ),
      ),
      Text(
        unit,
        style: const TextStyle(fontSize: 12, color: KsColors.muted, fontWeight: FontWeight.w600),
      ),
    ],
  );
}

/// A number box that only takes decimal numbers.
class KsNumberField extends StatelessWidget {
  const KsNumberField({super.key, required this.controller, required this.label, this.suffix});

  final TextEditingController controller;
  final String label;
  final String? suffix;

  @override
  Widget build(BuildContext context) => TextField(
    controller: controller,
    keyboardType: const TextInputType.numberWithOptions(decimal: true, signed: true),
    decoration: InputDecoration(labelText: label, suffixText: suffix),
  );
}

/// A date picker box.
class KsDateField extends StatelessWidget {
  const KsDateField({
    super.key,
    required this.label,
    required this.value,
    required this.onChanged,
    this.first,
    this.last,
  });

  final String label;
  final DateTime? value;
  final ValueChanged<DateTime?> onChanged;
  final DateTime? first;
  final DateTime? last;

  @override
  Widget build(BuildContext context) => InkWell(
    borderRadius: BorderRadius.circular(12),
    onTap: () async {
      final now = DateTime.now();
      final picked = await showDatePicker(
        context: context,
        initialDate: value ?? now,
        firstDate: first ?? now.subtract(const Duration(days: 365)),
        lastDate: last ?? now.add(const Duration(days: 365)),
      );
      if (picked != null) onChanged(picked);
    },
    child: InputDecorator(
      decoration: InputDecoration(labelText: label, suffixIcon: const Icon(Icons.calendar_month_outlined)),
      child: Text(value == null ? '—' : isoDate(value!)),
    ),
  );
}

/// A drop-down with labels from [label].
class KsDropdown<T> extends StatelessWidget {
  const KsDropdown({
    super.key,
    required this.label,
    required this.value,
    required this.items,
    required this.itemLabel,
    required this.onChanged,
  });

  final String label;
  final T value;
  final List<T> items;
  final String Function(T) itemLabel;
  final ValueChanged<T> onChanged;

  @override
  Widget build(BuildContext context) => DropdownButtonFormField<T>(
    initialValue: value,
    isExpanded: true,
    decoration: InputDecoration(labelText: label),
    items: [
      for (final i in items)
        DropdownMenuItem(
          value: i,
          child: Text(itemLabel(i), overflow: TextOverflow.ellipsis),
        ),
    ],
    onChanged: (v) {
      if (v != null) onChanged(v);
    },
  );
}

/// The pilot area: Krishak Sathi works only in Ilam and Jhapa (the student's decision, 25 Nov 2026).
/// Same list as PILOT_DISTRICTS in 1_backend_server/app/listing_rules.py; the backend refuses any other district.
const pilotDistricts = ['Ilam', 'Jhapa'];

/// Ilam / Jhapa choice that keeps [controller] filled in (in English, as the backend expects).
/// [allowAll] adds "Ilam and Jhapa" (empty value) for search filters.
class DistrictChoice extends StatefulWidget {
  const DistrictChoice({
    super.key,
    required this.controller,
    required this.label,
    this.allowAll = false,
    this.onChanged,
  });

  final TextEditingController controller;
  final String label;
  final bool allowAll;
  final VoidCallback? onChanged;

  @override
  State<DistrictChoice> createState() => _DistrictChoiceState();
}

class _DistrictChoiceState extends State<DistrictChoice> {
  @override
  void initState() {
    super.initState();
    final typed = widget.controller.text.trim().toLowerCase();
    final match = pilotDistricts.where((d) => d.toLowerCase() == typed);
    widget.controller.text = match.isNotEmpty ? match.first : (widget.allowAll ? '' : pilotDistricts.first);
  }

  @override
  Widget build(BuildContext context) {
    final s = context.watch<AppState>();
    return KsDropdown<String>(
      label: widget.label,
      value: widget.controller.text,
      items: [if (widget.allowAll) '', ...pilotDistricts],
      itemLabel: (d) => d.isEmpty ? s.t('all_districts') : s.t('dist_${d.toLowerCase()}'),
      onChanged: (d) {
        widget.controller.text = d;
        widget.onChanged?.call();
      },
    );
  }
}
