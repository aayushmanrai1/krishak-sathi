import 'dart:math' as math;

import 'package:flutter/material.dart';

import '../theme.dart';

/// The four ready-made profile pictures (Proposed, 4 Dec 2026). Drawn in code like the vegetables in veg_art.dart:
/// original simple drawings, no picture files, no photos of real people, nothing to licence, sharp at every size.
/// The backend stores only the number ("preset:1".."preset:4", 1_backend_server/app/avatar_rules.py).
/// 1 farmer with a hat, 2 vegetable basket (for shops), 3 leaf, 4 tractor.
const avatarPresets = [1, 2, 3, 4];

/// "preset:3" -> 3; anything else -> null.
int? presetNumber(String? avatar) {
  if (avatar == null || !avatar.startsWith('preset:')) return null;
  final n = int.tryParse(avatar.substring(7));
  return avatarPresets.contains(n) ? n : null;
}

/// One ready-made picture, filling a circle [size] pixels wide.
class AvatarArt extends StatelessWidget {
  const AvatarArt(this.preset, {super.key, this.size = 48});

  final int preset;
  final double size;

  @override
  Widget build(BuildContext context) => SizedBox.square(
    dimension: size,
    child: ClipOval(child: CustomPaint(painter: _AvatarPainter(preset))),
  );
}

class _AvatarPainter extends CustomPainter {
  _AvatarPainter(this.preset);

  final int preset;

  @override
  void paint(Canvas canvas, Size size) {
    // Drawn on a 100 x 100 grid, then scaled (as in veg_art.dart).
    canvas.save();
    canvas.scale(size.width / 100, size.height / 100);
    switch (preset) {
      case 1:
        _farmer(canvas);
      case 2:
        _basket(canvas);
      case 3:
        _leaf(canvas);
      default:
        _tractor(canvas);
    }
    canvas.restore();
  }

  @override
  bool shouldRepaint(covariant _AvatarPainter old) => old.preset != preset;

  // ------------------------------------------------------------------ helpers

  static const _box = Rect.fromLTWH(0, 0, 100, 100);

  static Paint _fill(Color c) => Paint()
    ..color = c
    ..isAntiAlias = true;

  static Paint _stroke(Color c, double w) => Paint()
    ..color = c
    ..style = PaintingStyle.stroke
    ..strokeWidth = w
    ..strokeCap = StrokeCap.round
    ..strokeJoin = StrokeJoin.round;

  static void _background(Canvas canvas, Color top, Color bottom) => canvas.drawRect(
    _box,
    Paint()
      ..shader = LinearGradient(
        begin: Alignment.topCenter,
        end: Alignment.bottomCenter,
        colors: [top, bottom],
      ).createShader(_box),
  );

  // ------------------------------------------------------------------ 1 farmer with a hat

