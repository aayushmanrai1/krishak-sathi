import 'package:flutter/foundation.dart';
import 'package:flutter/material.dart';
import 'package:provider/provider.dart';

import '../i18n/strings.dart';
import '../state/app_state.dart';
import '../theme.dart';
import 'ks_widgets.dart';

/// The opening animation, shown once each time the app starts.
/// Status: Implemented (3 Dec 2026, student's request; look and feel only, no new feature).
///
/// The idea is "a seed sprouting", to fit a farming app. In about three and a half seconds
/// (slowed down from two on 3 Dec 2026 so people can see each step):
///  1. Soft rings spread out from the middle of a deep green screen, like ripples in a paddy field.
///  2. The white logo square springs in with a small turn.
///  3. The leaf grows out of its stem and settles with a gentle bounce, like a sprout opening.
///  4. A light glint sweeps across the logo.
///  5. "Krishak Sathi" rises into place (the letters close up), the Nepali name follows,
///     a short gold line grows under it, and the tagline fades in.
///  6. When the app has finished checking the saved login ([ready]), the whole screen fades and
///     zooms gently away, showing the first real screen underneath.
///
/// A tap skips to the end. With "reduce motion" switched on in the phone's settings, the logo is
/// shown still for a moment instead. If the login check is slow (no internet), a small spinner
/// appears under the tagline so the screen does not look stuck.
class KsSplash extends StatefulWidget {
  const KsSplash({super.key, required this.ready, required this.onDone});

  /// True once the app is ready to show its first screen.
  final bool ready;

  /// Called when the fade-out has finished; the caller then removes the splash.
  final VoidCallback onDone;

  @override
  State<KsSplash> createState() => _KsSplashState();
}

class _KsSplashState extends State<KsSplash> with TickerProviderStateMixin {
  late final AnimationController _intro = AnimationController(
    vsync: this,
    duration: const Duration(milliseconds: 3400),
  );
  late final AnimationController _exit = AnimationController(vsync: this, duration: const Duration(milliseconds: 750));
  bool _started = false;
  bool _still = false; // "reduce motion": show the finished logo without movement

  @override
  void initState() {
    super.initState();
    _intro.addStatusListener((_) => _maybeLeave());
    _exit.addStatusListener((status) {
      if (status == AnimationStatus.completed) widget.onDone();
    });
  }

  @override
  void didChangeDependencies() {
    super.didChangeDependencies();
    if (_started) return;
    _started = true;
    _still = MediaQuery.maybeDisableAnimationsOf(context) ?? false;
    if (_still) {
      _intro.duration = const Duration(milliseconds: 1200);
      _exit.duration = const Duration(milliseconds: 250);
    }
    _intro.forward();
  }

  @override
  void didUpdateWidget(KsSplash oldWidget) {
    super.didUpdateWidget(oldWidget);
    if (widget.ready != oldWidget.ready) _maybeLeave();
  }

  /// Leave only when the animation has played and the app is ready.
  void _maybeLeave() {
    if (_intro.isCompleted && widget.ready && _exit.isDismissed) _exit.forward();
  }

  void _skip() {
    if (!_intro.isCompleted) _intro.value = 1;
    _maybeLeave();
  }

  @override
  void dispose() {
    _intro.dispose();
    _exit.dispose();
    super.dispose();
  }

  /// How far along one step is (0 to 1), for the part of the timeline from [start] to [end].
  static double _step(double t, double start, double end, [Curve curve = Curves.easeOutCubic]) =>
      curve.transform(((t - start) / (end - start)).clamp(0.0, 1.0));

  @override
  Widget build(BuildContext context) {
    final lang = context.watch<AppState>().language ?? 'ne';
    final fontFallback = fontFallbackFor(web: kIsWeb);
    return AnimatedBuilder(
      animation: Listenable.merge([_intro, _exit]),
      builder: (context, _) {
        final t = _still ? 1.0 : _intro.value;
        final leaving = Curves.easeInCubic.transform(_exit.value);
        final waiting = _intro.isCompleted && !widget.ready;
        return IgnorePointer(
          ignoring: _exit.value > 0.4, // let taps reach the app while it fades away
          child: GestureDetector(
            onTap: _skip,
            behavior: HitTestBehavior.opaque,
            child: Semantics(
              label: tr(lang, 'app_name'),
              child: Opacity(
                opacity: 1 - leaving,
                child: Transform.scale(scale: 1 + 0.08 * leaving, child: _scene(t, lang, fontFallback, waiting)),
              ),
            ),
          ),
        );
      },
    );
  }

