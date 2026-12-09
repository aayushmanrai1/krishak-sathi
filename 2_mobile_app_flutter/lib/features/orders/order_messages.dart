import 'package:flutter/material.dart';
import 'package:provider/provider.dart';

import '../../api/api_client.dart';
import '../../state/app_state.dart';
import '../../theme.dart';
import '../../widgets/common.dart';
import '../../widgets/ks_widgets.dart';
import '../../widgets/ui.dart';

/// Messages on an order between the farmer and the buyer (shop owner).
/// Status: Proposed (3 Dec 2026, the student's request; needs supervisor approval). Implemented.
///
/// The Call button stays the main way to talk (many farmers find typing hard). Next to it:
///   * ready-made messages to tap ("The produce is ready", "Please call me", ...): no typing needed, and each person
///     reads them in their own language because only the message's key is saved;
///   * a short typed message (at most 200 characters) for people who can type.
/// Everything stays inside Krishak Sathi: no WhatsApp or Viber (the student's decision, 3 Dec 2026).
/// The rules live in the backend (1_backend_server/app/message_rules.py); this screen only shows what it allows.
/// New messages are not pushed to the phone: they show in Updates, and the Refresh button here loads them.

/// The Messages button on an order card.
class OrderMessagesButton extends StatelessWidget {
  const OrderMessagesButton({super.key, required this.orderId, required this.who});

  final String orderId;
  final String who;

  @override
  Widget build(BuildContext context) {
    final s = context.watch<AppState>();
    return Align(
      alignment: Alignment.centerLeft,
      child: OutlinedButton.icon(
        icon: const Icon(Icons.chat_bubble_outline_rounded, size: 18),
        label: Text(s.t('msg_btn')),
        onPressed: () => showOrderMessages(context, orderId: orderId, title: s.t('msg_title', {'who': who})),
      ),
    );
  }
}

/// Opens the messages of one order. [admin] = the read-only view for a reported order (the backend logs it).
Future<void> showOrderMessages(BuildContext context, {required String orderId, required String title, bool admin = false}) =>
    showModalBottomSheet<void>(
      context: context,
      isScrollControlled: true,
      useSafeArea: true,
      showDragHandle: true,
      builder: (c) => Padding(
        padding: EdgeInsets.only(bottom: MediaQuery.viewInsetsOf(c).bottom),
        child: _MessagesSheet(orderId: orderId, title: title, admin: admin),
      ),
    );

class _MessagesSheet extends StatefulWidget {
  const _MessagesSheet({required this.orderId, required this.title, required this.admin});

  final String orderId;
  final String title;
  final bool admin;

  @override
  State<_MessagesSheet> createState() => _MessagesSheetState();
}

class _MessagesSheetState extends State<_MessagesSheet> {
  final _text = TextEditingController();
  final _scroll = ScrollController();
  Map<String, dynamic>? _page;
  String? _error;
  bool _busy = false;

  String get _path => '/api/orders/${widget.orderId}/messages';

  @override
  void initState() {
    super.initState();
    _load();
  }

  @override
  void dispose() {
    _text.dispose();
    _scroll.dispose();
    super.dispose();
  }

  Future<void> _load() async {
    final s = context.read<AppState>();
    try {
      final page = await s.api.getMap(_path);
      if (!mounted) return;
      setState(() {
        _page = page;
        _error = null;
      });
      WidgetsBinding.instance.addPostFrameCallback((_) {
        if (_scroll.hasClients) _scroll.jumpTo(_scroll.position.maxScrollExtent);
      });
    } catch (e) {
      if (mounted) setState(() => _error = errorText(s, e));
    }
  }

  Future<void> _send({String? quick, String? text}) async {
    final s = context.read<AppState>();
    setState(() {
      _busy = true;
      _error = null;
    });
    try {
      await s.api.post(_path, quick != null ? {'quick': quick} : {'text': text});
      if (text != null) _text.clear();
      await _load();
    } catch (e) {
      final full = e is ApiException &&
          e.statusCode == 409 &&
          (_page?['items'] as List? ?? const []).length >= ((_page?['max_messages'] as num?) ?? 100);
      if (mounted) {
        setState(() => _error = full ? s.t('msg_full', {'n': '${_page?['max_messages'] ?? 100}'}) : errorText(s, e));
      }
    } finally {
      if (mounted) setState(() => _busy = false);
    }
  }

