import 'package:flutter/material.dart';
import 'package:provider/provider.dart';

import '../../state/app_state.dart';
import '../../theme.dart';
import '../../widgets/common.dart';
import '../../widgets/ks_widgets.dart';
import '../../widgets/ui.dart';
import '../orders/order_messages.dart';

/// Admin: complaints about people and listings (reports from farmers and buyers).
/// Dismiss, warn, suspend the person, or pause the listing; every action needs a reason and goes to the activity log.
/// A warning shows the admin's reason to the person in their Updates, never who reported them.
/// Status: Proposed (3 Dec 2026, the student's request; needs supervisor approval). Implemented.
class AdminComplaintsScreen extends StatefulWidget {
  const AdminComplaintsScreen({super.key});

  @override
  State<AdminComplaintsScreen> createState() => _AdminComplaintsScreenState();
}

class _AdminComplaintsScreenState extends State<AdminComplaintsScreen> {
  String _state = 'open';
  int _round = 0;

  void _refresh() => setState(() => _round++);

  @override
  Widget build(BuildContext context) {
    final s = context.watch<AppState>();
    return KsPage(
      refresh: true,
      title: s.t('complaints_title'),
      body: KsLoad<Map<String, dynamic>>(
        key: ValueKey('complaints-$_state-$_round'),
        load: () => s.api.getMap('/api/admin/complaints', query: {'state': _state, 'limit': 30}),
        builder: (context, data, reload) {
          final items = (data['items'] as List).cast<Map<String, dynamic>>();
          return KsBody(
            onRefresh: reload,
            maxWidth: 760,
            children: [
              Text(s.t('cmp_help'), style: const TextStyle(color: KsColors.muted)),
              SegmentedButton<String>(
                segments: [
                  ButtonSegment(value: 'open', label: Text(s.t('cmpstatus_open'))),
                  ButtonSegment(value: 'closed', label: Text(s.t('offers_closed'))),
                ],
                selected: {_state},
                onSelectionChanged: (v) => setState(() => _state = v.first),
              ),
              if (items.isEmpty) KsNote(s.t('cmp_none'), kind: KsKind.blue),
              for (final c in items) _ComplaintCard(complaint: c, onChanged: _refresh),
            ],
          );
        },
      ),
    );
  }
}

class _ComplaintCard extends StatelessWidget {
  const _ComplaintCard({required this.complaint, required this.onChanged});

  final Map<String, dynamic> complaint;
  final VoidCallback onChanged;

  @override
  Widget build(BuildContext context) {
    final s = context.watch<AppState>();
    final c = complaint;
    final status = c['status'] as String;
    final isListing = c['target_type'] == 'listing';
    final kind = isListing ? 'listing' : '${c['target_role']}';
    const muted = TextStyle(color: KsColors.muted, fontSize: 13);
    final open = (c['open_about_same'] as num?)?.toInt() ?? 0;
    final amber = FilledButton.styleFrom(backgroundColor: KsColors.amberBg, foregroundColor: KsColors.amberText);

    Future<void> act(String action, String labelKey) async {
      final why = await askText(
        context,
        title: s.t(labelKey),
        label: s.t('cmp_reason_label'),
        help: s.t('cmp_reason_help'),
        minLength: 3,
      );
      if (why == null || !context.mounted) return;
      if (await runAction(
        context,
        () => s.api.post('/api/admin/complaints/${c['id']}/action', {'action': action, 'reason': why}),
      )) {
        onChanged();
      }
    }

    return KsCard(
      children: [
        KsTitleRow(
          leading: Icon(isListing ? Icons.inventory_2_outlined : Icons.person_outline, color: KsColors.red),
          title: '${c['code']} · ${s.t('reason_${c['reason']}')}',
          chipText: s.tOr('cmpstatus_$status', status),
          status: const {
            'open': 'requested',
            'dismissed': 'closed',
            'warned': 'paused',
            'suspended': 'suspended',
            'listing_paused': 'paused',
          }[status],
          sub: s.t('cmp_about', {'name': c['target_name'], 'kind': s.t('cmp_kind_$kind')}),
        ),
        if (c['note'] != null) Text('"${c['note']}"'),
        Text(
          s.t('cmp_by', {
            'name': c['reporter_name'] ?? '-',
            'role': s.t('hist_role_${c['reporter_role'] ?? 'buyer'}'),
            'when': localTime(c['created_at']),
          }),
          style: muted,
        ),
        if (c['order_code'] != null) Text(s.t('cmp_order', {'code': c['order_code']}), style: muted),
        // The admin may read an order's messages only because this report is about that order (the backend logs it).
        if (c['order_id'] != null)
          Align(
            alignment: Alignment.centerLeft,
            child: OutlinedButton.icon(
              icon: const Icon(Icons.chat_bubble_outline_rounded, size: 18),
              label: Text(s.t('msg_admin_btn')),
              onPressed: () => showOrderMessages(
                context,
                orderId: '${c['order_id']}',
                title: '${s.t('msg_admin_btn')} · ${c['order_code'] ?? ''}',
                admin: true,
              ),
            ),
          ),
        if (status == 'open' && open > 1) KsNote(s.t('cmp_count', {'n': open})),
        if (c['target_user_status'] != null)
          Text(
            s.t('cmp_person_status', {
              'status': s.tOr('ustatus_${c['target_user_status']}', '${c['target_user_status']}'),
            }),
            style: muted,
          ),
        if (status != 'open' && c['admin_reason'] != null)
          Text(
            s.t('cmp_decision', {
              'status': s.tOr('cmpstatus_$status', status),
              'admin': c['admin_name'] ?? '',
              'reason': c['admin_reason'],
            }),
            style: muted,
          ),
        if (status == 'open')
          Wrap(
            spacing: 8,
            runSpacing: 8,
            children: [
              OutlinedButton(onPressed: () => act('dismiss', 'cmp_dismiss'), child: Text(s.t('cmp_dismiss'))),
              // amber, not FilledButton.tonal: the app theme makes tonal buttons dark green with dark text
              FilledButton(style: amber, onPressed: () => act('warn', 'cmp_warn'), child: Text(s.t('cmp_warn'))),
              if (isListing)
                FilledButton(
                  style: amber,
                  onPressed: () => act('pause_listing', 'cmp_pause'),
                  child: Text(s.t('cmp_pause')),
                ),
              if (c['target_user_status'] != 'suspended')
                FilledButton(
                  style: FilledButton.styleFrom(backgroundColor: KsColors.red),
                  onPressed: () => act('suspend', 'cmp_suspend'),
                  child: Text(s.t('cmp_suspend')),
                ),
            ],
          ),
      ],
    );
  }
}