  static void _farmer(Canvas canvas) {
    _background(canvas, const Color(0xFFE9F5EC), const Color(0xFFC9E6D2));
    const skin = Color(0xFFDDA273);
    const skinDark = Color(0xFFC1855A);
    // shirt and shoulders
    canvas.drawPath(
      Path()
        ..moveTo(12, 104)
        ..quadraticBezierTo(14, 76, 50, 73)
        ..quadraticBezierTo(86, 76, 88, 104)
        ..close(),
      _fill(KsColors.green),
    );
    // neck and the open collar
    canvas.drawRect(const Rect.fromLTWH(44, 60, 12, 16), _fill(skinDark));
    canvas.drawPath(
      Path()
        ..moveTo(42, 74)
        ..lineTo(50, 85)
        ..lineTo(58, 74)
        ..close(),
      _fill(skinDark),
    );
    canvas.drawLine(const Offset(42, 74), const Offset(50, 85), _stroke(KsColors.greenDark, 2));
    canvas.drawLine(const Offset(58, 74), const Offset(50, 85), _stroke(KsColors.greenDark, 2));
    // face, ears, hair at the sides
    canvas.drawCircle(const Offset(34.5, 52), 4, _fill(skinDark));
    canvas.drawCircle(const Offset(65.5, 52), 4, _fill(skinDark));
    canvas.drawCircle(const Offset(50, 51), 16, _fill(skin));
    canvas.drawPath(
      Path()
        ..moveTo(34, 46)
        ..quadraticBezierTo(35, 39, 40, 37)
        ..lineTo(41, 44)
        ..close(),
      _fill(const Color(0xFF3B2A20)),
    );
    canvas.drawPath(
      Path()
        ..moveTo(66, 46)
        ..quadraticBezierTo(65, 39, 60, 37)
        ..lineTo(59, 44)
        ..close(),
      _fill(const Color(0xFF3B2A20)),
    );
    // eyes, cheeks, smile
    canvas.drawCircle(const Offset(44, 51), 1.9, _fill(const Color(0xFF2B2118)));
    canvas.drawCircle(const Offset(56, 51), 1.9, _fill(const Color(0xFF2B2118)));
    canvas.drawCircle(const Offset(40.5, 56.5), 2.6, _fill(const Color(0x40E0533D)));
    canvas.drawCircle(const Offset(59.5, 56.5), 2.6, _fill(const Color(0x40E0533D)));
    canvas.drawArc(const Rect.fromLTWH(44, 52, 12, 8), 0.35, 2.44, false, _stroke(const Color(0xFF7A3E26), 1.8));
    // wide straw hat: brim, crown, green band
    canvas.drawOval(const Rect.fromLTWH(17, 33, 66, 13), _fill(const Color(0xFFD9A23B)));
    canvas.drawOval(const Rect.fromLTWH(19, 33, 62, 10), _fill(const Color(0xFFEDC15A)));
    canvas.drawPath(
      Path()
        ..moveTo(35, 39)
        ..quadraticBezierTo(35, 19, 50, 19)
        ..quadraticBezierTo(65, 19, 65, 39)
        ..close(),
      _fill(const Color(0xFFF0C861)),
    );
    canvas.drawPath(
      Path()
        ..moveTo(35.3, 33.5)
        ..lineTo(64.7, 33.5)
        ..lineTo(65, 39)
        ..lineTo(35, 39)
        ..close(),
      _fill(KsColors.leaf),
    );
    canvas.drawLine(const Offset(42, 24), const Offset(44, 31), _stroke(const Color(0x33FFFFFF), 2.4));
  }

  // ------------------------------------------------------------------ 2 vegetable basket (for shops)

  static void _basket(Canvas canvas) {
    _background(canvas, const Color(0xFFFFF4E3), const Color(0xFFF6DDB4));
    const brown = Color(0xFFB4773A);
    const brownDark = Color(0xFF85552A);
    // handle behind everything
    canvas.drawPath(
      Path()
        ..moveTo(27, 58)
        ..cubicTo(27, 18, 73, 18, 73, 58),
      _stroke(brownDark, 4.5),
    );
    // green beans leaning at the back
    canvas.drawPath(
      Path()
        ..moveTo(62, 56)
        ..quadraticBezierTo(70, 40, 66, 26),
      _stroke(const Color(0xFF5DA548), 4.2),
    );
    canvas.drawPath(
      Path()
        ..moveTo(67, 56)
        ..quadraticBezierTo(77, 44, 76, 31),
      _stroke(const Color(0xFF4C9440), 4.2),
    );
    // cabbage
    canvas.drawCircle(const Offset(58, 51), 13, _fill(const Color(0xFF8CC66F)));
    canvas.drawArc(const Rect.fromLTWH(48, 42, 20, 20), 3.6, 2.0, false, _stroke(const Color(0xFFDDF0C9), 2));
    canvas.drawLine(const Offset(58, 41), const Offset(58, 58), _stroke(const Color(0xFFDDF0C9), 1.6));
    // tomato with its green star
    canvas.drawCircle(const Offset(38, 52), 12, _fill(const Color(0xFFE2493B)));
    canvas.drawCircle(const Offset(34, 48), 3.2, _fill(const Color(0x55FFFFFF)));
    final star = Path();
    for (var i = 0; i < 5; i++) {
      final a = -1.5708 + i * 1.2566;
      star
        ..moveTo(38, 41)
        ..lineTo(38 + 6 * math.cos(a), 41 + 3.5 * math.sin(a) + 1);
    }
    canvas.drawPath(star, _stroke(const Color(0xFF3F8A3A), 2.2));
    // basket body with weave and rim
    final body = Path()
      ..moveTo(19, 58)
      ..lineTo(81, 58)
      ..lineTo(73, 86)
      ..quadraticBezierTo(50, 90, 27, 86)
      ..close();
    canvas.drawPath(body, _fill(brown));
    canvas.save();
    canvas.clipPath(body);
    for (final y in [66.0, 74.0, 82.0]) {
      canvas.drawLine(Offset(15, y), Offset(85, y), _stroke(brownDark, 1.6));
    }
    for (var x = 25.0; x <= 76; x += 8.5) {
      canvas.drawLine(Offset(x, 58), Offset(x + (x - 50) * 0.15, 90), _stroke(const Color(0x66FFE2B8), 1.4));
    }
    canvas.restore();
    canvas.drawRRect(RRect.fromLTRBR(16, 54, 84, 61, const Radius.circular(3.5)), _fill(brownDark));
  }

