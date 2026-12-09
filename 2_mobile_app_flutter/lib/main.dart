import 'package:flutter/material.dart';
import 'package:go_router/go_router.dart';
import 'package:provider/provider.dart';
import 'package:shared_preferences/shared_preferences.dart';

import 'api/api_client.dart';
import 'app_update.dart';
import 'config.dart';
import 'features/calls/in_app_call.dart';
import 'features/map/map_picker.dart';
import 'notify/update_watcher.dart';
import 'router.dart';
import 'state/app_state.dart';
import 'theme.dart';
import 'widgets/splash.dart';

Future<void> main() async {
  WidgetsFlutterBinding.ensureInitialized();
  final prefs = await SharedPreferences.getInstance();
  final state = AppState(ApiClient(apiBaseUrl()), prefs);
  // A failed "My location" is noted in the server log (the phone's reason only, never a location), 26 Nov 2026.
  reportLocateProblem = (key, detail) {
    if (state.loggedIn) {
      state.api.post('/api/client-log', {'event': key, 'detail': detail}).catchError((_) => null);
    }
  };
  runApp(ChangeNotifierProvider.value(value: state, child: const KrishakApp()));
}

/// Start: language choice → login → the role's 5-tab app (lib/router.dart).
/// Each stage has its own router. When the stage changes (language picked, logged in, logged out),
/// a fresh app with that stage's router is built, so no screen from the old stage stays open.
/// Each screen decides its own width (phone, tablet, computer); see widgets/ui.dart and router.dart.
/// Status: Implemented (Phase 0, wired up 24 Nov 2026; responsive 24 Nov 2026).
/// On start the opening animation (widgets/splash.dart, 3 Dec 2026) plays on top of the app while the saved login
/// is checked, then fades away.
class KrishakApp extends StatefulWidget {
  const KrishakApp({super.key});

  @override
  State<KrishakApp> createState() => _KrishakAppState();
}

class _KrishakAppState extends State<KrishakApp> with WidgetsBindingObserver {
  late final Future<void> _restoring = context.read<AppState>().restoreLogin();
  bool _restored = false; // the saved login has been checked, so the splash may leave
  bool _splashDone = false;

  @override
  void initState() {
    super.initState();
    _restoring.catchError((_) {}).whenComplete(() {
      if (mounted) setState(() => _restored = true);
    });
    WidgetsBinding.instance.addObserver(this);
    reloadIfNewVersion(); // a phone browser may still hold an old copy of the app
  }

  @override
  void didChangeAppLifecycleState(AppLifecycleState state) {
    if (state == AppLifecycleState.resumed) reloadIfNewVersion(); // back to the tab: is there a newer app?
  }

  String? _stage;
  GoRouter? _router;

  /// Which stage the app is in. Changing the language does not change the stage,
  /// so the screen you are on stays open.
  static String _stageOf(AppState s) {
    if (s.language == null) return 'language';
    if (!s.loggedIn) return 'login';
    return 'app:${s.user!.role}:${s.user!.id}';
  }

  GoRouter _routerFor(AppState s) {
    final stage = _stageOf(s);
    if (stage != _stage || _router == null) {
      final old = _router;
      _stage = stage;
      _router = s.language == null
          ? languageRouter()
          : !s.loggedIn
          ? loginRouter()
          : roleRouter(s.user!.role);
      // The old router is still on screen during this frame; free it afterwards.
      if (old != null) WidgetsBinding.instance.addPostFrameCallback((_) => old.dispose());
    }
    return _router!;
  }

  @override
  void dispose() {
    WidgetsBinding.instance.removeObserver(this);
    _router?.dispose();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    // The splash sits on top of the app and is taken away when it has finished. The Stack stays
    // either way, so the app underneath is not rebuilt from scratch at that moment.
    return Directionality(
      textDirection: TextDirection.ltr,
      child: Stack(
        children: [
          _app(),
          if (!_splashDone)
            Positioned.fill(
              child: KsSplash(ready: _restored, onDone: () => setState(() => _splashDone = true)),
            ),
        ],
      ),
    );
  }

  Widget _app() {
    return FutureBuilder<void>(
      future: _restoring,
      builder: (context, snap) {
        if (snap.connectionState != ConnectionState.done) {
          return MaterialApp(
            debugShowCheckedModeBanner: false,
            theme: buildTheme(),
            home: const Scaffold(body: Center(child: CircularProgressIndicator())),
          );
        }
        final s = context.watch<AppState>();
        final router = _routerFor(s);
        return MaterialApp.router(
          key: ValueKey(_stage),
          title: 'Krishak Sathi',
          debugShowCheckedModeBanner: false,
          theme: buildTheme(),
          routerConfig: router,
          // Calls inside the app (Proposed, 3-4 Dec 2026): listens for calls and shows the call screen over every page.
          // Phone notifications for new updates (Proposed, 4 Dec 2026): lib/notify/update_watcher.dart; tapping one
          // opens the update's page.
          builder: (context, child) => UpdateWatcherLayer(
            open: router.go,
            child: CallLayer(child: child ?? const SizedBox.shrink()),
          ),
        );
      },
    );
  }
}
