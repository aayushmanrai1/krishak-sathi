import 'dart:convert';
import 'dart:typed_data';

import 'package:image/image.dart' as img;
import 'package:image_picker/image_picker.dart';

import 'photo_pick.dart' show PhotoError;

/// Profile photos (Proposed, 4 Dec 2026): a square JPEG of at most [avatarSide] pixels, so one photo is usually
/// 20-40 KB and the free 512 MB database is not filled up. The backend refuses more than 60 000 bytes
/// (1_backend_server/app/avatar_rules.py, MAX_AVATAR_BYTES).
const avatarSide = 400;
const maxAvatarBytes = 55 * 1000; // keep a margin under the backend's 60 000

/// Pick a photo (camera or gallery) and make it a small square JPEG. Returns (base64 text, the JPEG bytes),
/// or null when cancelled. Throws [PhotoError] when the picture cannot be read.
Future<(String, Uint8List)?> pickAvatarPhoto(ImageSource source) async {
  final picked = await ImagePicker().pickImage(
    source: source,
    maxWidth: 1200,
    maxHeight: 1200,
    imageQuality: 85,
    preferredCameraDevice: CameraDevice.front,
  );
  if (picked == null) return null;
  final jpeg = squareAvatarJpeg(await picked.readAsBytes());
  return (base64Encode(jpeg), jpeg);
}

/// Cut the middle square out of any common picture, scale it to [avatarSide] and encode it as JPEG until it fits
/// [maxAvatarBytes].
Uint8List squareAvatarJpeg(Uint8List bytes) {
  final decoded = img.decodeImage(bytes);
  if (decoded == null) throw PhotoError();
  final side = decoded.width < decoded.height ? decoded.width : decoded.height;
  final square = img.copyCrop(
    decoded,
    x: (decoded.width - side) ~/ 2,
    y: (decoded.height - side) ~/ 2,
    width: side,
    height: side,
  );
  var target = side > avatarSide ? avatarSide : side;
  for (var round = 0; round < 4; round++) {
    final small = target == side ? square : img.copyResize(square, width: target, height: target);
    for (final quality in [80, 68, 56]) {
      final jpeg = img.encodeJpg(small, quality: quality);
      if (jpeg.length <= maxAvatarBytes) return Uint8List.fromList(jpeg);
    }
    target = (target * 0.75).round();
  }
  throw PhotoError();
}
