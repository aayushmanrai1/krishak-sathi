import 'dart:async';
import 'dart:typed_data';

import 'package:flutter/material.dart';
import 'package:provider/provider.dart';

import '../api/api_client.dart';
import '../state/app_state.dart';
import '../theme.dart';
import 'avatar_art.dart';

/// Profile pictures (Proposed, 4 Dec 2026). A person's picture is one of three things (backend: app/avatar_rules.py):
/// a ready-made drawing ("preset:1".."preset:4"), their own photo ("photo:V"), or nothing (null), which shows the
/// first letters of their name as before.

/// First letters of the first two words of a name, in capitals ("Sita Rai" -> "SR").
String initialsOf(String name) => name
    .trim()
    .split(RegExp(r'\s+'))
    .where((w) => w.isNotEmpty)
    .take(2)
    .map((w) => w.characters.first)
    .join()
    .toUpperCase();

/// A round picture [size] pixels wide. [ring] adds the soft white ring used on the green header cards.
class KsAvatar extends StatelessWidget {
  const KsAvatar({super.key, required this.name, this.avatar, this.userId, this.size = 48, this.ring = false});

  final String name;
  final String? avatar;

  /// Needed only for an uploaded photo (it is fetched from /api/users/{userId}/avatar).
  final String? userId;
  final double size;
  final bool ring;

  @override
  Widget build(BuildContext context) {
    final preset = presetNumber(avatar);
    final version = avatar != null && avatar!.startsWith('photo:') ? avatar!.substring(6) : null;
    final Widget inner;
    if (preset != null) {
      inner = AvatarArt(preset, size: size);
    } else if (version != null && userId != null) {
      inner = _AvatarPhoto(userId: userId!, version: version, name: name, size: size);
    } else {
      inner = _Initials(name: name, size: size, background: ring ? Colors.white : KsColors.mint);
    }
    return ExcludeSemantics(
      child: Container(
        width: size,
        height: size,
        decoration: BoxDecoration(
          color: Colors.white,
          shape: BoxShape.circle,
          border: ring ? Border.all(color: const Color(0x55FFFFFF), width: 3) : null,
        ),
        child: ClipOval(child: inner),
      ),
    );
  }
}

class _Initials extends StatelessWidget {
  const _Initials({required this.name, required this.size, this.background = KsColors.mint});

  final String name;
  final double size;

  /// White on the green header cards, mint on white cards (so the circle can be seen).
  final Color background;

  @override
  Widget build(BuildContext context) => Container(
    color: background,
    alignment: Alignment.center,
    child: Text(
      initialsOf(name),
      maxLines: 1,
      style: TextStyle(color: KsColors.green, fontWeight: FontWeight.w800, fontSize: size * 0.36),
    ),
  );
}

class _AvatarPhoto extends StatelessWidget {
  const _AvatarPhoto({required this.userId, required this.version, required this.name, required this.size});

  final String userId;
  final String version;
  final String name;
  final double size;

  @override
  Widget build(BuildContext context) {
    final api = context.read<AppState>().api;
    return FutureBuilder<Uint8List?>(
      future: AvatarPhotos.load(api, userId, version),
      builder: (context, snap) => snap.data == null
          ? _Initials(name: name, size: size) // while loading, or when it cannot be fetched
          : Image.memory(snap.data!, fit: BoxFit.cover, width: size, height: size, gaplessPlayback: true),
    );
  }
}

/// Uploaded photos, kept in memory by person and version (a new photo has a new version, so it is fetched again).
class AvatarPhotos {
  static final Map<String, Future<Uint8List?>> _cache = {};

  static Future<Uint8List?> load(ApiClient api, String userId, String version) => _cache.putIfAbsent(
    '$userId:$version',
    () => api.getBytes('/api/users/$userId/avatar?v=$version'),
  );

  /// Right after my own upload: show the photo at once, without downloading it again.
  static void remember(String userId, String version, Uint8List bytes) =>
      _cache['$userId:$version'] = Future.value(bytes);
}

/// Picture keys of other people, asked for in one call per screen (GET /api/avatars?ids=a,b,c), kept 10 minutes.
class AvatarLookup {
  static const keep = Duration(minutes: 10);
  static final Map<String, (Future<String?>, DateTime)> _known = {};
  static final Map<String, Completer<String?>> _waiting = {};
  static String? _token;

  static Future<String?> keyFor(ApiClient api, String userId) {
    if (_token != api.accessToken) {
      _known.clear(); // another login: what one person may see is not what the next may see
      _token = api.accessToken;
    }
    final hit = _known[userId];
    if (hit != null && DateTime.now().difference(hit.$2) < keep) return hit.$1;
    final waiting = _waiting.putIfAbsent(userId, () => Completer<String?>());
    _known[userId] = (waiting.future, DateTime.now());
    if (_waiting.length == 1) scheduleMicrotask(() => _askNow(api));
    return waiting.future;
  }

  static Future<void> _askNow(ApiClient api) async {
    final batch = Map.of(_waiting);
    _waiting.clear();
    Map<String, dynamic> items = const {};
    try {
      final answer = await api.getMap('/api/avatars', query: {'ids': batch.keys.join(',')});
      items = (answer['items'] as Map?)?.cast<String, dynamic>() ?? const {};
    } catch (_) {
      // offline or refused: initials for now, ask again next time
      for (final id in batch.keys) {
        _known.remove(id);
      }
    }
    for (final entry in batch.entries) {
      entry.value.complete(items[entry.key] as String?);
    }
  }

  /// For tests: start empty.
  static void clear() {
    _known.clear();
    _waiting.clear();
    _token = null;
  }
}

/// Someone else's picture, next to their name on a listing, order or offer card. My own picture comes straight
/// from my login details, so a change shows at once.
class PersonAvatar extends StatelessWidget {
  const PersonAvatar({super.key, required this.userId, required this.name, this.size = 22});

  final String? userId;
  final String name;
  final double size;

  @override
  Widget build(BuildContext context) {
    final s = context.watch<AppState>();
    final id = userId;
    if (id == null || id.isEmpty) return KsAvatar(name: name, size: size);
    if (s.user?.id == id) return KsAvatar(name: name, avatar: s.user?.avatar, userId: id, size: size);
    return FutureBuilder<String?>(
      future: AvatarLookup.keyFor(s.api, id),
      builder: (context, snap) => KsAvatar(name: name, avatar: snap.data, userId: id, size: size),
    );
  }
}
