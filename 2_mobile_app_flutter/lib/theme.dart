import 'package:flutter/foundation.dart';
import 'package:flutter/material.dart';

/// Colours. The greens match the app icon (first used in the old Streamlit app).
/// Refreshed 24 Nov 2026 after user testing ("make it attractive"): softer lines and background,
/// a deep forest green for headers, and a harvest gold for highlights.
class KsColors {
  static const green = Color(0xFF216B45);
  static const greenDark = Color(0xFF185438);
  static const forest = Color(0xFF0F3D2A);
  static const leaf = Color(0xFF3E9B62);
  static const background = Color(0xFFF4F7F2);
  static const line = Color(0xFFDCE5DD);
  static const lineSoft = Color(0xFFE8EEE8);
  static const mint = Color(0xFFE5F2E8);
  static const muted = Color(0xFF66756B);
  static const ink = Color(0xFF17251C);
  static const gold = Color(0xFFF0A63A);
  static const amberBg = Color(0xFFFFF3E2);
  static const amberText = Color(0xFF8C5C22);
  static const amberLine = Color(0xFFF1D9B3);
  static const red = Color(0xFFC0392B);
  static const blue = Color(0xFF2F6F9F);
}

/// Shadows for cards and floating panels.
class KsShadows {
  static const card = [
    BoxShadow(color: Color(0x120F3D2A), blurRadius: 18, offset: Offset(0, 6)),
    BoxShadow(color: Color(0x0A0F3D2A), blurRadius: 3, offset: Offset(0, 1)),
  ];
  static const raised = [BoxShadow(color: Color(0x1F0F3D2A), blurRadius: 28, offset: Offset(0, 12))];
}

/// The green gradient used behind headers (home greeting, market summary, login).
const ksHeaderGradient = LinearGradient(
  begin: Alignment.topLeft,
  end: Alignment.bottomRight,
  colors: [Color(0xFF145A37), Color(0xFF216B45), Color(0xFF2F8A55)],
);

/// On the web, Nepali letters come from the bundled font (assets/fonts, SIL Open Font License) when the
/// normal font has none. Without it the web version showed boxes until the browser downloaded a font.
/// Phones already have a Nepali font, and naming one there would also change the English letters
/// (Android draws them with the first named font), so it is used on the web only.
List<String> fontFallbackFor({required bool web}) => web ? const ['NotoSansDevanagari'] : const [];

