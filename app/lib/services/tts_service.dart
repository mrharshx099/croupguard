import 'package:flutter_tts/flutter_tts.dart';

class TtsService {
  final FlutterTts _tts = FlutterTts();

  String _mapLocale(String languageCode) {
    switch (languageCode) {
      case 'mr':
        return 'mr-IN';
      case 'hi':
        return 'hi-IN';
      default:
        return 'en-IN';
    }
  }

  Future<void> speak(String text, String languageCode) async {
    await _tts.stop();
    await _tts.setLanguage(_mapLocale(languageCode));
    await _tts.setSpeechRate(0.45);
    await _tts.speak(text);
  }

  Future<void> stop() async {
    await _tts.stop();
  }
}
