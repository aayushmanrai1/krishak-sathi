import 'dart:typed_data';

import 'package:flutter/material.dart';
import 'package:image_picker/image_picker.dart';
import 'package:provider/provider.dart';

import '../../api/models.dart';
import '../../state/app_state.dart';
import '../../theme.dart';
import '../../widgets/avatar.dart';
import '../../widgets/avatar_art.dart';
import '../../widgets/avatar_pick.dart';
import '../../widgets/ui.dart';

/// "Profile picture" on the Profile screen (Proposed, 4 Dec 2026): one of four ready-made pictures, my own photo
/// (camera or gallery, made a 400 px square first), or remove it (initials again). Backend: app/routers/avatars.py.
class ProfilePictureCard extends StatefulWidget {
  const ProfilePictureCard({super.key});

  /// For screen tests: stands in for the camera/gallery (returns base64 text and the JPEG bytes, or null).
  static Future<(String, Uint8List)?> Function(ImageSource source) pick = pickAvatarPhoto;

  @override
  State<ProfilePictureCard> createState() => _ProfilePictureCardState();
}

class _ProfilePictureCardState extends State<ProfilePictureCard> {
  bool _busy = false;

  Future<void> _save(Future<Object?> Function() call, String done, {Uint8List? photo}) async {
    final s = context.read<AppState>();
    setState(() => _busy = true);
    try {
      final answer = await call();
      final user = User.fromJson((answer as Map).cast<String, dynamic>());
      final avatar = user.avatar;
      if (photo != null && avatar != null && avatar.startsWith('photo:')) {
        AvatarPhotos.remember(user.id, avatar.substring(6), photo); // show it at once, no second download
      }
      s.updateUser(user);
      if (mounted) showDone(context, s.t(done));
    } catch (e) {
      if (mounted) showFailed(context, e);
    } finally {
      if (mounted) setState(() => _busy = false);
    }
  }

  Future<void> _upload() async {
    final s = context.read<AppState>();
    final source = await showModalBottomSheet<ImageSource>(
      context: context,
      showDragHandle: true,
      builder: (c) => SafeArea(
        child: Column(
          mainAxisSize: MainAxisSize.min,
          children: [
            ListTile(
              leading: const Icon(Icons.photo_library_outlined),
              title: Text(s.t('av_gallery')),
              onTap: () => Navigator.pop(c, ImageSource.gallery),
            ),
            ListTile(
              leading: const Icon(Icons.photo_camera_outlined),
              title: Text(s.t('av_camera')),
              onTap: () => Navigator.pop(c, ImageSource.camera),
            ),
            Padding(
              padding: const EdgeInsets.fromLTRB(16, 4, 16, 16),
              child: Text(s.t('av_camera_note'), style: const TextStyle(color: KsColors.muted, fontSize: 13)),
            ),
          ],
        ),
      ),
    );
    if (source == null || !mounted) return;
    (String, Uint8List)? picked;
    try {
      picked = await ProfilePictureCard.pick(source);
    } catch (_) {
      if (mounted) showDone(context, s.t('photo_bad'));
      return;
    }
    if (picked == null || !mounted) return;
    final (encoded, bytes) = picked;
    await _save(() => s.api.put('/api/me/avatar/photo', {'image_b64': encoded}), 'av_saved', photo: bytes);
  }

  @override
  Widget build(BuildContext context) {
    final s = context.watch<AppState>();
    final user = s.user!;
    final chosen = presetNumber(user.avatar);
    return KsCard(
      children: [
        Row(
          children: [
            KsAvatar(name: user.fullName, avatar: user.avatar, userId: user.id, size: 64),
            const SizedBox(width: 14),
            Expanded(
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  Text(
                    s.t('av_title'),
                    style: const TextStyle(fontWeight: FontWeight.w700, fontSize: 16, color: KsColors.ink),
                  ),
                  if (user.avatar == null)
                    Text(s.t('av_none'), style: const TextStyle(color: KsColors.muted, fontSize: 13)),
                ],
              ),
            ),
          ],
        ),
        const SizedBox(height: 8),
        Text(s.t('av_help'), style: const TextStyle(color: KsColors.muted, fontSize: 13)),
        const SizedBox(height: 12),
        Wrap(
          spacing: 12,
          runSpacing: 12,
          children: [
            for (final n in avatarPresets)
              _PresetChoice(
                number: n,
                label: s.t('av_preset_$n'),
                selected: chosen == n,
                onTap: _busy || chosen == n
                    ? null
                    : () => _save(() => s.api.put('/api/me/avatar/preset', {'preset': n}), 'av_saved'),
              ),
          ],
        ),
        const SizedBox(height: 12),
        Wrap(
          spacing: 8,
          runSpacing: 8,
          children: [
            OutlinedButton.icon(
              icon: const Icon(Icons.add_a_photo_outlined),
              label: Text(s.t('av_upload')),
              onPressed: _busy ? null : _upload,
            ),
            if (user.avatar != null)
              TextButton.icon(
                style: TextButton.styleFrom(foregroundColor: KsColors.red),
                icon: const Icon(Icons.delete_outline_rounded),
                label: Text(s.t('av_remove')),
                onPressed: _busy ? null : () => _save(() => s.api.delete('/api/me/avatar'), 'av_removed'),
              ),
          ],
        ),
      ],
    );
  }
}

/// One ready-made picture to tap; the chosen one has a green ring and a tick.
class _PresetChoice extends StatelessWidget {
  const _PresetChoice({required this.number, required this.label, required this.selected, this.onTap});

  final int number;
  final String label;
  final bool selected;
  final VoidCallback? onTap;

  @override
  Widget build(BuildContext context) => Semantics(
    button: true,
    selected: selected,
    label: label,
    child: Tooltip(
      message: label,
      child: InkWell(
        key: ValueKey('avatar_preset_$number'),
        customBorder: const CircleBorder(),
        onTap: onTap,
        child: Stack(
          clipBehavior: Clip.none,
          children: [
            Container(
              padding: const EdgeInsets.all(3),
              decoration: BoxDecoration(
                shape: BoxShape.circle,
                border: Border.all(color: selected ? KsColors.green : KsColors.line, width: selected ? 3 : 1.5),
              ),
              child: AvatarArt(number, size: 56),
            ),
            if (selected)
              const Positioned(
                right: -2,
                bottom: -2,
                child: CircleAvatar(
                  radius: 11,
                  backgroundColor: KsColors.green,
                  child: Icon(Icons.check_rounded, size: 15, color: Colors.white),
                ),
              ),
          ],
        ),
      ),
    ),
  );
}

