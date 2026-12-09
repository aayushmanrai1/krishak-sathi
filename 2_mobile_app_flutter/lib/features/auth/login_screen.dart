import 'package:flutter/material.dart';
import 'package:flutter/services.dart';
import 'package:go_router/go_router.dart';
import 'package:provider/provider.dart';

import '../../i18n/strings.dart';
import '../../state/app_state.dart';
import '../../theme.dart';
import '../../widgets/common.dart';
import '../../widgets/ks_widgets.dart';
import '../../widgets/veg_art.dart';

/// Log in with phone/email + password, then (for accounts with an email) the emailed 6-digit code.
/// Same two steps as the backend: POST /api/auth/login, then POST /api/auth/login/verify.
class LoginScreen extends StatefulWidget {
  const LoginScreen({super.key});

  @override
  State<LoginScreen> createState() => _LoginScreenState();
}

class _LoginScreenState extends State<LoginScreen> {
  final _form = GlobalKey<FormState>();
  final _identifier = TextEditingController();
  final _password = TextEditingController();
  final _code = TextEditingController();
  bool _remember = false;
  bool _busy = false;
  String? _error;

  // Set when the backend asks for the emailed code.
  String? _challenge;
  String? _sentTo;

  @override
  void dispose() {
    _identifier.dispose();
    _password.dispose();
    _code.dispose();
    super.dispose();
  }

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

  Future<void> _submitPassword() async {
    if (!_form.currentState!.validate()) return;
    final state = context.read<AppState>();
    await _run(() async {
      final result = await state.login(_identifier.text.trim(), _password.text, remember: _remember);
      if (result.twoStepRequired && mounted) {
        setState(() {
          _challenge = result.challengeToken;
          _sentTo = result.sentTo;
          _password.clear();
        });
      }
    });
  }

  Future<void> _submitCode() async {
    final state = context.read<AppState>();
    final code = _code.text.trim();
    if (!RegExp(r'^\d{6}$').hasMatch(code)) {
      setState(() => _error = state.t('sec_bad_code'));
      return;
    }
    await _run(() => state.verifyCode(_challenge!, code, remember: _remember));
  }

