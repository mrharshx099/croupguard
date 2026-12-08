import 'package:flutter_tts/flutter_tts.dart';

enum TtsSpeakStatus { spoken, voiceUnavailable, error }

class TtsSpeakResult {
  final TtsSpeakStatus status;
  final String requestedLocale;
  final List<String> availableLocales;
  final String? errorMessage;

  const TtsSpeakResult({
    required this.status,
    required this.requestedLocale,
    this.availableLocales = const [],
    this.errorMessage,
  });
}

class TtsService {
  final FlutterTts _tts;

  TtsService({FlutterTts? tts}) : _tts = tts ?? FlutterTts();

  static String mapLocale(String languageCode) {
    switch (languageCode.toLowerCase()) {
      case 'mr':
        return 'mr-IN';
      case 'hi':
        return 'hi-IN';
      default:
        return 'en-IN';
    }
  }

  /// Match exact locale (e.g. `mr-IN`) or same primary language (e.g. `mr`).
  static String? findMatchingLocale(
    String targetLocale,
    Iterable<String> availableLocales,
  ) {
    final normalizedTarget = targetLocale.trim().replaceAll('_', '-').toLowerCase();
    final targetLang = normalizedTarget.split('-').first;

    String? langPrefixMatch;
    for (final raw in availableLocales) {
      final candidate = raw.trim();
      if (candidate.isEmpty) continue;
      final normalized = candidate.replaceAll('_', '-').toLowerCase();
      if (normalized == normalizedTarget) {
        return candidate;
      }
      if (langPrefixMatch == null && normalized.split('-').first == targetLang) {
        langPrefixMatch = candidate;
      }
    }
    return langPrefixMatch;
  }

  Future<List<String>> getAvailableLocales() async {
    final locales = <String>{};

    Future<void> collectFromVoices() async {
      try {
        final rawVoices = await _tts.getVoices;
        if (rawVoices is List) {
          for (final item in rawVoices) {
            if (item is Map) {
              final loc = item['locale']?.toString() ?? '';
              if (loc.trim().isNotEmpty) {
                locales.add(loc.trim());
              }
            }
          }
        }
      } catch (_) {}
    }

    await collectFromVoices();
    if (locales.isEmpty) {
      // Browser SpeechSynthesis may populate voices asynchronously after first query.
      await Future<void>.delayed(const Duration(milliseconds: 150));
      await collectFromVoices();
    }

    if (locales.isEmpty) {
      try {
        final rawLangs = await _tts.getLanguages;
        if (rawLangs is List) {
          for (final lang in rawLangs) {
            final str = lang?.toString().trim() ?? '';
            if (str.isNotEmpty) {
              locales.add(str);
            }
          }
        }
      } catch (_) {}
    }

    return locales.toList()..sort();
  }

  Future<TtsSpeakResult> speak(String text, String languageCode) async {
    final targetLocale = mapLocale(languageCode);
    try {
      await _tts.stop();
      final available = await getAvailableLocales();
      final matched = findMatchingLocale(targetLocale, available);
      if (matched == null) {
        return TtsSpeakResult(
          status: TtsSpeakStatus.voiceUnavailable,
          requestedLocale: targetLocale,
          availableLocales: available,
        );
      }

      await _tts.setLanguage(matched);
      await _tts.setSpeechRate(0.45);
      await _tts.speak(text);
      return TtsSpeakResult(
        status: TtsSpeakStatus.spoken,
        requestedLocale: matched,
        availableLocales: available,
      );
    } catch (e) {
      return TtsSpeakResult(
        status: TtsSpeakStatus.error,
        requestedLocale: targetLocale,
        errorMessage: e.toString(),
      );
    }
  }

  Future<void> stop() async {
    await _tts.stop();
  }
}
