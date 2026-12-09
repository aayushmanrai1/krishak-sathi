import 'package:flutter/material.dart';

import '../theme.dart';

/// Building blocks for every screen (cards, chips, notes), one look across the app.
/// Status: Implemented (Phase 0, 23 Nov 2026).

/// Colour of a chip or note box: the ks-chip / ks-note classes in theme.py.
enum KsKind { green, amber, gray, red, blue }

class _Palette {
  const _Palette(this.background, this.text, this.border);
  final Color background;
  final Color text;
  final Color border;
}

const _chipColours = {
  KsKind.green: _Palette(Color(0xFFDDEDE1), Color(0xFF185438), Color(0xFFCFE5D6)),
  KsKind.amber: _Palette(Color(0xFFFFF3E2), Color(0xFFA65D12), Color(0xFFF1D9B3)),
  KsKind.gray: _Palette(Color(0xFFEEF1EE), Color(0xFF68766C), Color(0xFFDDE3DE)),
  KsKind.red: _Palette(Color(0xFFFBE9E7), Color(0xFFB3261E), Color(0xFFF2C9C4)),
  KsKind.blue: _Palette(Color(0xFFEAF3FA), Color(0xFF326E9B), Color(0xFFCFE3F1)),
};

const _noteColours = {
  KsKind.green: _Palette(Color(0xFFEAF4ED), Color(0xFF185438), Color(0xFFCFE5D6)),
  KsKind.amber: _Palette(Color(0xFFFFF3E2), Color(0xFF8C5C22), Color(0xFFF1D9B3)),
  KsKind.gray: _Palette(Color(0xFFEEF1EE), Color(0xFF68766C), Color(0xFFDDE3DE)),
  KsKind.red: _Palette(Color(0xFFFBE9E7), Color(0xFFB3261E), Color(0xFFF2C9C4)),
  KsKind.blue: _Palette(Color(0xFFEAF3FA), Color(0xFF326E9B), Color(0xFFCFE3F1)),
};

/// Order / payment / listing / report status → chip colour (CHIP_KIND in theme.py).
const Map<String, KsKind> statusKinds = {
  'requested': KsKind.amber,
  'pending': KsKind.amber,
  'recorded': KsKind.amber,
  'partial': KsKind.amber,
  'paused': KsKind.amber,
  'draft': KsKind.amber,
  'new': KsKind.amber,
  'needs_details': KsKind.amber,
  'accepted': KsKind.green,
  'active': KsKind.green,
  'delivered': KsKind.green,
  'completed': KsKind.green,
  'paid': KsKind.green,
  'confirmed': KsKind.green,
  'reviewed': KsKind.green,
  'referred': KsKind.blue,
  'rejected': KsKind.red,
  'cancelled': KsKind.gray,
  'closed': KsKind.gray,
  'voided': KsKind.gray,
  'suspended': KsKind.red,
  'not_applicable': KsKind.gray,
  // Input requests (25 Nov 2026)
  'forwarded': KsKind.blue,
  'ready': KsKind.green,
  'collected': KsKind.green,
  'not_available': KsKind.red,
};

KsKind statusKind(String? status) => statusKinds[status] ?? KsKind.gray;

/// Small rounded status label.
class KsChip extends StatelessWidget {
  const KsChip(this.text, {super.key, this.status, this.kind});

  final String text;
  final String? status;
  final KsKind? kind;

  @override
  Widget build(BuildContext context) {
    final colours = _chipColours[kind ?? statusKind(status)]!;
    return Container(
      padding: const EdgeInsets.symmetric(horizontal: 10, vertical: 4),
      decoration: BoxDecoration(color: colours.background, borderRadius: BorderRadius.circular(999)),
      child: Row(
        mainAxisSize: MainAxisSize.min,
        children: [
          Container(
            width: 6,
            height: 6,
            decoration: BoxDecoration(color: colours.text, shape: BoxShape.circle),
          ),
          const SizedBox(width: 6),
          Flexible(
            child: Text(
              text,
              style: TextStyle(color: colours.text, fontSize: 12, fontWeight: FontWeight.w700),
            ),
          ),
        ],
      ),
    );
  }
}

/// Coloured message box. amber = warning or caution, blue = information, green = good news.
class KsNote extends StatelessWidget {
  const KsNote(this.text, {super.key, this.kind = KsKind.amber, this.title, this.icon});

