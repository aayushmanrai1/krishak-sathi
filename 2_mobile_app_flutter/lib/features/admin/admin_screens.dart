import 'package:flutter/material.dart';
import 'package:provider/provider.dart';

import '../../api/api_client.dart';
import '../../i18n/numbers.dart';
import '../../state/app_state.dart';
import '../../theme.dart';
import '../../widgets/common.dart';
import '../../widgets/ks_widgets.dart';
import '../../widgets/ui.dart';
import '../../widgets/veg_art.dart';
import '../guide/guide_screens.dart';
import '../guide/problem_screens.dart';
import '../listings/listing_widgets.dart';

/// Admin screens. Every change an admin makes is written to the activity log by the backend.
/// Status: Implemented (24 Nov 2026).

class AdminUsersScreen extends StatefulWidget {
  const AdminUsersScreen({super.key});

  @override
  State<AdminUsersScreen> createState() => _AdminUsersScreenState();
}

class _AdminUsersScreenState extends State<AdminUsersScreen> {
  final _q = TextEditingController();
  String _role = '';
  String _status = '';
  int _round = 0;

  void _refresh() => setState(() => _round++);

  @override
  Widget build(BuildContext context) {
    final s = context.watch<AppState>();
    return KsPage(
      refresh: true,
      title: s.t('tab_users'),
      body: KsBody(
        children: [
          TextField(
            controller: _q,
            decoration: InputDecoration(labelText: s.t('admin_search'), suffixIcon: const Icon(Icons.search)),
            onSubmitted: (_) => _refresh(),
          ),
          KsPair(
            KsDropdown<String>(
              label: s.t('admin_filter_role'),
              value: _role,
              items: const ['', 'farmer', 'buyer', 'admin'],
              itemLabel: (r) => r.isEmpty ? s.t('admin_all') : s.t('role_$r'),
              onChanged: (r) => setState(() {
                _role = r;
                _round++;
              }),
            ),
            KsDropdown<String>(
              label: s.t('admin_filter_status'),
              value: _status,
              items: const ['', 'active', 'suspended'],
              itemLabel: (v) => v.isEmpty ? s.t('admin_all') : s.t('ustatus_$v'),
              onChanged: (v) => setState(() {
                _status = v;
                _round++;
              }),
            ),
          ),
          KsLoad<Map<String, dynamic>>(
            key: ValueKey('users-$_round'),
            load: () => s.api.getMap(
              '/api/admin/users',
              query: {'role': _role, 'status': _status, 'q': _q.text.trim(), 'limit': 30},
            ),
            builder: (context, data, _) {
              final items = (data['items'] as List).cast<Map<String, dynamic>>();
              if (items.isEmpty) return KsNote(s.t('admin_no_users'), kind: KsKind.blue);
              return KsGrid(
                children: [
                  for (final u in items)
                    KsCard(
                      children: [
                        KsTitleRow(
                          title: '${u['full_name']}',
                          chipText: s.tOr('ustatus_${u['status']}', '${u['status']}'),
                          status: u['status'] == 'suspended' ? 'suspended' : 'active',
                          sub: '${u['phone']} · ${s.t('role_label', {'role': s.t('role_${u['role']}')})}',
                        ),
                        // warnings given after complaints (3 Dec 2026, Proposed)
                        if (((u['warning_count'] as num?) ?? 0) > 0)
                          Align(
                            alignment: Alignment.centerLeft,
                            child: KsChip(s.t('admin_warnings', {'n': u['warning_count']}), kind: KsKind.amber),
                          ),
                        if (u['role'] != 'admin') _SuspendButton(user: u, onChanged: _refresh),
                      ],
                    ),
                ],
              );
            },
          ),
        ],
      ),
    );
  }
}

class _SuspendButton extends StatelessWidget {
  const _SuspendButton({required this.user, required this.onChanged});

  final Map<String, dynamic> user;
  final VoidCallback onChanged;

  @override
  Widget build(BuildContext context) {
    final s = context.watch<AppState>();
    final next = user['status'] == 'active' ? 'suspended' : 'active';
    final label = s.t(next == 'suspended' ? 'admin_suspend' : 'admin_reactivate');
    return OutlinedButton(
      onPressed: () async {
        final why = await askText(context, title: label, label: s.t('admin_reason'), minLength: 3);
        if (why == null || !context.mounted) return;
        final ok = await runAction(
          context,
          () => s.api.post('/api/admin/users/${user['id']}/status', {'status': next, 'reason': why}),
        );
        if (ok) onChanged();
      },
      child: Text(label),
    );
  }
}

