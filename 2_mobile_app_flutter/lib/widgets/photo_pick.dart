import 'dart:convert';
import 'dart:typed_data';

import 'package:image/image.dart' as img;
import 'package:image_picker/image_picker.dart';

/// Pick a photo (camera or gallery) and shrink it to a JPEG the backend accepts (max 250 KB),
/// Returns base64 text, or null when cancelled.
/// Throws [PhotoError] when the picture cannot be read.
class PhotoError implements Exception {}

const maxPhotoBytes = 240 * 1000; // backend limit is 250 000 bytes; keep a margin

Future<String?> pickPhotoBase64(ImageSource source) async {
  final picked = await ImagePicker().pickImage(source: source, maxWidth: 1600, maxHeight: 1600, imageQuality: 85);
  if (picked == null) return null;
  return shrinkToJpegBase64(await picked.readAsBytes());
}

/// Decode any common picture, scale it down and re-encode as JPEG until it fits [maxPhotoBytes].
String shrinkToJpegBase64(Uint8List bytes) {
  final decoded = img.decodeImage(bytes);
  if (decoded == null) throw PhotoError();
  var image = decoded;
  var side = 1280;
  for (var round = 0; round < 6; round++) {
    if (image.width > side || image.height > side) {
      image = img.copyResize(
        decoded,
        width: decoded.width >= decoded.height ? side : null,
        height: decoded.height > decoded.width ? side : null,
      );
    }
    for (final quality in [82, 70, 58]) {
      final jpeg = img.encodeJpg(image, quality: quality);
      if (jpeg.length <= maxPhotoBytes) return base64Encode(jpeg);
    }
    side = (side * 0.75).round();
  }
  throw PhotoError();
}
