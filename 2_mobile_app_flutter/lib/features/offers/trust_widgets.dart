import 'package:flutter/gestures.dart';
import 'package:flutter/material.dart';
import 'package:provider/provider.dart';

import '../../api/api_client.dart';
import '../../i18n/numbers.dart';
import '../../state/app_state.dart';
import '../../theme.dart';
import '../../widgets/common.dart';
import '../../widgets/ks_widgets.dart';
import '../../widgets/ui.dart';

/// Things that help buyers and farmers trust each other: the farmer's stars, photos with their age, and "Report".
/// Status: Proposed (3 Dec 2026, the student's request; needs supervisor approval). Implemented.

// ---------------------------------------------------------------- photo age

/// "today", "yesterday", "3 days ago" for an ISO time from the backend; null when it cannot be read.
String? photoAge(AppState s, Object? iso, {DateTime? now}) {
  final when = DateTime.tryParse('${iso ?? ''}');
  if (when == null) return null;
  final days = (now ?? DateTime.now()).toUtc().difference(when.toUtc()).inHours ~/ 24;
  if (days <= 0) return s.t('ago_today');
  if (days == 1) return s.t('ago_yesterday');
  return s.t('ago_days', {'n': days});
}

/// The photos of a listing: swipe through them; each says when it was added, so buyers know they are fresh.
class ListingPhotos extends StatefulWidget {
  const ListingPhotos({super.key, required this.item});

  final Map<String, dynamic> item;

  @override
  State<ListingPhotos> createState() => _ListingPhotosState();
}

class _ListingPhotosState extends State<ListingPhotos> {
  int _index = 0;
  final _pages = PageController();

  @override
  void dispose() {
    _pages.dispose();
    super.dispose();
  }

  void _go(int step) =>
      _pages.animateToPage(_index + step, duration: const Duration(milliseconds: 250), curve: Curves.easeOut);

  @override
  Widget build(BuildContext context) {
    final s = context.watch<AppState>();
    final ids = (widget.item['photo_ids'] as List?)?.cast<String>() ?? const [];
    if (ids.isEmpty) return const SizedBox.shrink();
    final added = {
      for (final p in (widget.item['photos'] as List? ?? const []).cast<Map<String, dynamic>>())
        '${p['id']}': p['added_at'],
    };
    final age = photoAge(s, added[ids[_index.clamp(0, ids.length - 1)]]);
    return AspectRatio(
      aspectRatio: 16 / 9,
      child: Stack(
        children: [
          PageView(
            controller: _pages,
            // a mouse can drag the photos too (on the web Flutter allows only touch by default; found 3 Dec 2026)
            scrollBehavior: ScrollConfiguration.of(context).copyWith(dragDevices: PointerDeviceKind.values.toSet()),
            onPageChanged: (i) => setState(() => _index = i),
            children: [for (final p in ids) KsPhoto(p, fill: true, radius: 0)],
          ),
          if (_index > 0)
            Positioned(
              left: 6,
              top: 0,
              bottom: 0,
              child: Center(child: _Arrow(Icons.chevron_left_rounded, s.t('photo_prev'), () => _go(-1))),
            ),
          if (_index < ids.length - 1)
            Positioned(
              right: 6,
              top: 0,
              bottom: 0,
              child: Center(child: _Arrow(Icons.chevron_right_rounded, s.t('photo_next'), () => _go(1))),
            ),
          Positioned(
            left: 8,
            bottom: 8,
            child: Wrap(
              spacing: 6,
              children: [
                if (age != null) _Badge(Icons.schedule_rounded, s.t('photo_added', {'when': age})),
                if (ids.length > 1)
                  _Badge(Icons.photo_library_outlined, s.t('photo_of', {'i': _index + 1, 'n': ids.length})),
              ],
            ),
          ),
        ],
      ),
    );
  }
}

/// A small round button over a photo: previous / next photo.
class _Arrow extends StatelessWidget {
  const _Arrow(this.icon, this.tip, this.onTap);

  final IconData icon;
  final String tip;
  final VoidCallback onTap;

  @override
  Widget build(BuildContext context) => Material(
    color: const Color(0x99000000),
    shape: const CircleBorder(),
    child: IconButton(
      tooltip: tip,
      icon: Icon(icon, color: Colors.white),
      onPressed: onTap,
    ),
  );
}