ThemeData buildTheme({bool web = kIsWeb}) {
  final nepaliFontFallback = fontFallbackFor(web: web);
  final scheme = ColorScheme.fromSeed(
    seedColor: KsColors.green,
    primary: KsColors.green,
    surface: Colors.white,
    error: KsColors.red,
  ).copyWith(surfaceTint: Colors.transparent, outline: KsColors.line, outlineVariant: KsColors.lineSoft);
  final rounded = RoundedRectangleBorder(borderRadius: BorderRadius.circular(14));
  TextStyle font(double size, FontWeight weight, {Color? color, double? spacing}) => TextStyle(
    fontSize: size,
    fontWeight: weight,
    color: color,
    letterSpacing: spacing,
    fontFamilyFallback: nepaliFontFallback,
  );
  final base = ThemeData(colorScheme: scheme, fontFamilyFallback: nepaliFontFallback);
  return base.copyWith(
    scaffoldBackgroundColor: KsColors.background,
    textTheme: base.textTheme
        .copyWith(
          headlineSmall: font(24, FontWeight.w800, spacing: -0.4),
          titleLarge: font(20, FontWeight.w700, spacing: -0.2),
          titleMedium: font(16, FontWeight.w700),
          bodyLarge: font(16, FontWeight.w400).copyWith(height: 1.35),
          bodyMedium: font(14, FontWeight.w400).copyWith(height: 1.35),
        )
        .apply(bodyColor: KsColors.ink, displayColor: KsColors.ink, fontFamilyFallback: nepaliFontFallback),
    appBarTheme: AppBarTheme(
      backgroundColor: KsColors.background,
      foregroundColor: KsColors.greenDark,
      elevation: 0,
      scrolledUnderElevation: 0,
      centerTitle: false,
      toolbarHeight: 60,
      titleTextStyle: font(21, FontWeight.w800, color: KsColors.forest, spacing: -0.3),
    ),
    cardTheme: CardThemeData(
      color: Colors.white,
      elevation: 0,
      margin: EdgeInsets.zero,
      shape: RoundedRectangleBorder(
        borderRadius: BorderRadius.circular(18),
        side: const BorderSide(color: KsColors.lineSoft),
      ),
    ),
    filledButtonTheme: FilledButtonThemeData(
      style: FilledButton.styleFrom(
        minimumSize: const Size.fromHeight(52),
        backgroundColor: KsColors.green,
        disabledBackgroundColor: KsColors.line,
        shape: rounded,
        elevation: 0,
        textStyle: font(16, FontWeight.w700),
      ),
    ),
    // An "off" switch draws its knob and border in the outline colour, which is the light line colour here, so the
    // knob could not be seen (found in the browser, 3 Dec 2026). Off switches use the darker muted colour instead.
    switchTheme: SwitchThemeData(
      thumbColor: WidgetStateProperty.resolveWith((st) => st.contains(WidgetState.selected) ? null : KsColors.muted),
      trackOutlineColor: WidgetStateProperty.resolveWith(
        (st) => st.contains(WidgetState.selected) ? null : KsColors.muted,
      ),
    ),
    outlinedButtonTheme: OutlinedButtonThemeData(
      style: OutlinedButton.styleFrom(
        minimumSize: const Size.fromHeight(52),
        foregroundColor: KsColors.greenDark,
        backgroundColor: Colors.white,
        shape: rounded,
        side: const BorderSide(color: KsColors.line),
        textStyle: font(16, FontWeight.w600),
      ),
    ),
    textButtonTheme: TextButtonThemeData(
      style: TextButton.styleFrom(foregroundColor: KsColors.green, textStyle: font(15, FontWeight.w600)),
    ),
    inputDecorationTheme: InputDecorationTheme(
      filled: true,
      fillColor: Colors.white,
      contentPadding: const EdgeInsets.symmetric(horizontal: 16, vertical: 16),
      labelStyle: const TextStyle(color: KsColors.muted),
      floatingLabelStyle: const TextStyle(color: KsColors.green, fontWeight: FontWeight.w600),
      prefixIconColor: KsColors.muted,
      suffixIconColor: KsColors.muted,
      border: OutlineInputBorder(borderRadius: BorderRadius.circular(14)),
      enabledBorder: OutlineInputBorder(
        borderRadius: BorderRadius.circular(14),
        borderSide: const BorderSide(color: KsColors.line),
      ),
      focusedBorder: OutlineInputBorder(
        borderRadius: BorderRadius.circular(14),
        borderSide: const BorderSide(color: KsColors.green, width: 1.8),
      ),
    ),
    navigationBarTheme: NavigationBarThemeData(
      backgroundColor: Colors.white,
      indicatorColor: KsColors.mint,
      height: 68,
      elevation: 0,
      labelTextStyle: WidgetStateProperty.resolveWith(
        (states) => font(
          12,
          states.contains(WidgetState.selected) ? FontWeight.w700 : FontWeight.w500,
          color: states.contains(WidgetState.selected) ? KsColors.green : KsColors.muted,
        ),
      ),
      iconTheme: WidgetStateProperty.resolveWith(
        (states) => IconThemeData(color: states.contains(WidgetState.selected) ? KsColors.green : KsColors.muted),
      ),
    ),
    navigationRailTheme: NavigationRailThemeData(
      backgroundColor: Colors.white,
      indicatorColor: KsColors.mint,
      selectedIconTheme: const IconThemeData(color: KsColors.green),
      unselectedIconTheme: const IconThemeData(color: KsColors.muted),
      selectedLabelTextStyle: font(13, FontWeight.w700, color: KsColors.green),
      unselectedLabelTextStyle: font(13, FontWeight.w500, color: KsColors.muted),
    ),
    tabBarTheme: TabBarThemeData(
      labelColor: KsColors.green,
      unselectedLabelColor: KsColors.muted,
      indicatorColor: KsColors.green,
      dividerColor: KsColors.lineSoft,
      labelStyle: font(15, FontWeight.w700),
      unselectedLabelStyle: font(15, FontWeight.w500),
    ),
    chipTheme: ChipThemeData(
      shape: const StadiumBorder(),
      side: const BorderSide(color: KsColors.line),
      backgroundColor: Colors.white,
      selectedColor: KsColors.green,
      labelStyle: font(13, FontWeight.w600, color: KsColors.ink),
    ),
    expansionTileTheme: const ExpansionTileThemeData(
      shape: Border(),
      collapsedShape: Border(),
      iconColor: KsColors.green,
      collapsedIconColor: KsColors.muted,
      textColor: KsColors.ink,
      collapsedTextColor: KsColors.ink,
    ),
    dividerTheme: const DividerThemeData(color: KsColors.lineSoft, thickness: 1, space: 24),
    checkboxTheme: CheckboxThemeData(
      shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(5)),
      side: const BorderSide(color: KsColors.muted, width: 1.6),
    ),
    snackBarTheme: SnackBarThemeData(
      behavior: SnackBarBehavior.floating,
      backgroundColor: KsColors.forest,
      shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(12)),
      contentTextStyle: font(14, FontWeight.w500, color: Colors.white),
    ),
    dialogTheme: DialogThemeData(
      backgroundColor: Colors.white,
      shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(22)),
    ),
    bottomSheetTheme: const BottomSheetThemeData(
      backgroundColor: Colors.white,
      showDragHandle: true,
      shape: RoundedRectangleBorder(borderRadius: BorderRadius.vertical(top: Radius.circular(24))),
    ),
    progressIndicatorTheme: const ProgressIndicatorThemeData(color: KsColors.green),
    listTileTheme: const ListTileThemeData(iconColor: KsColors.green),
  );
}