class AdminReportsScreen extends StatefulWidget {
  const AdminReportsScreen({super.key});

  @override
  State<AdminReportsScreen> createState() => _AdminReportsScreenState();
}

class _AdminReportsScreenState extends State<AdminReportsScreen> {
  int _round = 0;

  @override
  Widget build(BuildContext context) {
    final s = context.watch<AppState>();
    return KsPage(
      refresh: true,
      title: s.t('adm_reports_title'),
      body: KsLoad<Map<String, dynamic>>(
        key: ValueKey('rep-$_round'),
        load: () => s.api.getMap('/api/crop-reports', query: {'limit': 30}),
        builder: (context, data, reload) {
          final items = (data['items'] as List).cast<Map<String, dynamic>>();
          return KsBody(
            onRefresh: reload,
            children: [
              if (items.isEmpty) KsNote(s.t('adm_reports_none'), kind: KsKind.blue),
              KsGrid(
                maxColumns: 2,
                children: [
                  for (final r in items)
                    KsCard(
                      children: [
                        KsTitleRow(
                          title: s.t('adm_report_line', {
                            'farmer': r['farmer_name'],
                            'crop': cropName(s, '${r['crop']}'),
                            'district': r['district'] ?? '-',
                          }),
                          chipText: s.tOr('rstatus_${r['status']}', '${r['status']}'),
                          status: '${r['status']}',
                          sub: s.tOr('dur_${r['duration']}', '${r['duration']}'),
                        ),
                        Text('${r['symptoms']}'),
                        if (r['zone'] != null)
                          Text(reportZoneLine(s, r), style: const TextStyle(color: KsColors.muted, fontSize: 12.5)),
                        if (r['photo_id'] != null) KsPhoto('${r['photo_id']}', size: 220),
                        if (r['admin_note'] != null)
                          Text(
                            '${s.t('reports_admin_note')}: ${r['admin_note']}',
                            style: const TextStyle(color: KsColors.muted),
                          ),
                        Wrap(
                          spacing: 8,
                          runSpacing: 8,
                          children: [
                            for (final (status, label) in [
                              ('reviewed', 'adm_report_reviewed'),
                              ('needs_details', 'adm_report_needs'),
                              ('referred', 'adm_report_referred'),
                            ])
                              OutlinedButton(
                                style: OutlinedButton.styleFrom(minimumSize: const Size(0, 44)),
                                onPressed: () async {
                                  final note = await _reportNote(context, s.t(label));
                                  if (note == null || !context.mounted) return;
                                  final ok = await runAction(
                                    context,
                                    () => s.api.post('/api/admin/crop-reports/${r['id']}/status', {
                                      'status': status,
                                      'note': note,
                                    }),
                                  );
                                  if (ok) setState(() => _round++);
                                },
                                child: Text(s.t(label)),
                              ),
                          ],
                        ),
                      ],
                    ),
                ],
              ),
            ],
          );
        },
      ),
    );
  }
}

class AdminMonitorScreen extends StatefulWidget {
  const AdminMonitorScreen({super.key, this.issue = 'disputed'});

  /// Which orders to show first (the Home note "unpaid balance" opens the unpaid ones, 4 Dec 2026).
  final String issue;

  @override
  State<AdminMonitorScreen> createState() => _AdminMonitorScreenState();
}

class _AdminMonitorScreenState extends State<AdminMonitorScreen> {
  late String _issue = widget.issue;
  int _round = 0;

  void _refresh() => setState(() => _round++);

  @override
  Widget build(BuildContext context) {
    final s = context.watch<AppState>();
    return KsPage(
      refresh: true,
      title: s.t('adm_more_monitor'),
      body: KsBody(
        children: [
          KsDropdown<String>(
            label: s.t('admin_issue'),
            value: _issue,
            items: const ['disputed', 'unconfirmed', 'unpaid', 'accepted'],
            itemLabel: (i) => s.t('issue_$i'),
            onChanged: (i) => setState(() => _issue = i),
          ),
          KsLoad<Map<String, dynamic>>(
            key: ValueKey('mon-$_issue-$_round'),
            load: () => s.api.getMap('/api/admin/orders', query: {'issue': _issue, 'limit': 30}),
            builder: (context, data, _) {
              final items = (data['items'] as List).cast<Map<String, dynamic>>();
              if (items.isEmpty) return KsNote(s.t('admin_no_orders'), kind: KsKind.blue);
              return KsGrid(
                maxColumns: 2,
                children: [for (final o in items) _MonitorCard(order: o, onChanged: _refresh)],
              );
            },
          ),
        ],
      ),
    );
  }
}

