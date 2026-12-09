import 'package:flutter/material.dart';
import 'package:provider/provider.dart';

import '../../i18n/strings.dart';
import '../../state/app_state.dart';
import '../../theme.dart';
import '../../widgets/ks_widgets.dart';
import '../../widgets/veg_art.dart';

/// First screen: pick English or Nepali. Shown in both languages because none is chosen yet.
/// Restyled 24 Nov 2026 (green header with the logo and the five vegetables, big language cards).
class LanguageScreen extends StatelessWidget {
  const LanguageScreen({super.key});

  @override
  Widget build(BuildContext context) {
    final state = context.read<AppState>();
    return Scaffold(
      body: SingleChildScrollView(
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.stretch,
          children: [
            Container(
              decoration: const BoxDecoration(
                gradient: ksHeaderGradient,
                borderRadius: BorderRadius.vertical(bottom: Radius.circular(32)),
              ),
              child: ClipRRect(
                borderRadius: const BorderRadius.vertical(bottom: Radius.circular(32)),
                child: KsLeafBackdrop(
                  child: SafeArea(
                    bottom: false,
                    child: Center(
                      child: ConstrainedBox(
                        constraints: const BoxConstraints(maxWidth: 560),
                        child: Padding(
                          padding: const EdgeInsets.fromLTRB(24, 36, 24, 40),
                          child: Column(
                            children: [
                              const BrandMark(size: 64, onDark: true),
                              const SizedBox(height: 18),
                              Text(
                                tr('ne', 'app_name'),
                                textAlign: TextAlign.center,
                                style: const TextStyle(fontSize: 30, fontWeight: FontWeight.w800, color: Colors.white),
                              ),
                              Text(
                                tr('en', 'app_name'),
                                textAlign: TextAlign.center,
                                style: const TextStyle(
                                  fontSize: 18,
                                  fontWeight: FontWeight.w600,
                                  color: Color(0xDDFFFFFF),
                                  letterSpacing: 0.4,
                                ),
                              ),
                              const SizedBox(height: 12),
                              Text(
                                tr('ne', 'tagline'),
                                textAlign: TextAlign.center,
                                style: const TextStyle(color: Color(0xE6FFFFFF), height: 1.4),
                              ),
                              Text(
                                tr('en', 'tagline'),
                                textAlign: TextAlign.center,
                                style: const TextStyle(color: Color(0xCCFFFFFF), height: 1.4),
                              ),
                              const SizedBox(height: 24),
                              const VegRow(size: 48),
                            ],
                          ),
                        ),
                      ),
                    ),
                  ),
                ),
              ),
            ),
            Center(
              child: ConstrainedBox(
                constraints: const BoxConstraints(maxWidth: 480),
                child: Padding(
                  padding: const EdgeInsets.fromLTRB(20, 28, 20, 24),
                  child: Column(
                    crossAxisAlignment: CrossAxisAlignment.stretch,
                    children: [
                      Text(
                        '${tr('ne', 'choose_language')} / ${tr('en', 'choose_language')}',
                        textAlign: TextAlign.center,
                        style: const TextStyle(fontSize: 17, fontWeight: FontWeight.w800, color: KsColors.forest),
                      ),
                      const SizedBox(height: 16),
                      for (final (lang, mark, other) in const [('ne', 'ने', 'Nepali'), ('en', 'En', 'अङ्ग्रेजी')]) ...[
                        _LanguageCard(
                          mark: mark,
                          name: languageNames[lang]!,
                          other: other,
                          onTap: () => state.setLanguage(lang),
                        ),
                        const SizedBox(height: 12),
                      ],
                      const SizedBox(height: 8),
                      Text(
                        '${tr('ne', 'language_changeable')}\n${tr('en', 'language_changeable')}',
                        textAlign: TextAlign.center,
                        style: const TextStyle(color: KsColors.muted, fontSize: 13, height: 1.4),
                      ),
                    ],
                  ),
                ),
              ),
            ),
          ],
        ),
      ),
    );
  }
}

class _LanguageCard extends StatelessWidget {
  const _LanguageCard({required this.mark, required this.name, required this.other, required this.onTap});

  final String mark;
  final String name;
  final String other;
  final VoidCallback onTap;

  @override
  Widget build(BuildContext context) => Container(
    decoration: BoxDecoration(
      color: Colors.white,
      borderRadius: BorderRadius.circular(18),
      border: Border.all(color: KsColors.lineSoft),
      boxShadow: KsShadows.card,
    ),
    child: Material(
      type: MaterialType.transparency,
      child: InkWell(
        borderRadius: BorderRadius.circular(18),
        onTap: onTap,
        child: Padding(
          padding: const EdgeInsets.all(14),
          child: Row(
            children: [
              Container(
                width: 48,
                height: 48,
                alignment: Alignment.center,
                decoration: BoxDecoration(color: KsColors.mint, borderRadius: BorderRadius.circular(14)),
                child: Text(
                  mark,
                  style: const TextStyle(fontSize: 18, fontWeight: FontWeight.w800, color: KsColors.green),
                ),
              ),
              const SizedBox(width: 14),
              Expanded(
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    Text(
                      name,
                      style: const TextStyle(fontSize: 18, fontWeight: FontWeight.w800, color: KsColors.ink),
                    ),
                    Text(other, style: const TextStyle(color: KsColors.muted, fontSize: 13)),
                  ],
                ),
              ),
              const Icon(Icons.arrow_forward_rounded, color: KsColors.green),
            ],
          ),
        ),
      ),
    ),
  );
}
