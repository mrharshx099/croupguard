import 'dart:typed_data';

class DetectedImageType {
  final String mimeType;
  final String extension;

  const DetectedImageType({
    required this.mimeType,
    required this.extension,
  });

  static const png = DetectedImageType(
    mimeType: 'image/png',
    extension: 'png',
  );
  static const jpeg = DetectedImageType(
    mimeType: 'image/jpeg',
    extension: 'jpg',
  );
}

/// Detects PNG or JPEG solely from magic header bytes (ignoring filename/MIME).
/// - PNG signature: `89 50 4E 47`
/// - JPEG signature: `FF D8 FF`
DetectedImageType? detectImageTypeFromBytes(Uint8List bytes) {
  if (bytes.length >= 4 &&
      bytes[0] == 0x89 &&
      bytes[1] == 0x50 &&
      bytes[2] == 0x4E &&
      bytes[3] == 0x47) {
    return DetectedImageType.png;
  }
  if (bytes.length >= 3 &&
      bytes[0] == 0xFF &&
      bytes[1] == 0xD8 &&
      bytes[2] == 0xFF) {
    return DetectedImageType.jpeg;
  }
  return null;
}

/// Ensures the multipart filename carries an extension matching [detected].
String normalizeLeafFilename(String rawName, DetectedImageType detected) {
  final cleaned = rawName.trim().split(RegExp(r'[/\\]')).last;
  final dot = cleaned.lastIndexOf('.');
  var stem = dot > 0 ? cleaned.substring(0, dot) : cleaned;
  stem = stem.replaceAll(RegExp(r'[^a-zA-Z0-9_-]'), '_');
  if (stem.isEmpty || stem == '_') {
    stem = 'leaf';
  }
  return '$stem.${detected.extension}';
}