class _MonitorCard extends StatefulWidget {
  const _MonitorCard({required this.order, required this.onChanged});

  final Map<String, dynamic> order;
  final VoidCallback onChanged;

  @override
  State<_MonitorCard> createState() => _MonitorCardState();
}

class _MonitorCardState extends State<_MonitorCard> {
  bool _payments = false;

  Future<void> _withNote(String titleKey, String path, double maxQty) async {
    final s = context.read<AppState>();
    final note = await askText(
      context,
      title: s.t(titleKey),
      label: s.t('admin_resolve_note'),
      minLength: 3,
      help: s.t('admin_deliver_help'),
    );
    if (note == null || !mounted) return;
    final ok = await runAction(
      context,
      () => s.api.post(path, {'note': note, 'quantity': double.parse(maxQty.toStringAsFixed(2))}),
    );
    if (ok) widget.onChanged();
  }

  @override
  Widget build(BuildContext context) {
    final s = context.watch<AppState>();
    final o = widget.order;
    final unit = s.unitLabel('${o['unit']}');
    final delivery = (o['delivery'] as Map?)?.cast<String, dynamic>() ?? const {};
    return KsCard(
      children: [
        KsTitleRow(
          leading: CropBadge('${o['crop']}'),
          title: '${o['code']} · ${cropName(s, '${o['crop']}')}',
          chipText: s.tOr('ostatus_${o['status']}', '${o['status']}'),
          status: '${o['status']}',
          sub: '${o['farmer_name']} → ${o['buyer_name']}',
        ),
        Text('${formatNumber(asDouble(o['quantity']))} $unit × ${money(s, o['price_per_unit'])}'),
        Wrap(
          spacing: 16,
          children: [
            Text(s.t('order_amount', {'amount': formatNumber(asDouble(o['amount_due']))})),
            Text(s.t('order_paid', {'paid': formatNumber(asDouble(o['paid']))})),
            Text(s.t('order_balance', {'balance': formatNumber(asDouble(o['balance']))})),
          ],
        ),
        if (delivery['disputed'] == true)
          KsNote(s.t('ord_disputed', {'note': delivery['dispute_note'] ?? ''}), icon: Icons.warning_amber),
        if (o['status'] == 'accepted')
          OutlinedButton(
            onPressed: () =>
                _withNote('admin_deliver', '/api/orders/${o['id']}/deliver/admin', asDouble(o['quantity'])),
            child: Text(s.t('admin_deliver')),
          ),
        if (o['status'] == 'delivered' && delivery['confirmed_at'] == null)
          OutlinedButton(
            onPressed: () => _withNote(
              'admin_resolve',
              '/api/orders/${o['id']}/delivery/resolve',
              asDouble(delivery['quantity'] ?? o['quantity']),
            ),
            child: Text(s.t('admin_resolve')),
          ),
        SwitchListTile(
          contentPadding: EdgeInsets.zero,
          value: _payments,
          title: Text(s.t('admin_pay_show')),
          onChanged: (v) => setState(() => _payments = v),
        ),
        if (_payments)
          KsLoad<List<dynamic>>(
            load: () => s.api.getList('/api/orders/${o['id']}/payments'),
            builder: (context, list, _) {
              final payments = list.cast<Map<String, dynamic>>();
              if (payments.isEmpty) return Text(s.t('pay_none'), style: const TextStyle(color: KsColors.muted));
              return Column(
                crossAxisAlignment: CrossAxisAlignment.stretch,
                children: [
                  for (final p in payments) ...[
                    Text(
                      '${s.t('pay_line', {'amount': formatNumber(asDouble(p['amount'])), 'method': s.tOr('pay_method_${p['method']}', '${p['method']}'), 'date': p['paid_on']})} — ${s.tOr('pay_status_${p['status']}', '${p['status']}')}',
                    ),
                    if (p['status'] == 'recorded' || p['status'] == 'confirmed')
                      Align(
                        alignment: Alignment.centerLeft,
                        child: TextButton(
                          onPressed: () async {
                            final why = await askText(
                              context,
                              title: s.t('admin_pay_void'),
                              label: s.t('admin_pay_reason'),
                              minLength: 3,
                            );
                            if (why == null || !context.mounted) return;
                            final ok = await runAction(
                              context,
                              () => s.api.post('/api/payments/${p['id']}/void', {'reason': why}),
                            );
                            if (ok) widget.onChanged();
                          },
                          child: Text(s.t('admin_pay_void')),
                        ),
                      ),
                  ],
                ],
              );
            },
          ),
      ],
    );
  }
}