  // ------------------------------------------------------------------ 3 leaf

  static void _leaf(Canvas canvas) {
    _background(canvas, const Color(0xFFE6F4EA), const Color(0xFFBFE1C9));
    final leaf = Path()
      ..moveTo(27, 76)
      ..cubicTo(19, 46, 42, 22, 77, 21)
      ..cubicTo(80, 54, 60, 80, 27, 76)
      ..close();
    canvas.drawPath(
      leaf,
      Paint()
        ..shader = const LinearGradient(
          begin: Alignment.topRight,
          end: Alignment.bottomLeft,
          colors: [Color(0xFF5DB37A), KsColors.green],
        ).createShader(const Rect.fromLTWH(19, 21, 61, 59)),
    );
    // midrib and veins
    canvas.drawPath(
      Path()
        ..moveTo(28, 75)
        ..quadraticBezierTo(48, 52, 74, 24),
      _stroke(const Color(0xCCDFF3E4), 2.2),
    );
    for (final (from, to) in [
      (const Offset(40, 61), const Offset(36, 46)),
      (const Offset(40, 61), const Offset(56, 66)),
      (const Offset(51, 49), const Offset(48, 34)),
      (const Offset(51, 49), const Offset(66, 53)),
      (const Offset(62, 37), const Offset(61, 26)),
      (const Offset(62, 37), const Offset(73, 39)),
    ]) {
      canvas.drawLine(from, to, _stroke(const Color(0x99DFF3E4), 1.5));
    }
    // stem
    canvas.drawPath(
      Path()
        ..moveTo(28, 75)
        ..quadraticBezierTo(23, 81, 17, 84),
      _stroke(KsColors.greenDark, 3.2),
    );
    // a drop of dew
    canvas.drawOval(const Rect.fromLTWH(60, 56, 7, 9), _fill(const Color(0xB3FFFFFF)));
  }

  // ------------------------------------------------------------------ 4 tractor

  static void _tractor(Canvas canvas) {
    _background(canvas, const Color(0xFFE6F0F7), const Color(0xFFD2E4EF));
    const red = Color(0xFFD5483B);
    const redDark = Color(0xFFA9362C);
    const tyre = Color(0xFF2E3833);
    const hub = Color(0xFFF0B43C);
    // sun and field
    canvas.drawCircle(const Offset(78, 22), 8, _fill(const Color(0xFFF6CE5B)));
    canvas.drawRect(const Rect.fromLTWH(0, 76, 100, 24), _fill(const Color(0xFF86C493)));
    canvas.drawLine(const Offset(0, 76), const Offset(100, 76), _stroke(const Color(0xFF5FA872), 2));
    // exhaust pipe
    canvas.drawRRect(RRect.fromLTRBR(62, 36, 66, 52, const Radius.circular(1.5)), _fill(tyre));
    // cabin with window and roof
    canvas.drawRRect(RRect.fromLTRBR(22, 36, 46, 68, const Radius.circular(3)), _fill(red));
    canvas.drawRRect(RRect.fromLTRBR(26, 40, 42, 52, const Radius.circular(2)), _fill(const Color(0xFFCDE7F6)));
    canvas.drawRRect(RRect.fromLTRBR(19, 32, 49, 37, const Radius.circular(2.5)), _fill(redDark));
    // bonnet
    canvas.drawRRect(RRect.fromLTRBR(44, 50, 78, 68, const Radius.circular(4)), _fill(red));
    canvas.drawLine(const Offset(50, 56), const Offset(72, 56), _stroke(redDark, 1.6));
    canvas.drawLine(const Offset(50, 61), const Offset(72, 61), _stroke(redDark, 1.6));
    // big back wheel, small front wheel
    canvas.drawCircle(const Offset(33, 70), 14, _fill(tyre));
    canvas.drawCircle(const Offset(33, 70), 6, _fill(hub));
    canvas.drawCircle(const Offset(69, 74), 8.5, _fill(tyre));
    canvas.drawCircle(const Offset(69, 74), 3.5, _fill(hub));
  }
}
