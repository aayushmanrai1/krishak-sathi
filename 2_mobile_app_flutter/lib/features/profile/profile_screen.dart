import 'package:flutter/material.dart';
import 'package:provider/provider.dart';

import '../../i18n/strings.dart';
import '../../navigation/screens.dart';
import '../../state/app_state.dart';
import '../../theme.dart';
import '../../widgets/avatar.dart';
import '../../widgets/common.dart';
import '../../widgets/ks_widgets.dart';
import '../../widgets/ui.dart';
import '../shop/shop_screens.dart';
import 'profile_picture.dart';

/// Who is logged in, profile picture (Proposed, 4 Dec 2026), language, change phone, add email, the buyer's shop, log out.
/// Status: Implemented (24 Nov 2026).
class ProfileScreen extends StatelessWidget {
  const ProfileScreen({super.key});

  @override
  Widget build(BuildContext context) {
    final s = context.watch<AppState>();
    final user = s.user!;
    return KsPage(
      title: s.t('profile_title'),
      body: KsBody(
        maxWidth: 760,
        children: [
          KsHero(
            leading: KsAvatar(name: user.fullName, avatar: user.avatar, userId: user.id, size: 52, ring: true),
            label: s.t('role_${user.role}'),
            big: user.fullName,
          ),
          KsCard(
            children: [
              KsRows([(s.t('phone'), user.phone), if (user.email != null) (s.t('email'), user.email!)]),
            ],
          ),
          Text(
            s.t('profile_language'),
            style: const TextStyle(fontWeight: FontWeight.w600, color: KsColors.ink),
          ),
          SegmentedButton<String>(
            segments: [for (final lang in languages) ButtonSegment(value: lang, label: Text(languageNames[lang]!))],
            selected: {s.language ?? 'ne'},
            onSelectionChanged: (choice) => s.setLanguage(choice.first),
          ),
          // ready-made picture or own photo (Proposed, 4 Dec 2026); below the language so that stays in view
          const ProfilePictureCard(),
          if (user.role == 'farmer')
            OutlinedButton.icon(
              icon: const Icon(Icons.terrain_rounded),
              label: Text(s.t('farm_title')),
              onPressed: () => openScreen(context, 'my_farm'),
            ),
          // Shop owners: their shops on their own page, like the farmer's "My farm" (4 Dec 2026; the list used to sit
          // here at the bottom of Profile).
          if (user.role == 'buyer')
            OutlinedButton.icon(
              key: const ValueKey('profile-my-shops'),
              icon: const Icon(Icons.storefront_rounded),
              label: Text(s.t('myshops_title')),
              onPressed: () => openMyShops(context),
            ),
          const _CodeChange(kind: _Change.phone),
          if (user.email == null) const _CodeChange(kind: _Change.email),
          const Divider(),
          KsNote(s.t('profile_about'), kind: KsKind.blue),
          OutlinedButton.icon(
            onPressed: () => s.logout(),
            style: OutlinedButton.styleFrom(foregroundColor: KsColors.red),
            icon: const Icon(Icons.logout_rounded),
            label: Text(s.t('logout')),
          ),
          Text(s.t('app_version_note'), style: const TextStyle(color: KsColors.muted, fontSize: 12)),
        ],
      ),
    );
  }
}

enum _Change { phone, email }

/// Change the phone number, or add an email: a code, then the code + your password.
class _CodeChange extends StatefulWidget {
  const _CodeChange({required this.kind});

  final _Change kind;

  @override
  State<_CodeChange> createState() => _CodeChangeState();
}

class _CodeChangeState extends State<_CodeChange> {
  final _value = TextEditingController();
  final _code = TextEditingController();
  final _password = TextEditingController();
  String? _sentTo;
  bool _busy = false;
  String? _error;

  bool get _phone => widget.kind == _Change.phone;
  String get _path => _phone ? '/api/me/phone' : '/api/me/email';
  String get _field => _phone ? 'phone' : 'email';

  Future<void> _send() async {
    final s = context.read<AppState>();
    setState(() {
      _busy = true;
      _error = null;
    });
    try {
      final r = await s.api.post('$_path/otp', {_field: _value.text.trim()}) as Map<String, dynamic>;
      setState(() => _sentTo = '${r['sent_to'] ?? ''}');
    } catch (e) {
      setState(() => _error = errorText(s, e));
    } finally {
      if (mounted) setState(() => _busy = false);
    }
  }

  Future<void> _finish() async {
    final s = context.read<AppState>();
    if (!RegExp(r'^\d{6}$').hasMatch(_code.text.trim())) {
      setState(() => _error = s.t('sec_bad_code'));
      return;
    }
    setState(() {
      _busy = true;
      _error = null;
    });
    try {
      final proof =
          await s.api.post('$_path/verify', {_field: _value.text.trim(), 'code': _code.text.trim()})
              as Map<String, dynamic>;
      await s.api.put(_path, {'proof_token': proof['proof_token'], 'password': _password.text});
      s.updateUser(await s.api.me());
      if (!mounted) return;
      showDone(context, s.t(_phone ? 'chg_done' : 'em_done'));
      setState(() {
        _sentTo = null;
        _value.clear();
        _code.clear();
        _password.clear();
      });
    } catch (e) {
      setState(() => _error = errorText(s, e));
    } finally {
      if (mounted) setState(() => _busy = false);
    }
  }

  @override
  Widget build(BuildContext context) {
    final s = context.watch<AppState>();
    return Card(
      child: Theme(
        data: Theme.of(context).copyWith(dividerColor: Colors.transparent),
        child: ExpansionTile(
          title: Text(s.t(_phone ? 'chg_title' : 'em_title')),
          childrenPadding: const EdgeInsets.fromLTRB(16, 0, 16, 16),
          expandedCrossAxisAlignment: CrossAxisAlignment.stretch,
          children: KsBody.spacedList([
            if (_phone)
              Text(s.t('chg_current', {'phone': s.user?.phone ?? ''}), style: const TextStyle(color: KsColors.muted)),
            Text(s.t(_phone ? 'chg_help' : 'em_help'), style: const TextStyle(color: KsColors.muted)),
            if (_sentTo == null) ...[
              TextField(
                controller: _value,
                keyboardType: _phone ? TextInputType.phone : TextInputType.emailAddress,
                decoration: InputDecoration(
                  labelText: s.t(_phone ? 'chg_new' : 'em_new'),
                  hintText: _phone ? '98XXXXXXXX' : 'name@example.com',
                ),
              ),
              FilledButton(onPressed: _busy ? null : _send, child: Text(s.t('chg_send'))),
            ] else ...[
              KsNote(s.t('sec_code_sent_to', {'to': _sentTo}), kind: KsKind.blue),
              TextField(
                controller: _code,
                keyboardType: TextInputType.number,
                maxLength: 6,
                decoration: InputDecoration(labelText: s.t('chg_code'), counterText: ''),
              ),
              PasswordField(controller: _password, label: s.t('chg_password')),
              FilledButton(onPressed: _busy ? null : _finish, child: Text(s.t(_phone ? 'chg_btn' : 'em_btn'))),
              TextButton(onPressed: () => setState(() => _sentTo = null), child: Text(s.t('sec_back'))),
            ],
            if (_error != null) Text(_error!, style: const TextStyle(color: KsColors.red)),
          ]),
        ),
      ),
    );
  }
}