class AdminGuidanceScreen extends StatelessWidget {
  const AdminGuidanceScreen({super.key});

  @override
  Widget build(BuildContext context) {
    final s = context.watch<AppState>();
    return DefaultTabController(
      length: 3,
      child: Scaffold(
        appBar: AppBar(
          title: KsTitle(s.t('adm_guidance_title')),
          bottom: TabBar(
            isScrollable: true,
            tabAlignment: TabAlignment.start,
            tabs: [
              Tab(text: s.t('gadm_tab_table')),
              Tab(text: s.t('gadm_tab_problems')),
              Tab(text: s.t('gadm_tab_notes')),
            ],
          ),
        ),
        body: const TabBarView(children: [_PracticeTable(), AdminProblemTable(), _GuideNotes()]),
      ),
    );
  }
}

/// Every crop-practice row from the book, with Checked / Published switches and the CSV import (25 Nov 2026).
class _PracticeTable extends StatefulWidget {
  const _PracticeTable();

  @override
  State<_PracticeTable> createState() => _PracticeTableState();
}

class _PracticeTableState extends State<_PracticeTable> {
  int _round = 0;
  String _crop = '';

  Future<void> _import() async {
    final s = context.read<AppState>();
    final done = await showDialog<bool>(
      context: context,
      builder: (_) => const _CsvImportDialog(path: '/api/admin/practices/import', withPublish: true),
    );
    if (done == true && mounted) setState(() => _round++);
    if (done == true && mounted) showDone(context, s.t('ord_done'));
  }

  Future<void> _set(Map<String, dynamic> p, {bool? published, bool? verified}) async {
    final s = context.read<AppState>();
    final ok = await runAction(
      context,
      () => s.api.post('/api/admin/practices/${p['id']}/publish', {
        'published': published ?? p['published'],
        'verified': verified ?? p['verified'],
      }),
    );
    if (ok && mounted) setState(() => _round++);
  }

  Future<void> _publishChecked(List<Map<String, dynamic>> items) async {
    final s = context.read<AppState>();
    for (final p in items.where((p) => p['verified'] == true && p['published'] != true)) {
      await s.api.post('/api/admin/practices/${p['id']}/publish', {'published': true, 'verified': true});
    }
    if (mounted) {
      showDone(context, s.t('ord_done'));
      setState(() => _round++);
    }
  }

