import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:krishak_sathi/widgets/ks_widgets.dart';

/// Widths below are for the test font, in which every letter is a square: 14 points wide at size 14.
Future<void> pumpRows(WidgetTester tester, double width, List<(String, String)> pairs) async {
  await tester.pumpWidget(MaterialApp(
    home: Scaffold(
      body: Align(
        alignment: Alignment.topLeft,
        child: SizedBox(width: width, child: KsRows(pairs)),
      ),
    ),
  ));
}

void main() {
  testWidgets('label and value share one line when they fit, value on the right', (tester) async {
    // 'Phone number' (12 letters) + gap 12 + '+9779812345678' (14 letters) = 168 + 12 + 196 = 376
    await pumpRows(tester, 400, [('Phone number', '+9779812345678')]);
    final label = tester.getRect(find.text('Phone number'));
    final value = tester.getRect(find.text('+9779812345678'));
    expect(value.top, label.top);
    expect(value.right, closeTo(400, 0.5));
  });

  testWidgets('a long email moves under the label in one piece instead of being cut mid-word', (tester) async {
    // 'Email' (70) + gap 12 + the email (40 letters = 560) = 642: too wide for one line of 600,
    // but the email alone (560) fits. Before the fix it was squeezed into half the width and cut.
    const email = 'emulator.farmer.65533e@krishaksathi.test';
    await pumpRows(tester, 600, [('Email', email)]);
    final label = tester.getRect(find.text('Email'));
    final value = tester.getRect(find.text(email));
    expect(value.top, greaterThan(label.bottom - 0.5), reason: 'value goes under the label');
    expect(value.height, closeTo(label.height, 0.5), reason: 'email stays on one line');
  });
}
