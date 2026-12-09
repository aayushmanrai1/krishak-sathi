import 'dart:math' as math;

import 'package:flutter/material.dart';

/// Hand-drawn vegetable pictures for the five approved crops, made in code (no picture files, no
/// licences to track, sharp at every size). They replace the emoji icons, which looked different on
/// every phone. Added 24 Nov 2026 after user testing ("the vegetable icons look cheap").
/// Status: Implemented.

/// The five approved crops in white circles, for headers on the login and language screens.
class VegRow extends StatelessWidget {
  const VegRow({super.key, this.size = 50});

  final double size;

  static const _crops = ['tomato', 'potato', 'cauliflower', 'cabbage', 'green_beans'];

  @override
  Widget build(BuildContext context) => Wrap(
    spacing: 10,
    runSpacing: 10,
    children: [
      for (final c in _crops)
        Container(
          width: size,
          height: size,
          decoration: BoxDecoration(
            color: Colors.white,
            shape: BoxShape.circle,
            boxShadow: const [BoxShadow(color: Color(0x26000000), blurRadius: 10, offset: Offset(0, 4))],
          ),
          alignment: Alignment.center,
          child: VegIcon(c, size: size * 0.72),
        ),
    ],
  );
}

/// Soft background colour behind each vegetable.
const cropTints = {
  'tomato': Color(0xFFFDEBE7),
  'potato': Color(0xFFF8EEDC),
  'cauliflower': Color(0xFFEEF4E6),
  'cabbage': Color(0xFFE5F3E3),
  'green_beans': Color(0xFFE8F4DD),
};

Color cropTint(String crop) => cropTints[crop] ?? const Color(0xFFEAF4ED);

/// The vegetable picture alone, [size] pixels square.
class VegIcon extends StatelessWidget {
  const VegIcon(this.crop, {super.key, this.size = 40});

  final String crop;
  final double size;

  @override
  Widget build(BuildContext context) => SizedBox.square(
    dimension: size,
    child: CustomPaint(painter: _VegPainter(crop)),
  );
}

/// The vegetable on a soft rounded tile, used next to crop names everywhere.
class CropBadge extends StatelessWidget {
  const CropBadge(this.crop, {super.key, this.size = 44, this.semanticLabel});

  final String crop;
  final double size;
  final String? semanticLabel;

  @override
  Widget build(BuildContext context) => Semantics(
    label: semanticLabel,
    excludeSemantics: semanticLabel == null,
    child: Container(
      width: size,
      height: size,
      decoration: BoxDecoration(color: cropTint(crop), borderRadius: BorderRadius.circular(size * 0.3)),
      alignment: Alignment.center,
      child: VegIcon(crop, size: size * 0.78),
    ),
  );
}

class _VegPainter extends CustomPainter {
  _VegPainter(this.crop);

  final String crop;

  @override
  void paint(Canvas canvas, Size size) {
    // Everything is drawn on a 100 × 100 grid, then scaled.
    canvas.save();
    canvas.scale(size.width / 100, size.height / 100);
    switch (crop) {
      case 'tomato':
        _tomato(canvas);
      case 'potato':
        _potato(canvas);
      case 'cauliflower':
        _cauliflower(canvas);
      case 'cabbage':
        _cabbage(canvas);
      case 'green_beans':
        _beans(canvas);
      default:
        _leaf(canvas);
    }
    canvas.restore();
  }

  @override
  bool shouldRepaint(covariant _VegPainter old) => old.crop != crop;

  // ------------------------------------------------------------------ helpers

  static Paint _fill(Color c) => Paint()
    ..color = c
    ..isAntiAlias = true;

  static Paint _radial(Rect r, List<Color> colours, {Alignment centre = const Alignment(-0.35, -0.4)}) =>
      Paint()..shader = RadialGradient(center: centre, radius: 0.95, colors: colours).createShader(r);

  static Paint _linear(
    Rect r,
    List<Color> colours, {
    Alignment begin = Alignment.topLeft,
    Alignment end = Alignment.bottomRight,
  }) => Paint()..shader = LinearGradient(begin: begin, end: end, colors: colours).createShader(r);

  static Paint _stroke(Color c, double w) => Paint()
    ..color = c
    ..style = PaintingStyle.stroke
    ..strokeWidth = w
    ..strokeCap = StrokeCap.round
    ..strokeJoin = StrokeJoin.round;

  static void _shadow(Canvas canvas, double cx, double cy, double w) {
    canvas.drawOval(
      Rect.fromCenter(center: Offset(cx, cy), width: w, height: w * 0.16),
      Paint()
        ..color = const Color(0x22000000)
        ..maskFilter = const MaskFilter.blur(BlurStyle.normal, 2),
    );
  }