  /// "Check and publish all": only after the admin ticks that they compared every row with the book.
  Future<void> _publishAll() async {
    final s = context.read<AppState>();
    var ticked = false;
    final go = await showDialog<bool>(
      context: context,
      builder: (c) => StatefulBuilder(
        builder: (c, setDialog) => AlertDialog(
          title: Text(s.t('gadm_publish_all_title')),
          content: Column(
            mainAxisSize: MainAxisSize.min,
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              Text(s.t('gadm_publish_all_body'), style: const TextStyle(height: 1.4)),
              const SizedBox(height: 8),
              CheckboxListTile(
                contentPadding: EdgeInsets.zero,
                value: ticked,
                title: Text(s.t('gadm_publish_all_confirm')),
                onChanged: (v) => setDialog(() => ticked = v ?? false),
              ),
            ],
          ),
          actions: [
            TextButton(onPressed: () => Navigator.pop(c, false), child: Text(s.t('zg_cancel'))),
            FilledButton(onPressed: ticked ? () => Navigator.pop(c, true) : null, child: Text(s.t('gadm_publish_all'))),
          ],
        ),
      ),
    );
    if (go != true || !mounted) return;
    try {
      final out =
          await s.api.post('/api/admin/practices/publish-all', {
                'i_checked_against_the_book': true,
                if (_crop.isNotEmpty) 'crop': _crop,
              })
              as Map<String, dynamic>;
      if (!mounted) return;
      showDone(context, s.t('gadm_publish_all_done', {'n': out['published']}));
      setState(() => _round++);
    } catch (e) {
      if (mounted) showFailed(context, e);
    }
  }

  @override
  Widget build(BuildContext context) {
    final s = context.watch<AppState>();
    return KsLoad<Map<String, dynamic>>(
      key: ValueKey('ptable-$_round-$_crop'),
      load: () => s.api.getMap('/api/practices', query: {'all': 'true', if (_crop.isNotEmpty) 'crop': _crop}),
      builder: (context, page, reload) {
        final items = (page['items'] as List).cast<Map<String, dynamic>>();
        final published = items.where((p) => p['published'] == true).length;
        return KsBody(
          onRefresh: reload,
          children: [
            KsNote(s.t('gadm_table_help'), kind: KsKind.blue),
            Wrap(
              spacing: 10,
              runSpacing: 10,
              children: [
                FilledButton.icon(
                  icon: const Icon(Icons.upload_file_rounded),
                  label: Text(s.t('gadm_import')),
                  onPressed: _import,
                ),
                OutlinedButton.icon(
                  icon: const Icon(Icons.done_all_rounded),
                  label: Text(s.t('gadm_publish_checked')),
                  onPressed: () => _publishChecked(items),
                ),
                if (published < items.length)
                  OutlinedButton.icon(
                    icon: const Icon(Icons.fact_check_rounded),
                    label: Text(s.t('gadm_publish_all')),
                    onPressed: _publishAll,
                  ),
              ],
            ),
            KsDropdown<String>(
              label: s.t('filter_crop'),
              value: _crop,
              items: const ['', ...crops],
              itemLabel: (c) => c.isEmpty ? s.t('ord_all') : cropName(s, c),
              onChanged: (c) => setState(() => _crop = c),
            ),
            Text(
              s.t('gadm_rows', {'n': items.length, 'published': published}),
              style: const TextStyle(color: KsColors.muted),
            ),
            for (final p in items)
              KsCard(
                children: [
                  KsTitleRow(
                    leading: CropBadge(p['crop'] as String, size: 40),
                    title: '${p['varieties']}',
                    sub: '${p['group_ne'] ?? ''} · p. ${p['page']}',
                  ),
                  Text(
                    '${s.t('gz_zone_column')}: ${p['timing']['high_hills'] ?? '–'} / ${p['timing']['mid_hills'] ?? '–'} / ${p['timing']['terai'] ?? '–'}',
                    style: const TextStyle(fontSize: 13),
                  ),
                  Text(
                    '${s.t('gz_compost')} ${p['per_ropani']['compost']['text'] ?? '–'} · ${s.t('gz_urea')} ${p['per_ropani']['urea']['text'] ?? '–'} · '
                    '${s.t('gz_dap')} ${p['per_ropani']['dap']['text'] ?? '–'} · ${s.t('gz_mop')} ${p['per_ropani']['mop']['text'] ?? '–'} · '
                    '${s.t('gz_seed')} ${p['seed']['text'] ?? '–'}',
                    style: const TextStyle(fontSize: 13, color: KsColors.muted),
                  ),
                  if (p['check_note'] != null)
                    Text(
                      s.t('gz_check_note', {'note': p['check_note']}),
                      style: const TextStyle(color: KsColors.amberText, fontSize: 12.5),
                    ),
                  Wrap(
                    spacing: 16,
                    children: [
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
                            onChanged: p['verified'] == true ? (v) => _set(p, published: v) : null,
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

/// The older free-text guide per crop (now shown as "Notes from the admin").
class _GuideNotes extends StatefulWidget {
  const _GuideNotes();

  @override
  State<_GuideNotes> createState() => _GuideNotesState();
}

class _GuideNotesState extends State<_GuideNotes> {
  String _crop = crops.first;

  @override
  Widget build(BuildContext context) {
    final s = context.watch<AppState>();
    return KsBody(
      maxWidth: 760,
      children: [
        KsNote(s.t('adm_guidance_help')),
        KsDropdown<String>(
          label: s.t('filter_crop'),
          value: _crop,
          items: crops,
          itemLabel: (c) => cropName(s, c),
          onChanged: (c) => setState(() => _crop = c),
        ),
        KsLoad<Map<String, dynamic>>(
          key: ValueKey('ag-$_crop'),
          load: () async {
            try {
              return await s.api.getMap('/api/guides/$_crop');
            } on ApiException catch (e) {
              if (e.statusCode == 404) return <String, dynamic>{};
              rethrow;
            }
          },
          builder: (context, g, _) => _GuideForm(crop: _crop, guide: g),
        ),
      ],
    );
  }
}

/// Paste CSV text and import it (crop practices or input shops).
class _CsvImportDialog extends StatefulWidget {
  const _CsvImportDialog({required this.path, this.withPublish = false});

  final String path;
  final bool withPublish;

  @override
  State<_CsvImportDialog> createState() => _CsvImportDialogState();
}

class _CsvImportDialogState extends State<_CsvImportDialog> {
  final _csv = TextEditingController();
  bool _publish = false;
  String? _message;
  bool _busy = false;

  Future<void> _send() async {
    final s = context.read<AppState>();
    setState(() => _busy = true);
    try {
      final out = await s.api.post(widget.path, {'csv': _csv.text, 'publish': _publish}) as Map<String, dynamic>;
      final errors = (out['errors'] as List).cast<Map<String, dynamic>>();
      if (errors.isNotEmpty) {
        setState(
          () => _message = s.t('gadm_import_errors', {
            'errors': [for (final e in errors.take(5)) '${e['line']}: ${e['error']}'].join('; '),
          }),
        );
      } else if (mounted) {
        showDone(context, s.t('gadm_imported', {'added': out['added'], 'updated': out['updated']}));
        Navigator.pop(context, true);
      }
    } on ApiException catch (e) {
      setState(() => _message = errorText(s, e));
    } finally {
      if (mounted) setState(() => _busy = false);
    }
  }

  @override
  Widget build(BuildContext context) {
    final s = context.watch<AppState>();
    return AlertDialog(
      title: Text(widget.withPublish ? s.t('gadm_import') : s.t('shops_import')),
      content: SizedBox(
        width: 560,
        child: Column(
          mainAxisSize: MainAxisSize.min,
          crossAxisAlignment: CrossAxisAlignment.stretch,
          children: [
            Text(
              widget.withPublish ? s.t('gadm_import_help') : s.t('shops_import_help'),
              style: const TextStyle(color: KsColors.muted),
            ),
            const SizedBox(height: 10),
            TextField(
              controller: _csv,
              maxLines: 10,
              minLines: 6,
              style: const TextStyle(fontFamily: 'monospace', fontSize: 12),
            ),
            if (widget.withPublish)
              CheckboxListTile(
                contentPadding: EdgeInsets.zero,
                value: _publish,
                title: Text(s.t('gadm_import_publish')),
                onChanged: (v) => setState(() => _publish = v ?? false),
              ),
            if (_message != null) KsNote(_message!, kind: KsKind.red),
          ],
        ),
      ),
      actions: [
        TextButton(onPressed: () => Navigator.pop(context), child: Text(s.t('zg_cancel'))),
        FilledButton(onPressed: _busy ? null : _send, child: Text(s.t('gadm_import'))),
      ],
    );
  }
}

/// The admin's note for a crop report, with ready answers to pick from (25 Nov 2026).
Future<String?> _reportNote(BuildContext context, String title) {
  final s = context.read<AppState>();
  final controller = TextEditingController();
  return showDialog<String>(
    context: context,
    builder: (dialogContext) => StatefulBuilder(
      builder: (context, setState) => AlertDialog(
        title: Text(title),
        content: SizedBox(
          width: 460,
          child: Column(
            mainAxisSize: MainAxisSize.min,
            crossAxisAlignment: CrossAxisAlignment.stretch,
            children: [
              Text(s.t('rep_answer_ready'), style: const TextStyle(fontWeight: FontWeight.w700)),
              const SizedBox(height: 6),
              Wrap(
                spacing: 6,
                runSpacing: 6,
                children: [
                  for (final key in ['rep_answer_photo', 'rep_answer_visit', 'rep_answer_officer', 'rep_answer_more'])
                    ActionChip(
                      label: Text(s.t(key), maxLines: 2),
                      onPressed: () => setState(() => controller.text = s.t(key)),
                    ),
                ],
              ),
              const SizedBox(height: 10),
              TextField(
                controller: controller,
                maxLength: 300,
                maxLines: 3,
                decoration: InputDecoration(labelText: s.t('adm_report_note')),
              ),
            ],
          ),
        ),
        actions: [
          TextButton(onPressed: () => Navigator.pop(dialogContext), child: Text(s.t('zg_cancel'))),
          FilledButton(
            onPressed: () {
              if (controller.text.trim().length >= 3) Navigator.pop(dialogContext, controller.text.trim());
            },
            child: Text(title),
          ),
        ],
      ),
    ),
  );
}

class _GuideForm extends StatefulWidget {
  const _GuideForm({required this.crop, required this.guide});

  final String crop;
  final Map<String, dynamic> guide;

  @override
  State<_GuideForm> createState() => _GuideFormState();
}

class _GuideFormState extends State<_GuideForm> {
  late final Map<String, TextEditingController> _c = {
    for (final f in ['seed_rate', 'compost', 'fertilizer', 'timing', 'source', 'seed_unit'])
      f: TextEditingController(text: '${widget.guide[f] ?? ''}'),
    'seed_per_ropani': TextEditingController(text: '${widget.guide['seed_per_ropani'] ?? ''}'),
    'compost_kg_per_ropani': TextEditingController(text: '${widget.guide['compost_kg_per_ropani'] ?? ''}'),
  };
  late bool _published = widget.guide['published'] == true;

  Future<void> _save() async {
    final s = context.read<AppState>();
    String? text(String f) => _c[f]!.text.trim().isEmpty ? null : _c[f]!.text.trim();
    double? number(String f) {
      final v = double.tryParse(_c[f]!.text.trim());
      return v == null || v == 0 ? null : v;
    }

    await runAction(
      context,
      () => s.api.put('/api/admin/guides/${widget.crop}', {
        'seed_rate': text('seed_rate'),
        'compost': text('compost'),
        'fertilizer': text('fertilizer'),
        'timing': text('timing'),
        'source': _c['source']!.text.trim(),
        'seed_per_ropani': number('seed_per_ropani'),
        'seed_unit': text('seed_unit'),
        'compost_kg_per_ropani': number('compost_kg_per_ropani'),
        'published': _published,
      }),
      done: s.t('adm_g_saved'),
    );
  }

  @override
  Widget build(BuildContext context) {
    final s = context.watch<AppState>();
    Widget field(String f, String label) => TextField(
      controller: _c[f],
      decoration: InputDecoration(labelText: s.t(label)),
    );
    return Column(
      crossAxisAlignment: CrossAxisAlignment.stretch,
      children: KsBody.spacedList([
        field('seed_rate', 'adm_g_seed_rate'),
        field('compost', 'adm_g_compost'),
        field('fertilizer', 'adm_g_fert'),
        field('timing', 'adm_g_timing'),
        field('source', 'adm_g_source'),
        KsPair(
          KsNumberField(controller: _c['seed_per_ropani']!, label: s.t('adm_g_seed_num')),
          field('seed_unit', 'adm_g_seed_unit'),
        ),
        KsNumberField(controller: _c['compost_kg_per_ropani']!, label: s.t('adm_g_compost_num')),
        SwitchListTile(
          contentPadding: EdgeInsets.zero,
          value: _published,
          title: Text(s.t('adm_g_published')),
          onChanged: (v) => setState(() => _published = v),
        ),
        FilledButton(onPressed: _save, child: Text(s.t('adm_g_save'))),
      ]),
    );
  }
}

class AdminShopsScreen extends StatefulWidget {
  const AdminShopsScreen({super.key});

  @override
  State<AdminShopsScreen> createState() => _AdminShopsScreenState();
}

class _AdminShopsScreenState extends State<AdminShopsScreen> {
  int _round = 0;

  void _refresh() => setState(() => _round++);

  Future<void> _add() async {
    final s = context.read<AppState>();
    final c = {
      for (final f in ['name', 'district', 'municipality', 'products', 'phone']) f: TextEditingController(),
    };
    final saved = await showDialog<bool>(
      context: context,
      builder: (d) => AlertDialog(
        title: Text(s.t('adm_shops_add')),
        content: SizedBox(
          width: 440,
          child: Column(
            mainAxisSize: MainAxisSize.min,
            children: [
              for (final (f, label) in [
                ('name', 'adm_shop_name'),
                ('district', 'adm_shop_district'),
                ('municipality', 'adm_shop_municipality'),
                ('products', 'adm_shop_products'),
                ('phone', 'adm_shop_phone'),
              ])
                Padding(
                  padding: const EdgeInsets.only(bottom: 8),
                  child: TextField(
                    controller: c[f],
                    decoration: InputDecoration(labelText: s.t(label)),
                  ),
                ),
            ],
          ),
        ),
        actions: [
          TextButton(onPressed: () => Navigator.pop(d, false), child: Text(s.t('sec_back'))),
          FilledButton(
            style: FilledButton.styleFrom(minimumSize: const Size(96, 44)),
            onPressed: () async {
              final ok = await runAction(
                d,
                () => s.api.post('/api/input-shops', {
                  'name': c['name']!.text.trim(),
                  'district': c['district']!.text.trim(),
                  'municipality': c['municipality']!.text.trim().isEmpty ? null : c['municipality']!.text.trim(),
                  'products': c['products']!.text.trim(),
                  'phone': c['phone']!.text.trim().isEmpty ? null : c['phone']!.text.trim(),
                }),
                done: s.t('adm_shop_saved'),
              );
              if (ok && d.mounted) Navigator.pop(d, true);
            },
            child: Text(s.t('adm_shop_save')),
          ),
        ],
      ),
    );
    if (saved == true) _refresh();
  }

  @override
  Widget build(BuildContext context) {
    final s = context.watch<AppState>();
    return KsPage(
      refresh: true,
      title: s.t('adm_shops_title'),
      body: KsLoad<Map<String, dynamic>>(
        key: ValueKey('ashops-$_round'),
        load: () => s.api.getMap('/api/input-shops'),
        builder: (context, data, reload) {
          final items = (data['items'] as List).cast<Map<String, dynamic>>();
          return KsBody(
            onRefresh: reload,
            children: [
              Wrap(
                spacing: 10,
                runSpacing: 10,
                children: [
                  FilledButton.icon(icon: const Icon(Icons.add), label: Text(s.t('adm_shops_add')), onPressed: _add),
                  OutlinedButton.icon(
                    icon: const Icon(Icons.upload_file_rounded),
                    label: Text(s.t('shops_import')),
                    onPressed: () async {
                      final done = await showDialog<bool>(
                        context: context,
                        builder: (_) => const _CsvImportDialog(path: '/api/admin/input-shops/import'),
                      );
                      if (done == true) _refresh();
                    },
                  ),
                ],
              ),
              if (items.isEmpty) KsNote(s.t('adm_shops_none'), kind: KsKind.blue),
              KsGrid(
                children: [
                  for (final sh in items)
                    KsCard(
                      children: [
                        KsTitleRow(
                          title: '${sh['name']}',
                          chipText: s.t(sh['active'] == true ? 'status_active' : 'status_paused'),
                          status: sh['active'] == true ? 'active' : 'paused',
                          sub: '${place(sh)} · ${sh['products']}',
                        ),
                        OutlinedButton(
                          onPressed: () async {
                            final ok = await runAction(
                              context,
                              () => s.api.post('/api/admin/input-shops/${sh['id']}/active', {
                                'active': sh['active'] != true,
                              }),
                            );
                            if (ok) _refresh();
                          },
                          child: Text(s.t(sh['active'] == true ? 'adm_shop_hide' : 'adm_shop_show')),
                        ),
                      ],
                    ),
                ],
              ),
            ],
          );
        },
      ),
    );
  }
}

class AdminActivityScreen extends StatelessWidget {
  const AdminActivityScreen({super.key});

  @override
  Widget build(BuildContext context) {
    final s = context.watch<AppState>();
    return KsPage(
      refresh: true,
      title: s.t('admin_activity'),
      body: KsLoad<Map<String, dynamic>>(
        load: () => s.api.getMap('/api/admin/activity', query: {'limit': 50}),
        builder: (context, data, reload) {
          final items = (data['items'] as List).cast<Map<String, dynamic>>();
          return KsBody(
            maxWidth: 860,
            onRefresh: reload,
            children: [
              if (items.isEmpty) KsNote(s.t('admin_no_activity'), kind: KsKind.blue),
              for (final a in items)
                KsCard(
                  children: [
                    Text.rich(
                      TextSpan(
                        children: [
                          TextSpan(text: '${localTime(a['created_at'])} · '),
                          TextSpan(
                            text: '${a['admin_name']}',
                            style: const TextStyle(fontWeight: FontWeight.w700),
                          ),
                          TextSpan(
                            text:
                                ' · ${s.tOr('act_${a['action']}', '${a['action']}')} · ${a['target_label'] ?? '(${a['target_type']})'}',
                          ),
                        ],
                      ),
                    ),
                    if (a['detail'] != null) Text('${a['detail']}', style: const TextStyle(color: KsColors.muted)),
                  ],
                ),
            ],
          );
        },
      ),
    );
  }
}
