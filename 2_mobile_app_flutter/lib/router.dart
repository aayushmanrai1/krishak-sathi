import 'package:flutter/material.dart';
import 'package:go_router/go_router.dart';
import 'package:provider/provider.dart';

import 'features/auth/language_screen.dart';
import 'features/auth/login_screen.dart';
import 'features/auth/register_forgot.dart';
import 'features/prices/price_dashboard.dart';
import 'navigation/screens.dart';
import 'state/app_state.dart';
import 'theme.dart';
import 'widgets/common.dart';

/// Builds the screen map for each stage of the app. A new router is made when the stage changes
/// (no language yet → logged out → logged in as a role), so each stage only knows its own screens.
/// Status: Implemented (Phase 0, 23 Nov 2026; sign-up, forgot password and responsive shell 24 Nov 2026).

GoRouter languageRouter() => GoRouter(
  routes: [GoRoute(path: '/', builder: (context, state) => const LanguageScreen())],
);

GoRouter loginRouter() => GoRouter(
  routes: [
    GoRoute(
      path: '/',
      builder: (context, state) => const LoginScreen(),
      routes: [
        // The price list is public in the backend, so it can be seen before logging in.
        GoRoute(path: 'prices', builder: (context, state) => const PricesTabs()),
        GoRoute(path: 'register', builder: (context, state) => const RegisterScreen()),
        GoRoute(path: 'forgot', builder: (context, state) => const ForgotScreen()),
      ],
    ),
  ],
);

/// Logged-in app: one branch per bottom tab, each with its own Back history.
GoRouter roleRouter(String role) {
  final tabs = tabsByRole[role] ?? tabsByRole['farmer']!;
  final screens = screensByRole[role] ?? screensByRole['farmer']!;
  ScreenSpec find(String id) => screens.firstWhere((s) => s.id == id);

  return GoRouter(
    initialLocation: '/home',
    routes: [
      StatefulShellRoute.indexedStack(
        builder: (context, state, shell) => _TabShell(tabs: tabs, shell: shell),
        branches: [
          for (final tab in tabs)
            StatefulShellBranch(
              routes: [
                GoRoute(
                  path: '/${tab.id}',
                  name: tab.id,
                  builder: find(tab.id).builder,
                  routes: [
                    for (final screen in screens.where((s) => s.tab == tab.id && s.id != tab.id))
                      GoRoute(path: screen.id, name: screen.id, builder: screen.builder),
                  ],
                ),
              ],
            ),
        ],
      ),
    ],
  );
}

/// The menu around the current tab: a bottom bar on phones, a side rail from 840 px wide
/// (with labels beside the icons from 1200 px), so tablets and computers use their width.
class _TabShell extends StatelessWidget {
  const _TabShell({required this.tabs, required this.shell});

  final List<TabSpec> tabs;
  final StatefulNavigationShell shell;

  // Tapping the tab you are already on goes back to its main screen.
  void _go(int i) => shell.goBranch(i, initialLocation: i == shell.currentIndex);

  @override
  Widget build(BuildContext context) {
    final s = context.watch<AppState>();
    final width = MediaQuery.sizeOf(context).width;
    if (width >= 840) {
      final extended = width >= 1200;
      return Scaffold(
        body: Row(
          children: [
            SafeArea(
              child: NavigationRail(
                backgroundColor: Colors.white,
                extended: extended,
                minExtendedWidth: 200,
                selectedIndex: shell.currentIndex,
                onDestinationSelected: _go,
                indicatorColor: KsColors.mint,
                labelType: extended ? NavigationRailLabelType.none : NavigationRailLabelType.all,
                leading: Padding(
                  padding: const EdgeInsets.fromLTRB(4, 16, 4, 20),
                  child: extended
                      ? Row(
                          mainAxisSize: MainAxisSize.min,
                          children: [
                            const HomeLogo(size: 38), // tap: Home (3 Dec 2026)
                            const SizedBox(width: 10),
                            Text(
                              s.t('app_name'),
                              style: const TextStyle(
                                fontSize: 18,
                                fontWeight: FontWeight.w800,
                                color: KsColors.forest,
                                letterSpacing: -0.3,
                              ),
                            ),
                          ],
                        )
                      : const HomeLogo(size: 40),
                ),
                destinations: [
                  for (final tab in tabs)
                    NavigationRailDestination(
                      icon: Icon(tab.icon),
                      selectedIcon: Icon(tab.selectedIcon),
                      label: Text(s.t('tab_${tab.id}')),
                    ),
                ],
              ),
            ),
            const VerticalDivider(width: 1, color: KsColors.lineSoft),
            Expanded(child: shell),
          ],
        ),
      );
    }
    return Scaffold(
      body: shell,
      bottomNavigationBar: DecoratedBox(
        decoration: const BoxDecoration(
          color: Colors.white,
          border: Border(top: BorderSide(color: KsColors.lineSoft)),
          boxShadow: [BoxShadow(color: Color(0x0F0F3D2A), blurRadius: 16, offset: Offset(0, -4))],
        ),
        child: NavigationBar(
          selectedIndex: shell.currentIndex,
          onDestinationSelected: _go,
          destinations: [
            for (final tab in tabs)
              NavigationDestination(
                icon: Icon(tab.icon),
                selectedIcon: Icon(tab.selectedIcon),
                label: s.t('tab_${tab.id}'),
              ),
          ],
        ),
      ),
    );
  }
}
