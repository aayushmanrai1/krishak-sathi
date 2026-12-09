import 'package:flutter/material.dart';
import 'package:go_router/go_router.dart';
import 'package:provider/provider.dart';

import '../api/api_client.dart';
import '../state/app_state.dart';
import '../theme.dart';
import 'ks_widgets.dart';

/// One line to show the user for a failed call.
String errorText(AppState s, Object error) {
  if (error is ApiException) {
    if (error.isNetwork) return s.t('cannot_reach');
    if (error.isSuspended) return s.t('acct_suspended');
    if (error.message != null && error.message!.isNotEmpty) return error.message!;
  }
  return s.t('server_error');
}

/// A full screen: title bar + content. Sub-screens get a Back arrow automatically.
/// With [refresh] on, the title bar gets a Refresh button that reloads every list on the page
/// (pull-to-refresh only works with a finger, so mouse users on a computer need the button).
class KsPage extends StatelessWidget {
  const KsPage({super.key, required this.title, required this.body, this.actions, this.refresh = false});

  final String title;
  final Widget body;
  final List<Widget>? actions;
  final bool refresh;

  @override
  Widget build(BuildContext context) {
    // Inside a KsTabbedScreen the tabbed screen has the title bar, so this page shows only its content.
    if (context.dependOnInheritedWidgetOfExactType<_KsInTabs>() != null) return SafeArea(top: false, child: body);
    final page = Scaffold(
      appBar: AppBar(title: KsTitle(title), actions: [...?actions, if (refresh) const RefreshButton()]),
      body: SafeArea(top: false, child: body),
    );
    return refresh ? RefreshScope(child: page) : page;
  }
}

class _KsInTabs extends InheritedWidget {
  const _KsInTabs({required super.child});

  @override
  bool updateShouldNotify(_KsInTabs oldWidget) => false;
}

/// One screen with tabs under its title bar, each tab showing a whole existing page (its own title bar is left out).
/// Used for the admin's "To do" tab (4 Dec 2026): problem orders, complaints, crop problems and input requests in one
/// place. [initial] is the tab to show first.
class KsTabbedScreen extends StatelessWidget {
  const KsTabbedScreen({super.key, required this.title, required this.tabs, this.initial = 0});

  final String title;
  final List<(String, Widget)> tabs;
  final int initial;

  @override
  Widget build(BuildContext context) {
    return RefreshScope(
      child: DefaultTabController(
        key: ValueKey('tabs-$initial'), // opened again with another tab chosen: start on that one
        length: tabs.length,
        initialIndex: initial.clamp(0, tabs.length - 1),
        child: Scaffold(
          appBar: AppBar(
            title: KsTitle(title),
            actions: const [RefreshButton()],
            bottom: TabBar(
              isScrollable: true,
              tabAlignment: TabAlignment.start,
              tabs: [for (final (label, _) in tabs) Tab(text: label)],
            ),
          ),
          body: _KsInTabs(child: TabBarView(children: [for (final (_, page) in tabs) page])),
        ),
      ),
    );
  }
}

/// Opens Home: the Home tab's main screen when logged in, the login page when not.
void goHome(BuildContext context) => context.go(context.read<AppState>().loggedIn ? '/home' : '/');

/// The Krishak Sathi logo as a button: tapping it opens Home from any screen, in every account, like the logo on a
/// website. Status: Implemented (3 Dec 2026, student's request).
class HomeLogo extends StatelessWidget {
  const HomeLogo({super.key, this.size = 30});

  final double size;

  @override
  Widget build(BuildContext context) {
    final s = context.watch<AppState>();
    return Tooltip(
      message: s.t('go_home'),
      child: Semantics(
        button: true,
        label: s.t('go_home'),
        child: InkWell(
          key: const ValueKey('home-logo'),
          borderRadius: BorderRadius.circular(size * 0.3),
          onTap: () => goHome(context),
          child: BrandMark(size: size),
        ),
      ),
    );
  }
}

/// A title-bar title with the [HomeLogo] in front of it. Used by every screen's title bar.
class KsTitle extends StatelessWidget {
  const KsTitle(this.text, {super.key});

