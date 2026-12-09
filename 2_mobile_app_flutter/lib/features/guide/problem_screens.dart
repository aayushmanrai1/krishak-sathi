import 'package:flutter/material.dart';
import 'package:provider/provider.dart';

import '../../api/api_client.dart';
import '../../navigation/screens.dart';
import '../../state/app_state.dart';
import '../../theme.dart';
import '../../widgets/common.dart';
import '../../widgets/ks_widgets.dart';
import '../../widgets/ui.dart';
import '../../widgets/veg_art.dart';
import '../listings/listing_widgets.dart';

/// Crop diseases and pests from the Koshi Province Agriculture Diary 2083 (backend: app/routers/crop_problems.py).
/// Tomato first. Every item and every medicine shows its page in the book. Farmers and buyers see only what an
/// admin has checked against the book and published; a held medicine (strength differs from Nepal's registered
/// list) is shown to the admin only. A guide from the book, never a diagnosis.
/// Status: PROPOSED (2 Dec 2026, supervisor list item 15), Implemented.

/// The text in the reader's language, or the other language when that one is empty.
String? pickText(AppState s, Map<String, dynamic> m, String field) {
  String? clean(Object? v) => v == null || '$v'.trim().isEmpty ? null : '$v';
  final ne = clean(m['${field}_ne']);
  final en = clean(m['${field}_en']);
  return s.language == 'en' ? (en ?? ne) : (ne ?? en);
}

/// The name in the other language, shown under the main name (null when it is the same or missing).
String? otherName(AppState s, Map<String, dynamic> m) {
  final main = pickText(s, m, 'name');
  final other = s.language == 'en' ? m['name_ne'] : m['name_en'];
  return other == null || '$other' == main ? null : '$other';
}

const _hazardKinds = {
  'extreme': KsKind.red,
  'high': KsKind.red,
  'moderate': KsKind.amber,
  'slight': KsKind.blue,
  'unlikely': KsKind.green,
};

KsKind _kindChip(String? kind) => kind == 'pest' ? KsKind.amber : KsKind.blue;

// ---------------------------------------------------------------- list for one crop

class CropProblemsScreen extends StatelessWidget {
  const CropProblemsScreen({super.key, required this.crop});

  final String crop;

  @override
  Widget build(BuildContext context) {
    final s = context.watch<AppState>();
    return KsPage(
      title: s.t('pb_title'),
      refresh: true,
      body: KsLoad<Map<String, dynamic>>(
        load: () => s.api.getMap('/api/problems', query: {'crop': crop}),
        builder: (context, page, reload) {
          final items = (page['items'] as List).cast<Map<String, dynamic>>();
          return KsBody(
            maxWidth: 860,
            onRefresh: reload,
            children: [
              Row(
                children: [
                  CropBadge(crop, size: 56),
                  const SizedBox(width: 14),
                  Expanded(
                    child: Text(
                      '${cropName(s, crop)} · ${s.t('pb_title')}',
                      style: const TextStyle(fontSize: 22, fontWeight: FontWeight.w800, color: KsColors.forest),
                    ),
                  ),
                ],
              ),
              Text(s.t('pb_intro', {'crop': cropName(s, crop)}), style: const TextStyle(height: 1.4)),
              if (items.isEmpty)
                KsNote(s.t('pb_none'), kind: KsKind.blue)
              else
                Text(s.t('pb_count', {'n': items.length}), style: const TextStyle(color: KsColors.muted)),
              KsGrid(maxColumns: 2, children: [for (final p in items) ProblemCard(problem: p)]),
              KsNote(s.t('pb_not_diagnosis'), kind: KsKind.blue),
              KsNote(s.t('pb_safety'), title: s.t('pb_safety_title')),
            ],
          );
        },
      ),
    );
  }
}

/// One disease or pest in a list: name in both languages, kind, page, the first lines of the symptoms.
class ProblemCard extends StatelessWidget {
  const ProblemCard({super.key, required this.problem});

  final Map<String, dynamic> problem;