  final String text;
  final KsKind kind;
  final String? title;
  final IconData? icon;

  static const _defaultIcons = {
    KsKind.amber: Icons.error_outline,
    KsKind.blue: Icons.info_outline,
    KsKind.green: Icons.check_circle_outline,
    KsKind.red: Icons.report_gmailerrorred,
    KsKind.gray: Icons.info_outline,
  };

  @override
  Widget build(BuildContext context) {
    final colours = _noteColours[kind]!;
    final style = TextStyle(color: colours.text, fontSize: 13.5, height: 1.35);
    return Container(
      width: double.infinity,
      padding: const EdgeInsets.fromLTRB(12, 12, 14, 12),
      decoration: BoxDecoration(
        color: colours.background,
        border: Border.all(color: colours.border),
        borderRadius: BorderRadius.circular(14),
      ),
      child: Row(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Icon(icon ?? _defaultIcons[kind], size: 20, color: colours.text),
          const SizedBox(width: 10),
          Expanded(
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                if (title != null && title!.isNotEmpty)
                  Text(title!, style: style.copyWith(fontWeight: FontWeight.w700, fontSize: 14)),
                Text(text, style: style),
              ],
            ),
          ),
        ],
      ),
    );
  }
}

/// The app's mark: a white leaf on a green rounded square (the same leaf as the app icon).
class BrandMark extends StatelessWidget {
  const BrandMark({super.key, this.size = 44, this.onDark = false});

  final double size;

  /// On a green header the square is white with a green leaf instead.
  final bool onDark;

  @override
  Widget build(BuildContext context) => Container(
    width: size,
    height: size,
    decoration: BoxDecoration(
      gradient: onDark ? null : ksHeaderGradient,
      color: onDark ? Colors.white : null,
      borderRadius: BorderRadius.circular(size * 0.3),
      boxShadow: onDark ? null : KsShadows.card,
    ),
    child: Icon(Icons.eco, size: size * 0.6, color: onDark ? KsColors.green : Colors.white),
  );
}

/// Green gradient panel with soft leaf shapes in the corner. Used for headers.
class KsGradientPanel extends StatelessWidget {
  const KsGradientPanel({super.key, required this.child, this.padding = const EdgeInsets.all(18), this.radius = 22});

  final Widget child;
  final EdgeInsets padding;
  final double radius;

  @override
  Widget build(BuildContext context) => Container(
    decoration: BoxDecoration(
      gradient: ksHeaderGradient,
      borderRadius: BorderRadius.circular(radius),
      boxShadow: KsShadows.card,
    ),
    child: ClipRRect(
      borderRadius: BorderRadius.circular(radius),
      child: KsLeafBackdrop(
        child: Padding(padding: padding, child: child),
      ),
    ),
  );
}

/// Soft white leaf shapes drawn behind [child] (used on green panels).
class KsLeafBackdrop extends StatelessWidget {
  const KsLeafBackdrop({super.key, required this.child});

  final Widget child;

  @override
  Widget build(BuildContext context) => CustomPaint(painter: _LeafPattern(), child: child);
}

class _LeafPattern extends CustomPainter {
  @override
  void paint(Canvas canvas, Size size) {
    final soft = Paint()..color = const Color(0x14FFFFFF);
    final softer = Paint()..color = const Color(0x0DFFFFFF);
    canvas.drawCircle(Offset(size.width + 10, -20), 90, softer);
    canvas.drawCircle(Offset(size.width - 30, size.height + 30), 70, softer);
    void leaf(Offset base, double length, double angle, Paint paint) {
      canvas.save();
      canvas.translate(base.dx, base.dy);
      canvas.rotate(angle);
      final path = Path()
        ..moveTo(0, 0)
        ..quadraticBezierTo(length * 0.5, -length * 0.32, length, 0)
        ..quadraticBezierTo(length * 0.5, length * 0.32, 0, 0)
        ..close();
      canvas.drawPath(path, paint);
      canvas.restore();
    }

    leaf(Offset(size.width - 70, size.height * 0.9), 90, -1.0, soft);
    leaf(Offset(size.width - 40, size.height * 0.95), 70, -1.6, softer);
    leaf(Offset(size.width - 110, size.height + 10), 60, -0.5, softer);
  }

