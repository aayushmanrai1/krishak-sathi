import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:krishak_sathi/widgets/veg_art.dart';

// The drawn vegetable pictures (added 24 Nov 2026 instead of emojis) draw without errors at every size
// used in the app, for the five approved crops and for any other crop (a plain leaf).
void main() {
  testWidgets('every crop picture draws at small and large sizes', (tester) async {
    const all = ['tomato', 'potato', 'cauliflower', 'cabbage', 'green_beans', 'tea', 'unknown'];
    await tester.pumpWidget(Directionality(
      textDirection: TextDirection.ltr,
      child: Wrap(children: [
        for (final c in all) ...[CropBadge(c, size: 30), CropBadge(c, size: 56), VegIcon(c, size: 160)],
        const VegRow(),
      ]),
    ));
    expect(tester.takeException(), isNull);
    expect(find.byType(VegIcon), findsNWidgets(all.length * 3 + 5));
  });

  testWidgets('a badge with a name is read out by screen readers', (tester) async {
    await tester.pumpWidget(const Directionality(
      textDirection: TextDirection.ltr,
      child: Center(child: CropBadge('tomato', semanticLabel: 'Tomato')),
    ));
    expect(find.bySemanticsLabel('Tomato'), findsOneWidget);
  });
}