  @override
  Widget build(BuildContext context) {
    final s = context.watch<AppState>();
    final other = s.language == 'en' ? 'ne' : 'en';
    final form = Column(
      crossAxisAlignment: CrossAxisAlignment.stretch,
      children: [
        if (s.loginNotice != null) ...[KsNote(s.loginNotice!, icon: Icons.info_outline), const SizedBox(height: 12)],
        if (_challenge == null) ..._passwordStep(s) else ..._codeStep(s),
        if (_error != null) ...[const SizedBox(height: 12), KsNote(_error!, kind: KsKind.red)],
      ],
    );
    final card = Container(
      padding: const EdgeInsets.fromLTRB(20, 22, 20, 16),
      decoration: BoxDecoration(
        color: Colors.white,
        borderRadius: BorderRadius.circular(24),
        boxShadow: KsShadows.raised,
      ),
      child: Material(type: MaterialType.transparency, child: form),
    );
    final extras = _challenge == null
        ? Column(
            crossAxisAlignment: CrossAxisAlignment.stretch,
            children: [
              OutlinedButton.icon(
                onPressed: () => context.go('/register'),
                icon: const Icon(Icons.person_add_alt_rounded),
                label: Text(s.t('register')),
              ),
              const SizedBox(height: 10),
              TextButton.icon(
                onPressed: () => context.go('/prices'),
                icon: const Icon(Icons.show_chart_rounded),
                label: Text(s.t('home_go_prices')),
              ),
            ],
          )
        : const SizedBox.shrink();
    final language = TextButton.icon(
      style: TextButton.styleFrom(
        foregroundColor: Colors.white,
        backgroundColor: const Color(0x26FFFFFF),
        shape: const StadiumBorder(),
        padding: const EdgeInsets.symmetric(horizontal: 14),
      ),
      onPressed: () => s.setLanguage(other),
      icon: const Icon(Icons.translate_rounded, size: 18),
      label: Text(languageNames[other]!),
    );
    final wide = MediaQuery.sizeOf(context).width >= 900;
    if (wide) {
      return Scaffold(
        body: Row(
          children: [
            Expanded(child: _BrandPanel(language: language, big: true)),
            Expanded(
              child: SafeArea(
                child: Center(
                  child: SingleChildScrollView(
                    padding: const EdgeInsets.all(32),
                    child: ConstrainedBox(
                      constraints: const BoxConstraints(maxWidth: 440),
                      child: Column(
                        crossAxisAlignment: CrossAxisAlignment.stretch,
                        children: [
                          Text(
                            s.t('login'),
                            style: const TextStyle(
                              fontSize: 28,
                              fontWeight: FontWeight.w800,
                              color: KsColors.forest,
                              letterSpacing: -0.5,
                            ),
                          ),
                          const SizedBox(height: 18),
                          card,
                          const SizedBox(height: 16),
                          extras,
                        ],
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
    return Scaffold(
      body: SingleChildScrollView(
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.stretch,
          children: [
            _BrandPanel(language: language),
            Center(
              child: ConstrainedBox(
                // Phone width on tablets too.
                constraints: const BoxConstraints(maxWidth: 480),
                child: Transform.translate(
                  offset: const Offset(0, -36),
                  child: Padding(
                    padding: const EdgeInsets.symmetric(horizontal: 16),
                    child: Column(
                      crossAxisAlignment: CrossAxisAlignment.stretch,
                      children: [card, const SizedBox(height: 16), extras],
                    ),
                  ),
                ),
              ),
            ),
          ],
        ),
      ),
    );
  }

  List<Widget> _passwordStep(AppState s) => [
    Form(
      key: _form,
      child: Column(
        children: [
          TextFormField(
            controller: _identifier,
            decoration: InputDecoration(
              labelText: s.t('phone_or_email'),
              prefixIcon: const Icon(Icons.person_outline_rounded),
            ),
            keyboardType: TextInputType.emailAddress,
            autofillHints: const [AutofillHints.username],
            textInputAction: TextInputAction.next,
            validator: (v) => (v ?? '').trim().length < 3 ? s.t('field_required') : null,
          ),
          const SizedBox(height: 12),
          PasswordField(
            controller: _password,
            label: s.t('password'),
            autofillHints: const [AutofillHints.password],
            onFieldSubmitted: (_) => _busy ? null : _submitPassword(),
            validator: (v) => (v ?? '').isEmpty ? s.t('field_required') : null,
          ),
        ],
      ),
    ),
    const SizedBox(height: 4),
    Row(
      children: [
        Expanded(
          child: CheckboxListTile(
            value: _remember,
            onChanged: (v) => setState(() => _remember = v ?? false),
            title: Text(s.t('sec_remember'), style: const TextStyle(fontSize: 14)),
            contentPadding: EdgeInsets.zero,
            dense: true,
            controlAffinity: ListTileControlAffinity.leading,
          ),
        ),
      ],
    ),
    const SizedBox(height: 8),
    FilledButton(onPressed: _busy ? null : _submitPassword, child: _busy ? const _Spinner() : Text(s.t('login'))),
    const SizedBox(height: 6),
    Center(
      child: TextButton(onPressed: () => context.go('/forgot'), child: Text(s.t('sec_forgot_link'))),
    ),
  ];

  List<Widget> _codeStep(AppState s) => [
    Text(s.t('sec_login2_title'), style: const TextStyle(fontSize: 20, fontWeight: FontWeight.w700)),
    const SizedBox(height: 8),
    Text(s.t('sec_login2_help')),
    if (_sentTo != null) ...[
      const SizedBox(height: 8),
      Text(s.t('sec_code_sent_to', {'to': _sentTo}), style: const TextStyle(color: KsColors.muted)),
    ],
    const SizedBox(height: 16),
    TextField(
      controller: _code,
      decoration: InputDecoration(labelText: s.t('sec_code'), counterText: ''),
      keyboardType: TextInputType.number,
      inputFormatters: [FilteringTextInputFormatter.digitsOnly],
      maxLength: 6,
      autofillHints: const [AutofillHints.oneTimeCode],
      onSubmitted: (_) => _busy ? null : _submitCode(),
    ),
    const SizedBox(height: 12),
    FilledButton(onPressed: _busy ? null : _submitCode, child: _busy ? const _Spinner() : Text(s.t('sec_verify'))),
    const SizedBox(height: 8),
    TextButton(
      onPressed: _busy
          ? null
          : () => setState(() {
              _challenge = null;
              _code.clear();
              _error = null;
            }),
      child: Text(s.t('back')),
    ),
    const SizedBox(height: 12),
    KsNote(s.t('sec_code_never_share'), icon: Icons.lock_outline),
  ];
}

class _Spinner extends StatelessWidget {
  const _Spinner();

  @override
  Widget build(BuildContext context) =>
      const SizedBox(width: 22, height: 22, child: CircularProgressIndicator(strokeWidth: 2.5, color: KsColors.green));
}

/// Green panel with the logo, the app name, the tagline and the five vegetables.
class _BrandPanel extends StatelessWidget {
  const _BrandPanel({required this.language, this.big = false});

  final Widget language;
  final bool big;

  @override
  Widget build(BuildContext context) {
    final s = context.watch<AppState>();
    final content = Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      mainAxisAlignment: big ? MainAxisAlignment.center : MainAxisAlignment.start,
      children: [
        Row(
          children: [
            BrandMark(size: big ? 56 : 46, onDark: true),
            const Spacer(),
            language,
          ],
        ),
        SizedBox(height: big ? 36 : 20),
        Text(
          s.t('app_name'),
          style: TextStyle(
            color: Colors.white,
            fontSize: big ? 44 : 30,
            fontWeight: FontWeight.w800,
            letterSpacing: -0.8,
            height: 1.1,
          ),
        ),
        const SizedBox(height: 8),
        Text(
          s.t('tagline'),
          style: TextStyle(color: const Color(0xE6FFFFFF), fontSize: big ? 18 : 15, height: 1.35),
        ),
        SizedBox(height: big ? 36 : 20),
        const VegRow(),
      ],
    );
    return Container(
      decoration: BoxDecoration(
        gradient: ksHeaderGradient,
        borderRadius: big ? null : const BorderRadius.vertical(bottom: Radius.circular(32)),
      ),
      child: ClipRRect(
        borderRadius: big ? BorderRadius.zero : const BorderRadius.vertical(bottom: Radius.circular(32)),
        child: KsLeafBackdrop(
          child: SafeArea(
            bottom: false,
            child: Padding(
              padding: EdgeInsets.fromLTRB(big ? 48 : 20, big ? 48 : 12, big ? 48 : 20, big ? 48 : 56),
              child: big
                  ? Center(
                      child: ConstrainedBox(constraints: const BoxConstraints(maxWidth: 520), child: content),
                    )
                  : content,
            ),
          ),
        ),
      ),
    );
  }
}