  @override
  bool shouldRepaint(covariant CustomPainter oldDelegate) => false;
}

/// Green header card on a home screen: small label, big line, optional small line, optional widgets.
class KsHero extends StatelessWidget {
  const KsHero({super.key, required this.label, required this.big, this.sub, this.leading, this.trailing, this.footer});

  final String label;
  final String big;
  final String? sub;
  final Widget? leading;
  final Widget? trailing;
  final Widget? footer;

  @override
  Widget build(BuildContext context) {
    return KsGradientPanel(
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Row(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              if (leading != null) ...[leading!, const SizedBox(width: 12)],
              Expanded(
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    Text(
                      label.toUpperCase(),
                      style: const TextStyle(
                        color: Colors.white70,
                        fontSize: 11.5,
                        fontWeight: FontWeight.w700,
                        letterSpacing: 0.8,
                      ),
                    ),
                    const SizedBox(height: 4),
                    Text(
                      big,
                      style: const TextStyle(
                        color: Colors.white,
                        fontSize: 21,
                        fontWeight: FontWeight.w800,
                        letterSpacing: -0.3,
                      ),
                    ),
                  ],
                ),
              ),
              if (trailing != null) ...[const SizedBox(width: 8), trailing!],
            ],
          ),
          if (sub != null) ...[
            const SizedBox(height: 8),
            Text(sub!, style: const TextStyle(color: Color(0xE6FFFFFF), fontSize: 13.5, height: 1.35)),
          ],
          if (footer != null) ...[const SizedBox(height: 14), footer!],
        ],
      ),
    );
  }
}

/// Card heading with an optional picture on the left, a status chip on the right and a grey line below.
class KsTitleRow extends StatelessWidget {
  const KsTitleRow({
    super.key,
    required this.title,
    this.chipText,
    this.status,
    this.sub,
    this.leading,
    this.subLeading,
  });

  final String title;
  final String? chipText;
  final String? status;
  final String? sub;
  final Widget? leading;

  /// A small picture before [sub], for example the other person's profile picture (4 Dec 2026).
  final Widget? subLeading;

  @override
  Widget build(BuildContext context) {
    final text = Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        Wrap(
          alignment: WrapAlignment.spaceBetween,
          crossAxisAlignment: WrapCrossAlignment.center,
          spacing: 8,
          runSpacing: 4,
          children: [
            Text(
              title,
              style: const TextStyle(fontWeight: FontWeight.w700, fontSize: 16, color: KsColors.ink),
            ),
            if (chipText != null) KsChip(chipText!, status: status),
          ],
        ),
        if (sub != null) ...[
          const SizedBox(height: 3),
          if (subLeading == null)
            Text(sub!, style: const TextStyle(color: KsColors.muted, fontSize: 13))
          else
            Row(
              children: [
                subLeading!,
                const SizedBox(width: 6),
                Flexible(child: Text(sub!, style: const TextStyle(color: KsColors.muted, fontSize: 13))),
              ],
            ),
        ],
      ],
    );
    if (leading == null) return text;
    return Row(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        leading!,
        const SizedBox(width: 12),
        Expanded(child: text),
      ],
    );
  }
}

/// Label on the left, value on the right, one row per pair (rows() in theme.py).
/// Like the .ks-row CSS (flex-wrap): when label and value do not fit on one line, the value moves to
/// its own line under the label instead of being squeezed, so an email address is not cut mid-word.
class KsRows extends StatelessWidget {
  const KsRows(this.pairs, {super.key});

  final List<(String, String)> pairs;

  @override
  Widget build(BuildContext context) {
    return Column(
      children: [
        for (final (label, value) in pairs)
          Container(
            width: double.infinity,
            padding: const EdgeInsets.symmetric(vertical: 6),
            decoration: const BoxDecoration(
              border: Border(bottom: BorderSide(color: Color(0xFFEEF1EE))),
            ),
            child: Wrap(
              alignment: WrapAlignment.spaceBetween,
              spacing: 12,
              runSpacing: 2,
              children: [
                Text(label, style: const TextStyle(color: KsColors.muted, fontSize: 14)),
                Text(value, style: const TextStyle(fontWeight: FontWeight.w600, fontSize: 14)),
              ],
            ),
          ),
      ],
    );
  }
}