  Widget _scene(double t, String lang, List<String> fontFallback, bool waiting) {
    final nameIn = _step(t, 0.42, 0.70);
    final nepaliIn = _step(t, 0.50, 0.76);
    final lineIn = _step(t, 0.58, 0.82, Curves.easeInOutCubic);
    final taglineIn = _step(t, 0.66, 0.92);
    TextStyle style(double size, FontWeight weight, Color colour, {double? spacing}) => TextStyle(
      fontSize: size,
      fontWeight: weight,
      color: colour,
      letterSpacing: spacing,
      height: 1.25,
      decoration: TextDecoration.none,
      fontFamilyFallback: fontFallback,
    );

    return DecoratedBox(
      decoration: const BoxDecoration(
        gradient: RadialGradient(
          center: Alignment(0, -0.25),
          radius: 1.15,
          colors: [Color(0xFF2F8A55), KsColors.green, KsColors.forest],
          stops: [0, 0.45, 1],
        ),
      ),
      child: KsLeafBackdrop(
        child: Center(
          child: Padding(
            padding: const EdgeInsets.symmetric(horizontal: 32),
            child: Column(
              mainAxisSize: MainAxisSize.min,
              children: [
                CustomPaint(painter: _Ripples(t), child: _badge(t)),
                const SizedBox(height: 34),
                // English name: the letters start wide apart and close up as it rises.
                Opacity(
                  opacity: nameIn,
                  child: Transform.translate(
                    offset: Offset(0, 22 * (1 - nameIn)),
                    child: Text(
                      tr('en', 'app_name'),
                      textAlign: TextAlign.center,
                      style: style(34, FontWeight.w800, Colors.white, spacing: 9 * (1 - nameIn) - 0.5),
                    ),
                  ),
                ),
                const SizedBox(height: 4),
                // Nepali name: no letter spacing, so the line on top of the letters stays joined.
                Opacity(
                  opacity: nepaliIn,
                  child: Transform.translate(
                    offset: Offset(0, 14 * (1 - nepaliIn)),
                    child: Text(
                      tr('ne', 'app_name'),
                      textAlign: TextAlign.center,
                      style: style(19, FontWeight.w700, Colors.white.withValues(alpha: 0.82)),
                    ),
                  ),
                ),
                const SizedBox(height: 16),
                Container(
                  width: 64 * lineIn,
                  height: 3,
                  decoration: BoxDecoration(color: KsColors.gold, borderRadius: BorderRadius.circular(2)),
                ),
                const SizedBox(height: 16),
                Opacity(
                  opacity: taglineIn,
                  child: ConstrainedBox(
                    constraints: const BoxConstraints(maxWidth: 300),
                    child: Text(
                      tr(lang, 'tagline'),
                      textAlign: TextAlign.center,
                      style: style(14.5, FontWeight.w500, Colors.white.withValues(alpha: 0.78)),
                    ),
                  ),
                ),
                // Same height with or without the spinner, so nothing jumps when it appears.
                SizedBox(
                  height: 56,
                  child: waiting
                      ? const Center(
                          child: SizedBox(
                            width: 20,
                            height: 20,
                            child: CircularProgressIndicator(strokeWidth: 2, color: Color(0xB3FFFFFF)),
                          ),
                        )
                      : null,
                ),
              ],
            ),
          ),
        ),
      ),
    );
  }

  /// The logo: the same green leaf on a white rounded square as [BrandMark] on a green header.
  Widget _badge(double t) {
    const size = 112.0;
    final appear = _step(t, 0.0, 0.16);
    final pop = _step(t, 0.0, 0.38, Curves.easeOutBack);
    final turn = -0.35 * (1 - _step(t, 0.0, 0.38));
    final grow = _step(t, 0.22, 0.64, const ElasticOutCurve(0.55));
    final unfurl = -0.7 * (1 - _step(t, 0.22, 0.56));
    final glint = _step(t, 0.56, 0.80, Curves.easeInOutCubic);
    const stem = Alignment(-0.5, 0.55); // where the leaf's stem is, so it grows from there
    final radius = BorderRadius.circular(size * 0.3);

    return Opacity(
      opacity: appear,
      child: Transform.rotate(
        angle: turn,
        child: Transform.scale(
          scale: pop,
          child: Container(
            width: size,
            height: size,
            decoration: BoxDecoration(
              color: Colors.white,
              borderRadius: radius,
              boxShadow: [
                const BoxShadow(color: Color(0x40000000), blurRadius: 34, offset: Offset(0, 16)),
                BoxShadow(
                  color: Colors.white.withValues(alpha: 0.22 * grow.clamp(0.0, 1.0)),
                  blurRadius: 44,
                  spreadRadius: 4,
                ),
              ],
            ),
            child: ClipRRect(
              borderRadius: radius,
              child: Stack(
                alignment: Alignment.center,
                children: [
                  Transform.rotate(
                    angle: unfurl,
                    alignment: stem,
                    child: Transform.scale(
                      scale: grow,
                      alignment: stem,
                      child: const Icon(Icons.eco, size: size * 0.6, color: KsColors.green),
                    ),
                  ),
                  if (glint > 0 && glint < 1)
                    Positioned.fill(
                      child: FractionalTranslation(
                        translation: Offset(-1.3 + 2.6 * glint, 0),
                        child: Transform.rotate(
                          angle: 0.45,
                          child: const Center(
                            child: FractionallySizedBox(
                              widthFactor: 0.32,
                              heightFactor: 1.9,
                              child: DecoratedBox(
                                decoration: BoxDecoration(
                                  gradient: LinearGradient(
                                    colors: [Color(0x00FFFFFF), Color(0x99E5F2E8), Color(0x00FFFFFF)],
                                  ),
                                ),
                              ),
                            ),
                          ),
                        ),
                      ),
                    ),
                ],
              ),
            ),
          ),
        ),
      ),
    );
  }
}

/// Three thin rings that spread out from the logo and fade, one after another.
class _Ripples extends CustomPainter {
  _Ripples(this.t);

  final double t;

  @override
  void paint(Canvas canvas, Size size) {
    final centre = size.center(Offset.zero);
    for (final delay in const [0.04, 0.16, 0.28]) {
      final p = _KsSplashState._step(t, delay, delay + 0.6);
      if (p <= 0 || p >= 1) continue;
      final paint = Paint()
        ..style = PaintingStyle.stroke
        ..strokeWidth = 1.6
        ..color = Colors.white.withValues(alpha: 0.28 * (1 - p));
      canvas.drawCircle(centre, 60 + 220 * p, paint);
    }
  }

  @override
  bool shouldRepaint(_Ripples old) => old.t != t;
}