class _Badge extends StatelessWidget {
  const _Badge(this.icon, this.text);

  final IconData icon;
  final String text;

  @override
  Widget build(BuildContext context) => Container(
    padding: const EdgeInsets.symmetric(horizontal: 8, vertical: 4),
    decoration: BoxDecoration(color: const Color(0xB3000000), borderRadius: BorderRadius.circular(999)),
    child: Row(
      mainAxisSize: MainAxisSize.min,
      children: [
        Icon(icon, size: 14, color: Colors.white),
        const SizedBox(width: 4),
        Text(
          text,
          style: const TextStyle(color: Colors.white, fontSize: 12, fontWeight: FontWeight.w600),
        ),
      ],
    ),
  );
}

// ---------------------------------------------------------------- farmer stars

/// "4.5 out of 5 (1 rating)" / "(12 ratings)"; the star is an icon, because the web font has no ★ character.
String starsLine(AppState s, Object? avg, Object? n) {
  final count = (n as num?)?.toInt() ?? 0;
  return s.t(count == 1 ? 'stars_line_one' : 'stars_line', {'avg': formatNumber(asDouble(avg)), 'n': count});
}

/// [n] small gold star icons (for a comment's stars).
class StarIcons extends StatelessWidget {
  const StarIcons(this.n, {super.key});

  final int n;

  @override
  Widget build(BuildContext context) => Row(
    mainAxisSize: MainAxisSize.min,
    children: [for (var i = 0; i < n.clamp(0, 5); i++) const Icon(Icons.star_rounded, size: 14, color: KsColors.gold)],
  );
}

/// One comment: its stars as icons, then the words.
class StarComment extends StatelessWidget {
  const StarComment(this.comment, {super.key});

  final Map<String, dynamic> comment;

  @override
  Widget build(BuildContext context) => Padding(
    padding: const EdgeInsets.only(top: 2),
    child: Row(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        Padding(padding: const EdgeInsets.only(top: 2), child: StarIcons((comment['stars'] as num?)?.toInt() ?? 0)),
        const SizedBox(width: 6),
        Expanded(
          child: Text('${comment['comment'] ?? ''}', style: const TextStyle(color: KsColors.muted, fontSize: 13)),
        ),
      ],
    ),
  );
}

/// The farmer's stars from the listing's farmer_stars / farmer_ratings, or "No ratings yet".
class FarmerStars extends StatelessWidget {
  const FarmerStars({super.key, required this.item});

  final Map<String, dynamic> item;

  @override
  Widget build(BuildContext context) {
    final s = context.watch<AppState>();
    final n = (item['farmer_ratings'] as num?)?.toInt() ?? 0;
    final rated = n > 0 && item['farmer_stars'] != null;
    return Row(
      mainAxisSize: MainAxisSize.min,
      children: [
        Icon(
          rated ? Icons.star_rounded : Icons.star_outline_rounded,
          size: 16,
          color: rated ? KsColors.gold : KsColors.muted,
        ),
        const SizedBox(width: 3),
        Flexible(
          child: Text(
            rated ? starsLine(s, item['farmer_stars'], n) : s.t('stars_none'),
            style: const TextStyle(color: KsColors.muted, fontSize: 13),
          ),
        ),
      ],
    );
  }
}

/// What buyers said about a farmer (opens on tap). No buyer names are shown.
class FarmerReputation extends StatefulWidget {
  const FarmerReputation({super.key, required this.farmerId});

  final String farmerId;

  @override
  State<FarmerReputation> createState() => _FarmerReputationState();
}

class _FarmerReputationState extends State<FarmerReputation> {
  bool _open = false;

  @override
  Widget build(BuildContext context) {
    final s = context.watch<AppState>();
    const muted = TextStyle(color: KsColors.muted, fontSize: 13);
    return Column(
      crossAxisAlignment: CrossAxisAlignment.stretch,
      children: [
        SwitchListTile(
          contentPadding: EdgeInsets.zero,
          value: _open,
          title: Text(s.t('frep_show')),
          onChanged: (v) => setState(() => _open = v),
        ),
        if (_open)
          KsLoad<Map<String, dynamic>>(
            load: () => s.api.getMap('/api/farmers/${widget.farmerId}/reputation'),
            builder: (context, r, _) => Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Row(
                  children: [
                    const Icon(Icons.star_rounded, size: 16, color: KsColors.gold),
                    const SizedBox(width: 4),
                    Expanded(
                      child: Text(
                        r['average_stars'] == null
                            ? s.t('stars_none')
                            : starsLine(s, r['average_stars'], r['ratings_count']),
                      ),
                    ),
                  ],
                ),
                Text(s.t('frep_completed', {'n': r['orders_completed']}), style: muted),
                for (final c in (r['recent_comments'] as List? ?? const []).cast<Map<String, dynamic>>())
                  StarComment(c),
              ],
            ),
          ),
      ],
    );
  }
}