  final String text;

  @override
  Widget build(BuildContext context) => Row(
    mainAxisSize: MainAxisSize.min,
    children: [
      const HomeLogo(),
      const SizedBox(width: 10),
      Flexible(child: Text(text, overflow: TextOverflow.ellipsis)),
    ],
  );
}

/// Tells every KsLoad below a [RefreshScope] to load again.
class RefreshSignal extends ChangeNotifier {
  void fire() => notifyListeners();
}

/// Gives the screen below it one [RefreshSignal]. KsLoad (widgets/ui.dart) listens to it.
class RefreshScope extends StatefulWidget {
  const RefreshScope({super.key, required this.child});

  final Widget child;

  /// The nearest signal, or null when the screen has no Refresh button.
  static RefreshSignal? of(BuildContext context) => context.getInheritedWidgetOfExactType<_RefreshInherited>()?.signal;

  @override
  State<RefreshScope> createState() => _RefreshScopeState();
}

class _RefreshScopeState extends State<RefreshScope> {
  final _signal = RefreshSignal();

  @override
  void dispose() {
    _signal.dispose();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) => _RefreshInherited(signal: _signal, child: widget.child);
}

class _RefreshInherited extends InheritedWidget {
  const _RefreshInherited({required this.signal, required super.child});

  final RefreshSignal signal;

  @override
  bool updateShouldNotify(_RefreshInherited oldWidget) => signal != oldWidget.signal;
}

/// Title-bar button that reloads the lists on this screen.
class RefreshButton extends StatelessWidget {
  const RefreshButton({super.key});

  @override
  Widget build(BuildContext context) {
    final s = context.watch<AppState>();
    return IconButton(
      icon: const Icon(Icons.refresh),
      tooltip: s.t('refresh'),
      onPressed: () => RefreshScope.of(context)?.fire(),
    );
  }
}

/// Error message with a "Try again" button.
class ErrorRetry extends StatelessWidget {
  const ErrorRetry({super.key, required this.message, required this.onRetry});

  final String message;
  final VoidCallback onRetry;

  @override
  Widget build(BuildContext context) {
    final s = context.watch<AppState>();
    return Padding(
      padding: const EdgeInsets.all(24),
      child: Column(
        mainAxisSize: MainAxisSize.min,
        children: [
          const Icon(Icons.cloud_off, size: 40, color: KsColors.muted),
          const SizedBox(height: 12),
          Text(message, textAlign: TextAlign.center),
          const SizedBox(height: 12),
          OutlinedButton(onPressed: onRetry, child: Text(s.t('retry'))),
        ],
      ),
    );
  }
}

/// A password box with an eye button to show or hide what was typed (user testing, 24 Nov 2026).
class PasswordField extends StatefulWidget {
  const PasswordField({
    super.key,
    required this.controller,
    required this.label,
    this.helperText,
    this.autofillHints,
    this.onFieldSubmitted,
    this.validator,
  });

  final TextEditingController controller;
  final String label;
  final String? helperText;
  final Iterable<String>? autofillHints;
  final ValueChanged<String>? onFieldSubmitted;
  final FormFieldValidator<String>? validator;

  @override
  State<PasswordField> createState() => _PasswordFieldState();
}

class _PasswordFieldState extends State<PasswordField> {
  bool _hidden = true;

  @override
  Widget build(BuildContext context) {
    final s = context.watch<AppState>();
    return TextFormField(
      controller: widget.controller,
      obscureText: _hidden,
      autocorrect: false,
      enableSuggestions: false,
      autofillHints: widget.autofillHints,
      onFieldSubmitted: widget.onFieldSubmitted,
      validator: widget.validator,
      decoration: InputDecoration(
        labelText: widget.label,
        helperText: widget.helperText,
        helperMaxLines: 3,
        suffixIcon: IconButton(
          icon: Icon(_hidden ? Icons.visibility_outlined : Icons.visibility_off_outlined),
          tooltip: s.t(_hidden ? 'pw_show' : 'pw_hide'),
          onPressed: () => setState(() => _hidden = !_hidden),
        ),
      ),
    );
  }
}