  @override
  Widget build(BuildContext context) {
    final s = context.watch<AppState>();
    final page = _page;
    final items = (page?['items'] as List? ?? const []).cast<Map<String, dynamic>>();
    final canWrite = page?['can_write'] == true && !widget.admin;
    final quick = (page?['quick_replies'] as List? ?? const []).cast<String>();
    final textMax = (page?['text_max'] as num?)?.toInt() ?? 200;
    final media = MediaQuery.of(context);
    final maxHeight = (media.size.height - media.viewInsets.bottom) * 0.88;
    return ConstrainedBox(
      constraints: BoxConstraints(maxHeight: maxHeight),
      child: Padding(
        padding: const EdgeInsets.fromLTRB(16, 0, 16, 16),
        child: Column(
          mainAxisSize: MainAxisSize.min,
          crossAxisAlignment: CrossAxisAlignment.stretch,
          children: [
            Row(
              children: [
                Expanded(
                  child: Text(widget.title, style: const TextStyle(fontSize: 18, fontWeight: FontWeight.w800)),
                ),
                IconButton(
                  tooltip: s.t('refresh'),
                  icon: const Icon(Icons.refresh_rounded),
                  onPressed: _busy ? null : _load,
                ),
              ],
            ),
            const SizedBox(height: 6),
            KsNote(s.t('msg_privacy'), kind: KsKind.blue, icon: Icons.lock_outline_rounded),
            if (widget.admin) ...[
              const SizedBox(height: 6),
              KsNote(s.t('msg_admin_note'), kind: KsKind.gray, icon: Icons.history_rounded),
            ],
            const SizedBox(height: 10),
            if (page == null && _error == null)
              const Padding(padding: EdgeInsets.all(24), child: Center(child: CircularProgressIndicator()))
            else if (items.isEmpty && page != null)
              Padding(
                padding: const EdgeInsets.symmetric(vertical: 12),
                child: Text(s.t('msg_none'), style: const TextStyle(color: KsColors.muted)),
              )
            else
              Flexible(
                child: ListView.builder(
                  controller: _scroll,
                  shrinkWrap: true,
                  itemCount: items.length,
                  itemBuilder: (_, i) => _Bubble(message: items[i], admin: widget.admin),
                ),
              ),
            if (_error != null) ...[
              const SizedBox(height: 8),
              KsNote(_error!, kind: KsKind.red),
            ],
            if (page != null && !canWrite && !widget.admin) ...[
              const SizedBox(height: 8),
              KsNote(s.t('msg_closed'), kind: KsKind.gray),
            ],
            if (canWrite) ...[
              const SizedBox(height: 10),
              Text(s.t('msg_quick_title'), style: const TextStyle(fontWeight: FontWeight.w700)),
              const SizedBox(height: 6),
              Wrap(
                spacing: 6,
                runSpacing: 6,
                children: [
                  for (final k in quick)
                    ActionChip(
                      key: ValueKey('quick-$k'),
                      avatar: const Icon(Icons.send_rounded, size: 16, color: KsColors.green),
                      label: Text(s.tOr('msg_q_$k', k)),
                      onPressed: _busy ? null : () => _send(quick: k),
                    ),
                ],
              ),
              const SizedBox(height: 10),
              Row(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  Expanded(
                    child: TextField(
                      key: const ValueKey('msg-text'),
                      controller: _text,
                      maxLength: textMax,
                      minLines: 1,
                      maxLines: 3,
                      textInputAction: TextInputAction.send,
                      decoration: InputDecoration(labelText: s.t('msg_type_label')),
                      onSubmitted: (_) => _sendTyped(),
                    ),
                  ),
                  const SizedBox(width: 8),
                  Padding(
                    padding: const EdgeInsets.only(top: 4),
                    child: IconButton.filled(
                      key: const ValueKey('msg-send'),
                      tooltip: s.t('msg_send'),
                      icon: const Icon(Icons.send_rounded),
                      onPressed: _busy ? null : _sendTyped,
                    ),
                  ),
                ],
              ),
            ],
          ],
        ),
      ),
    );
  }

  void _sendTyped() {
    final text = _text.text.trim();
    if (text.isEmpty || _busy) return;
    _send(text: text);
  }
}

/// One message: mine on the right in green, theirs on the left in white.
class _Bubble extends StatelessWidget {
  const _Bubble({required this.message, required this.admin});

  final Map<String, dynamic> message;
  final bool admin;

  @override
  Widget build(BuildContext context) {
    final s = context.watch<AppState>();
    final mine = message['mine'] == true;
    final quick = message['quick'] as String?;
    final role = '${message['by_role']}';
    final who = mine
        ? s.t('msg_you')
        : admin
            ? '${message['by_name']} (${s.tOr('hist_role_$role', role)})'
            : '${message['by_name']}';
    final body = quick != null ? s.tOr('msg_q_$quick', quick) : '${message['text'] ?? ''}';
    return Align(
      alignment: mine ? Alignment.centerRight : Alignment.centerLeft,
      child: ConstrainedBox(
        constraints: BoxConstraints(maxWidth: MediaQuery.sizeOf(context).width * 0.78),
        child: Container(
          margin: const EdgeInsets.symmetric(vertical: 4),
          padding: const EdgeInsets.fromLTRB(12, 8, 12, 8),
          decoration: BoxDecoration(
            color: mine ? KsColors.mint : Colors.white,
            border: Border.all(color: KsColors.line),
            borderRadius: BorderRadius.circular(14),
          ),
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              Text(
                '$who · ${localTime(message['at'])}',
                style: const TextStyle(fontSize: 12, color: KsColors.muted),
              ),
              const SizedBox(height: 2),
              Text(body, style: const TextStyle(fontSize: 15, height: 1.3)),
            ],
          ),
        ),
      ),
    );
  }
}