  @override
  Widget build(BuildContext context) {
    final s = context.watch<AppState>();
    final p = problem;
    final other = otherName(s, p);
    final symptoms = pickText(s, p, 'symptoms');
    return KsCard(
      children: [
        Wrap(
          spacing: 8,
          runSpacing: 4,
          crossAxisAlignment: WrapCrossAlignment.center,
          children: [
            Text(
              pickText(s, p, 'name') ?? '${p['id']}',
              style: const TextStyle(fontWeight: FontWeight.w700, fontSize: 16, color: KsColors.ink),
            ),
            KsChip(s.t('pb_kind_${p['kind']}'), kind: _kindChip(p['kind'] as String?)),
          ],
        ),
        Text(
          [
            ?other,
            s.t('pb_source', {'source': 'Krishi Diary 2083', 'page': p['page']}),
          ].join(' · '),
          style: const TextStyle(color: KsColors.muted, fontSize: 13),
        ),
        if (symptoms != null) Text(symptoms, maxLines: 3, overflow: TextOverflow.ellipsis),
        OutlinedButton(
          onPressed: () => openScreen(context, 'problem', params: {'id': '${p['id']}'}),
          child: Text(s.t('guide_open')),
        ),
      ],
    );
  }
}

// ---------------------------------------------------------------- one disease or pest

class CropProblemDetailScreen extends StatelessWidget {
  const CropProblemDetailScreen({super.key, required this.id});

  final String id;

  @override
  Widget build(BuildContext context) {
    final s = context.watch<AppState>();
    return KsPage(
      title: s.t('pb_title'),
      refresh: true,
      body: KsLoad<Map<String, dynamic>>(
        load: () => s.api.getMap('/api/problems/${Uri.encodeComponent(id)}'),
        builder: (context, p, reload) =>
            KsBody(maxWidth: 860, onRefresh: reload, children: problemDetail(context, s, p)),
      ),
    );
  }
}

/// The parts of one problem page (also used by the widget test).
List<Widget> problemDetail(BuildContext context, AppState s, Map<String, dynamic> p) {
  final crop = '${p['crop']}';
  final meds = (p['medicines'] as List? ?? const []).cast<Map<String, dynamic>>();
  final other = otherName(s, p);
  final admin = s.role == 'admin';
  final sections = <(String, String?)>[
    ('pb_symptoms', pickText(s, p, 'symptoms')),
    ('pb_cause', p['cause_en'] as String?),
    ('pb_damage', p['damage_en'] as String?),
    ('pb_care', pickText(s, p, 'care')),
    ('pb_bio', p['biological_ne'] as String?),
  ];
  return [
    Row(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        CropBadge(crop, size: 56),
        const SizedBox(width: 14),
        Expanded(
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              Text(
                pickText(s, p, 'name') ?? '${p['id']}',
                style: const TextStyle(fontSize: 22, fontWeight: FontWeight.w800, color: KsColors.forest),
              ),
              if (other != null) Text(other, style: const TextStyle(color: KsColors.muted, fontSize: 14)),
              const SizedBox(height: 6),
              Wrap(
                spacing: 8,
                runSpacing: 6,
                children: [
                  KsChip(s.t('pb_kind_${p['kind']}'), kind: _kindChip(p['kind'] as String?)),
                  KsChip(cropName(s, crop), kind: KsKind.green),
                ],
              ),
            ],
          ),
        ),
      ],
    ),
    if (admin && p['published'] != true) KsNote(s.t('pb_not_published')),
    if (admin && p['check_note'] != null) KsNote(s.t('pb_note', {'note': p['check_note']}), kind: KsKind.gray),
    for (final (key, text) in sections)
      if (text != null && text.trim().isNotEmpty) _TextCard(title: s.t(key), text: text),
    KsSection(s.t('pb_medicines')),
    if (meds.isEmpty)
      KsNote(s.t('pb_no_medicine'), kind: KsKind.blue)
    else ...[
      KsNote(s.t('pb_medicines_or')),
      for (final m in meds) MedicineCard(medicine: m),
    ],
    KsNote(s.t('pb_safety'), title: s.t('pb_safety_title')),
    KsNote(s.t('pb_both_districts'), kind: KsKind.blue),
    KsNote(s.t('pb_missing'), kind: KsKind.gray),
    KsNote(s.t('pb_not_diagnosis'), kind: KsKind.blue),
    Text(
      s.t('pb_source', {'source': p['source'], 'page': p['page']}),
      style: const TextStyle(color: KsColors.muted, fontSize: 12.5),
    ),
    if (s.language == 'en') Text(s.t('pb_translation'), style: const TextStyle(color: KsColors.muted, fontSize: 12.5)),
    Wrap(
      spacing: 10,
      runSpacing: 10,
      children: [
        OutlinedButton.icon(
          icon: const Icon(Icons.menu_book_rounded),
          label: Text(s.t('guide_open')),
          onPressed: () => openScreen(context, 'guide_detail', params: {'crop': crop}),
        ),
        if (s.role == 'farmer')
          FilledButton.icon(
            icon: const Icon(Icons.healing_rounded),
            label: Text(s.t('gz_report_btn')),
            onPressed: () => openScreen(context, 'report', params: {if (crops.contains(crop)) 'crop': crop}),
          ),
      ],
    ),
  ];
}

