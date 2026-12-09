/// Numbers shown the same way as number() in the old Streamlit app:
/// 12.0 → "12", 12.5 → "12.5", 1200 → "1,200", 1234.567 → "1,234.57".
String formatNumber(num value) {
  final parts = value.abs().toStringAsFixed(2).split('.');
  final whole = parts[0].replaceAllMapped(RegExp(r'\B(?=(\d{3})+(?!\d))'), (_) => ',');
  final fraction = parts[1].replaceFirst(RegExp(r'0+$'), '');
  final text = fraction.isEmpty ? whole : '$whole.$fraction';
  return value < 0 && text != '0' ? '-$text' : text;
}