  /// A pointed leaf from [a] to [b], [width] wide at the middle, bending by [bend].
  static Path _leafPath(Offset a, Offset b, double width, {double bend = 0}) {
    final mid = Offset.lerp(a, b, 0.5)!;
    final dir = b - a;
    final normal = Offset(-dir.dy, dir.dx) / dir.distance;
    final c1 = mid + normal * (width + bend);
    final c2 = mid - normal * (width - bend);
    return Path()
      ..moveTo(a.dx, a.dy)
      ..quadraticBezierTo(c1.dx, c1.dy, b.dx, b.dy)
      ..quadraticBezierTo(c2.dx, c2.dy, a.dx, a.dy)
      ..close();
  }

  // ------------------------------------------------------------------ tomato

  void _tomato(Canvas canvas) {
    _shadow(canvas, 50, 91, 62);
    final body = Path()
      ..moveTo(50, 27)
      ..cubicTo(68, 22, 90, 34, 89, 58)
      ..cubicTo(88, 80, 70, 90, 50, 90)
      ..cubicTo(30, 90, 12, 80, 11, 58)
      ..cubicTo(10, 34, 32, 22, 50, 27)
      ..close();
    final r = const Rect.fromLTWH(10, 24, 80, 67);
    canvas.drawPath(body, _radial(r, const [Color(0xFFFF6B4F), Color(0xFFE23B2E), Color(0xFFB4231C)]));
    // Lobes.
    canvas.drawPath(
      Path()
        ..moveTo(36, 32)
        ..cubicTo(30, 50, 31, 72, 38, 87),
      _stroke(const Color(0x33A3160F), 1.6),
    );
    canvas.drawPath(
      Path()
        ..moveTo(64, 32)
        ..cubicTo(70, 50, 69, 72, 62, 87),
      _stroke(const Color(0x33A3160F), 1.6),
    );
    // Shine.
    canvas.drawOval(const Rect.fromLTWH(22, 38, 15, 9), _fill(const Color(0x66FFFFFF)));
    canvas.drawCircle(const Offset(41, 38), 2.2, _fill(const Color(0x55FFFFFF)));
    // Green calyx: five pointed leaves.
    const centre = Offset(50, 29);
    final calyx = _fill(const Color(0xFF2F8F3A));
    for (var i = 0; i < 5; i++) {
      final a = -math.pi / 2 + i * 2 * math.pi / 5 + math.pi / 5;
      final tip = centre + Offset(math.cos(a) * 17, math.sin(a) * 9 + 2);
      canvas.drawPath(_leafPath(centre, tip, 4), calyx);
    }
    canvas.drawCircle(centre, 4.5, _fill(const Color(0xFF247A30)));
    canvas.drawPath(
      Path()
        ..moveTo(50, 28)
        ..quadraticBezierTo(50, 18, 56, 13),
      _stroke(const Color(0xFF3D7A2A), 3.4),
    );
  }

  // ------------------------------------------------------------------ potato

  void _potato(Canvas canvas) {
    _shadow(canvas, 50, 86, 70);
    final body = Path()
      ..moveTo(22, 40)
      ..cubicTo(26, 24, 50, 20, 66, 25)
      ..cubicTo(84, 30, 93, 46, 88, 62)
      ..cubicTo(83, 79, 62, 86, 42, 83)
      ..cubicTo(21, 80, 9, 66, 13, 54)
      ..cubicTo(15, 47, 19, 45, 22, 40)
      ..close();
    final r = const Rect.fromLTWH(10, 20, 82, 66);
    canvas.drawPath(body, _radial(r, const [Color(0xFFF2CD8C), Color(0xFFD9A35A), Color(0xFFAE7536)]));
    // Eyes and freckles.
    final eye = _fill(const Color(0xFF94622B));
    for (final (x, y, w) in const [
      (35.0, 45.0, 4.2),
      (62.0, 38.0, 3.6),
      (71.0, 60.0, 4.0),
      (45.0, 68.0, 3.4),
      (26.0, 60.0, 2.8),
    ]) {
      canvas.drawOval(Rect.fromCenter(center: Offset(x, y), width: w, height: w * 0.6), eye);
    }
    final dot = _fill(const Color(0x55A06A2E));
    for (final (x, y) in const [(52.0, 52.0), (57.0, 72.0), (78.0, 48.0), (40.0, 33.0), (33.0, 74.0), (66.0, 50.0)]) {
      canvas.drawCircle(Offset(x, y), 1.1, dot);
    }
    canvas.drawOval(const Rect.fromLTWH(30, 30, 18, 8), _fill(const Color(0x55FFFFFF)));
  }

  // ------------------------------------------------------------------ cauliflower