class _TextCard extends StatelessWidget {
  const _TextCard({required this.title, required this.text});

  final String title;
  final String text;

  @override
  Widget build(BuildContext context) => KsCard(
    children: [
      Text(
        title,
        style: const TextStyle(fontWeight: FontWeight.w800, fontSize: 15, color: KsColors.forest),
      ),
      Text(text, style: const TextStyle(height: 1.45)),
    ],
  );
}

/// One medicine choice: the dose exactly as printed, the numbers, when, registration and hazard class.
class MedicineCard extends StatelessWidget {
  const MedicineCard({super.key, required this.medicine});

  final Map<String, dynamic> medicine;

  @override
  Widget build(BuildContext context) {
    final s = context.watch<AppState>();
    final m = medicine;
    final level = m['hazard_level'] as String?;
    final other = otherName(s, m);
    final registered = '${m['registered'] ?? ''}'.toLowerCase().startsWith('yes');
    const small = TextStyle(fontSize: 13.5, height: 1.4);
    return KsCard(
      children: [
        Text(
          '${s.t('pb_option', {'n': m['option']})} · ${pickText(s, m, 'name') ?? ''}',
          style: const TextStyle(fontWeight: FontWeight.w700, fontSize: 15.5, color: KsColors.ink),
        ),
        if (other != null) Text(other, style: const TextStyle(color: KsColors.muted, fontSize: 13)),
        Text('${s.t('pb_dose')}: ${m['dose_as_printed']}', style: small),
        if (m['amount'] != null && m['per_litres'] != null)
          Text(
            s.t('pb_dose_numbers', {'amount': m['amount'], 'unit': m['unit'] ?? '', 'litres': m['per_litres']}),
            style: small.copyWith(fontWeight: FontWeight.w600),
          ),
        if (m['when_as_printed'] != null) Text('${s.t('pb_when')}: ${m['when_as_printed']}', style: small),
        Wrap(
          spacing: 8,
          runSpacing: 6,
          children: [
            if (level != null) KsChip(s.t('pb_hazard_$level'), kind: _hazardKinds[level] ?? KsKind.gray),
            if (registered) KsChip(s.t('pb_registered', {'pages': m['list_pages'] ?? '–'}), kind: KsKind.green),
          ],
        ),
        if (m['held'] == true) KsNote(s.t('pb_held', {'note': m['check_note'] ?? ''}), kind: KsKind.red),
        if (m['held'] != true && s.role == 'admin' && m['check_note'] != null)
          Text(
            s.t('pb_note', {'note': m['check_note']}),
            style: const TextStyle(color: KsColors.amberText, fontSize: 12.5),
          ),
        Text(
          s.t('pb_source', {'source': 'Krishi Diary 2083', 'page': m['page']}),
          style: const TextStyle(color: KsColors.muted, fontSize: 12),
        ),
      ],
    );
  }
}

// ---------------------------------------------------------------- admin: load, check, publish

/// Admin > More > Crop guidance > Diseases (book): load the book rows as drafts, then check and publish each one.
class AdminProblemTable extends StatefulWidget {
  const AdminProblemTable({super.key});

  @override
  State<AdminProblemTable> createState() => _AdminProblemTableState();
}

class _AdminProblemTableState extends State<AdminProblemTable> {
  int _round = 0;

  Future<void> _loadBook() async {
    final s = context.read<AppState>();
    try {
      final out = await s.api.post('/api/admin/problems/load-book', {'update': false}) as Map<String, dynamic>;
      if (!mounted) return;
      final errors = (out['errors'] as List? ?? const []).cast<Map<String, dynamic>>();
      if (errors.isNotEmpty) {
        final e = errors.first;
        showFailed(context, ApiException('${e['file'] ?? ''} ${e['line'] ?? ''}: ${e['error']}'));
        return;
      }
      showDone(
        context,
        s.t('pb_adm_loaded', {
          'added': out['added'],
          'unchanged': out['unchanged'],
          'changed': out['changed_not_replaced'],
        }),
      );
      setState(() => _round++);
    } catch (e) {
      if (mounted) showFailed(context, e);
    }
  }

