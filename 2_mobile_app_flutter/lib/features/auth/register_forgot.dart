import 'package:flutter/material.dart';
import 'package:go_router/go_router.dart';
import 'package:provider/provider.dart';

import '../../state/app_state.dart';
import '../../theme.dart';
import '../../widgets/common.dart';
import '../../widgets/ks_widgets.dart';
import '../../widgets/ui.dart';

/// Sign-up with an emailed code, and forgot password.
/// Status: Implemented (24 Nov 2026).

class _AuthPage extends StatelessWidget {
  const _AuthPage({required this.title, required this.children, this.onBack});

  final String title;
  final List<Widget> children;

  /// When set, the back arrow (and the phone's back button) runs this instead of leaving the screen,
  /// so a later step goes back to the earlier step with what was typed kept.
  final VoidCallback? onBack;

  @override
  Widget build(BuildContext context) => PopScope(
    canPop: onBack == null,
    onPopInvokedWithResult: (didPop, _) {
      if (!didPop) onBack?.call();
    },
    child: Scaffold(
      appBar: AppBar(
        title: KsTitle(title),
        leading: onBack == null ? null : IconButton(icon: const Icon(Icons.arrow_back), onPressed: onBack),
      ),
      body: SafeArea(child: KsBody(maxWidth: 520, children: children)),
    ),
  );
}

Widget _codeField(AppState s, TextEditingController c) => TextField(
  controller: c,
  keyboardType: TextInputType.number,
  maxLength: 6,
  autofillHints: const [AutofillHints.oneTimeCode],
  decoration: InputDecoration(labelText: s.t('sec_code'), counterText: ''),
);

bool _codeOk(String code) => RegExp(r'^\d{6}$').hasMatch(code.trim());

class RegisterScreen extends StatefulWidget {
  const RegisterScreen({super.key});

  @override
  State<RegisterScreen> createState() => _RegisterScreenState();
}

class _RegisterScreenState extends State<RegisterScreen> {
  String _role = 'farmer';
  final _name = TextEditingController();
  final _phone = TextEditingController();
  final _email = TextEditingController();
  final _password = TextEditingController();
  final _code = TextEditingController();
  String? _sentTo;
  bool _busy = false;
  String? _error;

  Future<void> _run(Future<void> Function() action) async {
    setState(() {
      _busy = true;
      _error = null;
    });
    try {
      await action();
    } catch (e) {
      if (mounted) setState(() => _error = errorText(context.read<AppState>(), e));
    } finally {
      if (mounted) setState(() => _busy = false);
    }
  }

  // Step 1: the details, then Continue (the code is emailed and step 2 opens).
  Future<void> _sendCode() => _run(() async {
    final s = context.read<AppState>();
    if (_name.text.trim().length < 2 || _phone.text.trim().isEmpty || _email.text.trim().isEmpty) {
      setState(() => _error = s.t('sec_fill_all'));
      return;
    }
    if (_password.text.length < 6) {
      setState(() => _error = s.t('password_hint'));
      return;
    }
    final r = await s.api.requestCode('register', _email.text.trim());
    setState(() => _sentTo = '${r['sent_to'] ?? _email.text.trim()}');
  });

  Future<void> _finish() => _run(() async {
    final s = context.read<AppState>();
    if (!_codeOk(_code.text)) {
      setState(() => _error = s.t('sec_bad_code'));
      return;
    }
    final proof = await s.api.verifyCode('register', _email.text.trim(), _code.text.trim());
    final result = await s.api.register({
      'role': _role,
      'full_name': _name.text.trim(),
      'phone': _phone.text.trim(),
      'email': _email.text.trim(),
      'password': _password.text,
      'language': s.language ?? 'ne',
      'proof_token': proof,
    });
    await s.signIn(result); // the app switches to the logged-in screens by itself
  });

  @override
  Widget build(BuildContext context) {
    final s = context.watch<AppState>();
    // Step 2 (only after Continue): the emailed code on a page of its own. Back returns to step 1 with the details kept.
    if (_sentTo != null) {
      return _AuthPage(
        title: s.t('sec_reg_title'),
        onBack: _busy ? null : _backToDetails,
        children: [
          Text(s.t('sec_reg_help'), style: const TextStyle(color: KsColors.muted)),
          KsNote(s.t('sec_code_sent_to', {'to': _sentTo}), kind: KsKind.blue),
          _codeField(s, _code),
          FilledButton(onPressed: _busy ? null : _finish, child: Text(s.t('sec_verify'))),
          Row(
            children: [
              Expanded(
                child: OutlinedButton(onPressed: _busy ? null : _sendCode, child: Text(s.t('sec_resend'))),
              ),
              const SizedBox(width: 12),
              Expanded(
                child: OutlinedButton(onPressed: _busy ? null : _backToDetails, child: Text(s.t('sec_back'))),
              ),
            ],
          ),
          Text(s.t('sec_code_never_share'), style: const TextStyle(color: KsColors.muted)),
          if (_error != null) Text(_error!, style: const TextStyle(color: KsColors.red)),
        ],
      );
    }
    return _AuthPage(
      title: s.t('register'),
      children: [
        Text(s.t('i_am'), style: const TextStyle(fontWeight: FontWeight.w600)),
        SegmentedButton<String>(
          segments: [
            ButtonSegment(value: 'farmer', label: Text(s.t('role_farmer'))),
            ButtonSegment(value: 'buyer', label: Text(s.t('role_buyer'))),
          ],
          selected: {_role},
          onSelectionChanged: (v) => setState(() => _role = v.first),
        ),
        TextField(
          controller: _name,
          decoration: InputDecoration(labelText: s.t('full_name')),
        ),
        TextField(
          controller: _phone,
          keyboardType: TextInputType.phone,
          decoration: InputDecoration(labelText: s.t('phone'), hintText: '98XXXXXXXX'),
        ),
        TextField(
          controller: _email,
          keyboardType: TextInputType.emailAddress,
          decoration: InputDecoration(labelText: s.t('sec_email')),
        ),
        PasswordField(controller: _password, label: s.t('password'), helperText: s.t('password_hint')),
        FilledButton(onPressed: _busy ? null : _sendCode, child: Text(s.t('sec_continue'))),
        if (_error != null) Text(_error!, style: const TextStyle(color: KsColors.red)),
      ],
    );
  }