  void _cauliflower(Canvas canvas) {
    _shadow(canvas, 50, 92, 66);
    // Leaves behind the head, fanning out on both sides.
    final back = _linear(const Rect.fromLTWH(4, 20, 92, 72), const [Color(0xFF5CB368), Color(0xFF2C7A3C)]);
    for (final (tip, w, bend) in const [
      (Offset(8, 30), 13.0, 4.0),
      (Offset(92, 30), 13.0, -4.0),
      (Offset(4, 58), 11.0, 2.0),
      (Offset(96, 58), 11.0, -2.0),
    ]) {
      canvas.drawPath(_leafPath(const Offset(50, 88), tip, w, bend: bend), back);
      canvas.drawLine(
        const Offset(50, 88),
        Offset.lerp(const Offset(50, 88), tip, 0.9)!,
        _stroke(const Color(0x66E8F7DC), 1.3),
      );
    }
    // Curd: creamy florets, back to front.
    const florets = [
      (38.0, 36.0, 10.5),
      (50.0, 31.0, 11.0),
      (62.0, 36.0, 10.5),
      (30.0, 47.0, 10.0),
      (43.0, 45.0, 11.5),
      (57.0, 45.0, 11.5),
      (70.0, 47.0, 10.0),
      (36.0, 57.0, 10.5),
      (50.0, 56.0, 11.5),
      (64.0, 57.0, 10.5),
    ];
    for (final (x, y, rad) in florets) {
      final r = Rect.fromCircle(center: Offset(x, y), radius: rad);
      canvas.drawCircle(Offset(x, y + 1.4), rad, _fill(const Color(0x2A7A6230)));
      canvas.drawCircle(Offset(x, y), rad, _radial(r, const [Color(0xFFFFFEF7), Color(0xFFF6ECCD), Color(0xFFE2D09C)]));
      canvas.drawCircle(Offset(x - rad * 0.3, y - rad * 0.35), rad * 0.18, _fill(const Color(0x99FFFFFF)));
    }
    // Front leaves wrapping the bottom of the head.
    final front = _linear(const Rect.fromLTWH(14, 50, 72, 44), const [Color(0xFF6CC172), Color(0xFF3A9149)]);
    canvas.drawPath(_leafPath(const Offset(52, 92), const Offset(14, 56), 12, bend: 5), front);
    canvas.drawPath(_leafPath(const Offset(48, 92), const Offset(86, 56), 12, bend: -5), front);
    canvas.drawLine(const Offset(50, 91), const Offset(19, 59), _stroke(const Color(0x88F0FAE8), 1.4));
    canvas.drawLine(const Offset(50, 91), const Offset(81, 59), _stroke(const Color(0x88F0FAE8), 1.4));
  }

  // ------------------------------------------------------------------ cabbage

  void _cabbage(Canvas canvas) {
    _shadow(canvas, 50, 92, 74);
    // Round outer leaves behind the head.
    final outer = _linear(const Rect.fromLTWH(4, 20, 92, 74), const [Color(0xFF6DB85E), Color(0xFF2F7F38)]);
    for (final (cx, angle) in const [(30.0, -0.55), (70.0, 0.55)]) {
      canvas.save();
      canvas.translate(cx, 58);
      canvas.rotate(angle);
      canvas.drawOval(Rect.fromCenter(center: Offset.zero, width: 42, height: 60), outer);
      canvas.drawLine(const Offset(0, 28), const Offset(0, -22), _stroke(const Color(0x77E8F7DC), 1.4));
      canvas.restore();
    }
    // The tight pale head.
    const c = Offset(50, 54);
    final head = Rect.fromCircle(center: c, radius: 28);
    canvas.drawOval(head, _radial(head, const [Color(0xFFF0FAE2), Color(0xFFC9E9AB), Color(0xFF94CD77)]));
    // Leaves wrapped around the head: one from each side.
    final wrapLeft = Path()
      ..moveTo(50, 90)
      ..cubicTo(22, 86, 14, 56, 28, 36)
      ..cubicTo(32, 54, 40, 70, 60, 80)
      ..close();
    final wrapRight = Path()
      ..moveTo(50, 90)
      ..cubicTo(78, 86, 88, 58, 74, 38)
      ..cubicTo(70, 56, 62, 72, 42, 80)
      ..close();
    canvas.drawPath(
      wrapLeft,
      _linear(const Rect.fromLTWH(14, 34, 46, 58), const [Color(0xFF8ECF73), Color(0xFF4E9F48)]),
    );
    canvas.drawPath(
      wrapRight,
      _linear(
        const Rect.fromLTWH(42, 36, 46, 56),
        const [Color(0xFF7DC566), Color(0xFF3F9240)],
        begin: Alignment.topRight,
        end: Alignment.bottomLeft,
      ),
    );
    final vein = _stroke(const Color(0x99F0FAE6), 1.4);
    canvas.drawPath(
      Path()
        ..moveTo(48, 88)
        ..quadraticBezierTo(26, 74, 27, 44),
      vein,
    );
    canvas.drawPath(
      Path()
        ..moveTo(52, 88)
        ..quadraticBezierTo(74, 74, 73, 46),
      vein,
    );
    // One overlapping leaf edge across the head, and a shine.
    canvas.drawPath(
      Path()
        ..moveTo(31, 52)
        ..cubicTo(36, 36, 56, 28, 72, 42),
      _stroke(const Color(0xFF9ED282), 2),
    );
    canvas.drawPath(
      Path()
        ..moveTo(50, 33)
        ..quadraticBezierTo(46, 46, 50, 60),
      _stroke(const Color(0x88FFFFFF), 1.3),
    );
    canvas.drawOval(const Rect.fromLTWH(37, 32, 11, 6), _fill(const Color(0x88FFFFFF)));
  }