  Future<void> _set(Map<String, dynamic> p, {bool? published, bool? verified}) async {
    final s = context.read<AppState>();
    final ok = await runAction(
      context,
      () => s.api.post('/api/admin/problems/${p['id']}/publish', {
        'published': published ?? p['published'],
        'verified': verified ?? p['verified'],
      }),
    );
    if (ok && mounted) setState(() => _round++);
  }

  @override
  Widget build(BuildContext context) {
    final s = context.watch<AppState>();
    return KsLoad<Map<String, dynamic>>(
      key: ValueKey('problems-$_round'),
      load: () => s.api.getMap('/api/problems', query: {'all': 'true'}),
      builder: (context, page, reload) {
        final items = (page['items'] as List).cast<Map<String, dynamic>>();
        final checked = items.where((p) => p['verified'] == true).length;
        final published = items.where((p) => p['published'] == true).length;
        return KsBody(
          onRefresh: reload,
          children: [
            KsNote(s.t('pb_adm_intro'), kind: KsKind.blue),
            Wrap(
              spacing: 10,
              runSpacing: 10,
              children: [
                FilledButton.icon(
                  icon: const Icon(Icons.menu_book_rounded),
                  label: Text(s.t('pb_adm_load')),
                  onPressed: _loadBook,
                ),
                OutlinedButton.icon(
                  icon: const Icon(Icons.visibility_outlined),
                  label: Text(s.t('pb_open_btn')),
                  onPressed: () => openScreen(context, 'problems', params: {'crop': 'tomato'}),
                ),
              ],
            ),
            Text(
              s.t('pb_adm_summary', {'n': items.length, 'checked': checked, 'published': published}),
              style: const TextStyle(color: KsColors.muted),
            ),
            for (final p in items)
              KsCard(
                children: [
                  KsTitleRow(
                    leading: CropBadge('${p['crop']}', size: 40),
                    title: '${p['ref']} · ${p['name_ne']}',
                    chipText: p['published'] == true ? s.t('gadm_published') : null,
                    status: 'active',
                    sub: [
                      if (p['name_en'] != null) '${p['name_en']}',
                      s.t('pb_kind_${p['kind']}'),
                      'p. ${p['page']}',
                      '${s.t('pb_medicines')}: ${(p['medicines'] as List).length}',
                    ].join(' · '),
                  ),
                  for (final m in (p['medicines'] as List).cast<Map<String, dynamic>>().where((m) => m['held'] == true))
                    Text(
                      s.t('pb_held', {'note': '${m['name_en'] ?? m['name_ne']}: ${m['check_note'] ?? ''}'}),
                      style: const TextStyle(color: KsColors.red, fontSize: 12.5),
                    ),
                  if (p['check_note'] != null)
                    Text(
                      s.t('pb_note', {'note': p['check_note']}),
                      style: const TextStyle(color: KsColors.amberText, fontSize: 12.5),
                    ),
                  Wrap(
                    spacing: 16,
                    crossAxisAlignment: WrapCrossAlignment.center,
                    children: [
                      TextButton(
                        onPressed: () => openScreen(context, 'problem', params: {'id': '${p['id']}'}),
                        child: Text(s.t('guide_open')),
                      ),
                      Row(
                        mainAxisSize: MainAxisSize.min,
                        children: [
                          Switch(
                            value: p['verified'] == true,
                            onChanged: (v) => _set(p, verified: v, published: v ? null : false),
                          ),
                          Text(s.t('gadm_checked')),
                        ],
                      ),
                      Row(
                        mainAxisSize: MainAxisSize.min,
                        children: [
                          Switch(
                            value: p['published'] == true,
                            onChanged: p['verified'] == true
                                ? (v) => _set(p, published: v)
                                : (_) => showDone(context, s.t('pb_adm_needs_check')),
                          ),
                          Text(s.t('gadm_published')),
                        ],
                      ),
                    ],
                  ),
                ],
              ),
          ],
        );
      },
    );
  }
}