  void _backToDetails() => setState(() {
    _sentTo = null;
    _error = null;
    _code.clear();
  });
}

class ForgotScreen extends StatefulWidget {
  const ForgotScreen({super.key});

  @override
  State<ForgotScreen> createState() => _ForgotScreenState();
}

class _ForgotScreenState extends State<ForgotScreen> {
  // Three steps, one at a time: 1) phone or email -> code is emailed; 2) type the code and press Verify;
  // 3) only after the code is accepted: the new password (2 Dec 2026, asked by the student).
  final _id = TextEditingController();
  final _code = TextEditingController();
  final _new = TextEditingController();
  final _again = TextEditingController();
  bool _sent = false;
  String? _proof; // one-time proof from the server once the code was right (works 15 minutes)
  bool _busy = false;
  String? _error;

  Future<void> _run(Future<void> Function() action) async {
    setState(() {
      _busy = true;
      _error = null;
    });
    try {
      await action();
    } catch (e) {
      if (mounted) setState(() => _error = errorText(context.read<AppState>(), e));
    } finally {
      if (mounted) setState(() => _busy = false);
    }
  }

  Future<void> _send() => _run(() async {
    await context.read<AppState>().api.requestCode('reset', _id.text.trim());
    setState(() => _sent = true);
  });

  Future<void> _verify() => _run(() async {
    final s = context.read<AppState>();
    if (!_codeOk(_code.text)) {
      setState(() => _error = s.t('sec_bad_code'));
      return;
    }
    final proof = await s.api.verifyCode('reset', _id.text.trim(), _code.text.trim());
    setState(() => _proof = proof);
  });

  Future<void> _reset() => _run(() async {
    final s = context.read<AppState>();
    if (_new.text.length < 6) {
      setState(() => _error = s.t('password_hint'));
      return;
    }
    if (_new.text != _again.text) {
      setState(() => _error = s.t('sec_mismatch'));
      return;
    }
    await s.api.resetPassword(_proof!, _new.text);
    if (!mounted) return;
    showDone(context, s.t('sec_reset_done'));
    context.go('/');
  });

  void _startAgain() => setState(() {
    _sent = false;
    _proof = null;
    _error = null;
    _code.clear();
    _new.clear();
    _again.clear();
  });

  @override
  Widget build(BuildContext context) {
    final s = context.watch<AppState>();
    return _AuthPage(
      title: s.t('sec_forgot_title'),
      children: [
        if (!_sent) ...[
          Text(s.t('sec_forgot_help'), style: const TextStyle(color: KsColors.muted)),
          TextField(
            controller: _id,
            decoration: InputDecoration(labelText: s.t('sec_forgot_id')),
          ),
          FilledButton(onPressed: _busy ? null : _send, child: Text(s.t('sec_send_code'))),
        ] else if (_proof == null) ...[
          KsNote(s.t('sec_code_sent'), kind: KsKind.blue),
          _codeField(s, _code),
          FilledButton(onPressed: _busy ? null : _verify, child: Text(s.t('sec_verify'))),
          OutlinedButton(onPressed: _busy ? null : _send, child: Text(s.t('sec_resend'))),
          Text(s.t('sec_code_never_share'), style: const TextStyle(color: KsColors.muted)),
        ] else ...[
          KsNote(s.t('sec_code_ok_new_password'), kind: KsKind.green),
          PasswordField(controller: _new, label: s.t('sec_new_password'), helperText: s.t('password_hint')),
          PasswordField(controller: _again, label: s.t('sec_confirm_password')),
          FilledButton(onPressed: _busy ? null : _reset, child: Text(s.t('sec_reset_btn'))),
          TextButton(onPressed: _busy ? null : _startAgain, child: Text(s.t('sec_start_again'))),
        ],
        if (_error != null) Text(_error!, style: const TextStyle(color: KsColors.red)),
      ],
    );
  }
}