  // ------------------------------------------------------------------ green beans

  void _beans(Canvas canvas) {
    _shadow(canvas, 52, 90, 62);
    _pod(
      canvas,
      const Offset(20, 22),
      const Offset(42, 70),
      const Offset(70, 88),
      const Color(0xFF3F9136),
      const Color(0xFF6CB84E),
    );
    _pod(
      canvas,
      const Offset(40, 12),
      const Offset(54, 62),
      const Offset(86, 80),
      const Color(0xFF4E9F3D),
      const Color(0xFF86CC5C),
    );
    _pod(
      canvas,
      const Offset(12, 40),
      const Offset(34, 80),
      const Offset(66, 92),
      const Color(0xFF2F7F2C),
      const Color(0xFF5DAA45),
    );
  }

  /// A slim bean pod along a curve, thicker where the beans are, pointed at both ends.
  void _pod(Canvas canvas, Offset a, Offset ctrl, Offset b, Color dark, Color light) {
    Offset at(double t) => Offset(
      (1 - t) * (1 - t) * a.dx + 2 * (1 - t) * t * ctrl.dx + t * t * b.dx,
      (1 - t) * (1 - t) * a.dy + 2 * (1 - t) * t * ctrl.dy + t * t * b.dy,
    );
    Offset normalAt(double t) {
      final d = at(math.min(1, t + 0.01)) - at(math.max(0, t - 0.01));
      return Offset(-d.dy, d.dx) / d.distance;
    }

    double width(double t) {
      final body = math.pow(math.sin(math.pi * t), 0.55).toDouble() * 5.4;
      final bumps = 0.9 * math.pow(math.sin(t * math.pi * 5), 2).toDouble() * math.sin(math.pi * t);
      return body + bumps;
    }

    const steps = 48;
    final top = <Offset>[], bottom = <Offset>[];
    for (var i = 0; i <= steps; i++) {
      final t = i / steps;
      final p = at(t), n = normalAt(t), w = width(t);
      top.add(p + n * w);
      bottom.add(p - n * w);
    }
    final pod = Path()..moveTo(top.first.dx, top.first.dy);
    for (final p in top.skip(1)) {
      pod.lineTo(p.dx, p.dy);
    }
    for (final p in bottom.reversed) {
      pod.lineTo(p.dx, p.dy);
    }
    pod.close();
    final box = pod.getBounds();
    canvas.drawPath(pod, _linear(box, [light, dark], begin: Alignment.topCenter, end: Alignment.bottomCenter));
    canvas.drawPath(pod, _stroke(dark.withValues(alpha: 0.5), 0.8));
    // Seam and shine.
    final seam = Path()..moveTo(at(0.06).dx, at(0.06).dy);
    for (var i = 1; i <= 20; i++) {
      final t = 0.06 + 0.88 * i / 20;
      final p = at(t) + normalAt(t) * (width(t) * 0.45);
      seam.lineTo(p.dx, p.dy);
    }
    canvas.drawPath(seam, _stroke(const Color(0x77FFFFFF), 1.1));
    // Stem cap at the start, thin tail at the end.
    final n0 = normalAt(0.02);
    final dir0 = at(0) - at(0.05);
    canvas.drawLine(at(0), at(0) + dir0 / dir0.distance * 5 + n0 * 1.5, _stroke(const Color(0xFF5C7F2A), 2.2));
    final dir1 = at(1) - at(0.95);
    canvas.drawLine(at(1), at(1) + dir1 / dir1.distance * 4 - normalAt(0.98) * 2, _stroke(dark, 1.2));
  }

  // ------------------------------------------------------------------ other crops (Proposed ones)

  void _leaf(Canvas canvas) {
    _shadow(canvas, 50, 90, 50);
    canvas.drawPath(
      _leafPath(const Offset(26, 84), const Offset(80, 18), 22),
      _linear(const Rect.fromLTWH(20, 15, 65, 72), const [Color(0xFF7CC468), Color(0xFF2B7A3B)]),
    );
    canvas.drawLine(const Offset(26, 84), const Offset(74, 26), _stroke(const Color(0x88E8F7DC), 2));
  }
}
