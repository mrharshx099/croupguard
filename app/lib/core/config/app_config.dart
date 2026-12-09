import 'package:flutter/foundation.dart';

/// Backend URL and build-time configuration.
///
/// Defaults adapt automatically for Web/Chrome (`127.0.0.1`), Android Emulator
/// (`10.0.2.2`), or a custom `--dart-define=BACKEND_BASE_URL=...` value, and can
/// also be overridden at runtime in Settings/Login (for physical phones on LAN).
class AppConfig {
  static const String _envBaseUrl = String.fromEnvironment(
    'BACKEND_BASE_URL',
    defaultValue: '',
  );

  static bool get hasExplicitEnvBackendUrl => _envBaseUrl.trim().isNotEmpty;

  static bool isLocalFallbackUrl(String url) {
    final lower = url.toLowerCase();
    return lower.contains('127.0.0.1') ||
        lower.contains('localhost') ||
        lower.contains('10.0.2.2');
  }

  static String get defaultBackendBaseUrl {
    if (_envBaseUrl.trim().isNotEmpty) {
      return normalizeUrl(_envBaseUrl);
    }
    if (kIsWeb) {
      return 'http://127.0.0.1:8000/api/v1';
    }
    if (defaultTargetPlatform == TargetPlatform.android) {
      return 'http://10.0.2.2:8000/api/v1';
    }
    return 'http://127.0.0.1:8000/api/v1';
  }

  static String normalizeUrl(String raw) {
    final trimmed = raw.trim().replaceAll(RegExp(r'/+$'), '');
    if (trimmed.isEmpty) return defaultBackendBaseUrl;
    if (trimmed.endsWith('/api/v1')) return trimmed;
    return '$trimmed/api/v1';
  }
}