// ---------------------------------------------------------------- report (complaint)

/// Reasons that fit each kind of report (the backend checks the same list: app/complaint_rules.py).
const reportReasons = {
  'farmer': ['not_as_shown', 'did_not_deliver', 'rude_or_abusive', 'other'],
  'buyer': ['did_not_pay', 'did_not_come', 'rude_or_abusive', 'other'],
  'listing': ['not_as_shown', 'fake_listing', 'other'],
};

/// Report a person ([kind] 'farmer' or 'buyer', [targetId] their user id) or a listing ([kind] 'listing').
Future<bool?> showReportSheet(
  BuildContext context, {
  required String kind,
  required String targetId,
  required String title,
  String? orderId,
}) => showModalBottomSheet<bool>(
  context: context,
  isScrollControlled: true,
  useSafeArea: true,
  showDragHandle: true,
  builder: (c) => Padding(
    padding: EdgeInsets.only(bottom: MediaQuery.viewInsetsOf(c).bottom),
    child: _ReportForm(kind: kind, targetId: targetId, title: title, orderId: orderId),
  ),
);

class _ReportForm extends StatefulWidget {
  const _ReportForm({required this.kind, required this.targetId, required this.title, this.orderId});

  final String kind;
  final String targetId;
  final String title;
  final String? orderId;

  @override
  State<_ReportForm> createState() => _ReportFormState();
}

class _ReportFormState extends State<_ReportForm> {
  late String _reason = reportReasons[widget.kind]!.first;
  final _note = TextEditingController();
  bool _busy = false;
  String? _error;

  Future<void> _send() async {
    final s = context.read<AppState>();
    final note = _note.text.trim();
    if (_reason == 'other' && note.length < 3) {
      setState(() => _error = s.t('report_note'));
      return;
    }
    setState(() => _busy = true);
    try {
      final r =
          await s.api.post('/api/complaints', {
                'target_type': widget.kind == 'listing' ? 'listing' : 'user',
                'target_id': widget.targetId,
                'reason': _reason,
                'note': note.isEmpty ? null : note,
                'order_id': widget.orderId,
              })
              as Map<String, dynamic>;
      if (!mounted) return;
      showDone(context, s.t('report_sent', {'code': r['code']}));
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
    return SingleChildScrollView(
      padding: const EdgeInsets.fromLTRB(20, 8, 20, 24),
      child: Column(
        mainAxisSize: MainAxisSize.min,
        crossAxisAlignment: CrossAxisAlignment.stretch,
        children: [
          Text(widget.title, style: const TextStyle(fontSize: 18, fontWeight: FontWeight.w800)),
          const SizedBox(height: 8),
          KsNote(s.t('report_help'), kind: KsKind.blue),
          const SizedBox(height: 8),
          Text(s.t('report_reason'), style: const TextStyle(fontWeight: FontWeight.w700)),
          RadioGroup<String>(
            groupValue: _reason,
            onChanged: (v) => setState(() => _reason = v ?? _reason),
            child: Column(
              children: [
                for (final r in reportReasons[widget.kind]!)
                  RadioListTile<String>(contentPadding: EdgeInsets.zero, value: r, title: Text(s.t('reason_$r'))),
              ],
            ),
          ),
          TextField(
            controller: _note,
            maxLength: 300,
            maxLines: 3,
            minLines: 1,
            decoration: InputDecoration(labelText: s.t('report_note')),
          ),
          if (_error != null)
            Padding(
              padding: const EdgeInsets.only(bottom: 8),
              child: Text(_error!, style: const TextStyle(color: KsColors.red)),
            ),
          FilledButton.icon(
            icon: const Icon(Icons.flag_outlined),
            onPressed: _busy ? null : _send,
            label: Text(s.t('report_send')),
          ),
        ],
      ),
    );
  }
}
