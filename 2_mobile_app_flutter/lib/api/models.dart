/// Shapes of the backend's answers (see 1_backend_server/app/auth_schemas.py and 1_backend_server/app/schemas.py).
library;

class User {
  const User({
    required this.id,
    required this.role,
    required this.fullName,
    required this.phone,
    this.email,
    required this.language,
    required this.status,
    this.avatar,
  });

  final String id;
  final String role; // farmer, buyer or admin
  final String fullName;
  final String phone;
  final String? email;
  final String language;
  final String status;

  /// Profile picture (Proposed, 4 Dec 2026): "preset:1".."preset:4", "photo:V", or null for initials.
  final String? avatar;

  factory User.fromJson(Map<String, dynamic> j) => User(
    id: j['id'] as String,
    role: j['role'] as String,
    fullName: j['full_name'] as String,
    phone: j['phone'] as String,
    email: j['email'] as String?,
    language: (j['language'] as String?) ?? 'ne',
    status: j['status'] as String,
    avatar: j['avatar'] as String?,
  );
}

/// Answer of POST /api/auth/login, /api/auth/login/verify and /api/auth/remember.
/// Either a finished login (accessToken + user) or a request for the emailed code (twoStepRequired).
class LoginResult {
  const LoginResult({
    this.accessToken,
    this.user,
    this.rememberToken,
    this.twoStepRequired = false,
    this.challengeToken,
    this.sentTo,
  });

  final String? accessToken;
  final User? user;
  final String? rememberToken;
  final bool twoStepRequired;
  final String? challengeToken;
  final String? sentTo;

  factory LoginResult.fromJson(Map<String, dynamic> j) => LoginResult(
    accessToken: j['access_token'] as String?,
    user: j['user'] == null ? null : User.fromJson(j['user'] as Map<String, dynamic>),
    rememberToken: j['remember_token'] as String?,
    twoStepRequired: (j['two_step_required'] as bool?) ?? false,
    challengeToken: j['challenge_token'] as String?,
    sentTo: j['sent_to'] as String?,
  );
}

class PriceItem {
  const PriceItem({
    required this.itemKey,
    required this.nameNe,
    this.nameEn,
    required this.unit,
    required this.min,
    required this.max,
    this.avg,
    this.change,
    this.cropGroup,
    this.raw = const {},
  });

  final String itemKey;
  final String nameNe;
  final String? nameEn;
  final String unit;
  final double min;
  final double max;
  final double? avg;

  /// Change of this item's Kalimati average since its own previous market day, in % (null: nothing to compare).
  final double? change;

  /// One of the 5 approved crops when Kalimati's item is one of their varieties (null for other items).
  final String? cropGroup;

  /// Everything the server sent for this item (dates, previous price, …), for its detail page.
  final Map<String, dynamic> raw;

  factory PriceItem.fromJson(Map<String, dynamic> j) => PriceItem(
    itemKey: j['item_key'] as String,
    nameNe: j['item_name_ne'] as String,
    nameEn: j['item_name_en'] as String?,
    unit: j['unit'] as String,
    min: (j['price_min'] as num).toDouble(),
    max: (j['price_max'] as num).toDouble(),
    avg: (j['price_avg'] as num?)?.toDouble(),
    change: (j['change_vs_previous_pct'] as num?)?.toDouble(),
    cropGroup: j['crop_group'] as String?,
    raw: j,
  );
}

/// Answer of GET /api/prices/latest.
class LatestPrices {
  const LatestPrices({this.dateBs, required this.isStale, required this.items});

  final String? dateBs;
  final bool isStale;
  final List<PriceItem> items;

  factory LatestPrices.fromJson(Map<String, dynamic> j) => LatestPrices(
    dateBs: j['price_date_bs'] as String?,
    isStale: (j['is_stale'] as bool?) ?? true,
    items: [
      for (final item in (j['items'] as List<dynamic>? ?? const [])) PriceItem.fromJson(item as Map<String, dynamic>),
    ],
  );
}
