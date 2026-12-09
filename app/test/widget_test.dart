import 'dart:async';
import 'dart:convert';
import 'dart:typed_data';

import 'package:cropguard_app/core/utils/date_time_utils.dart';
import 'package:cropguard_app/core/utils/image_type_detector.dart';
import 'package:cropguard_app/core/utils/validators.dart';
import 'package:cropguard_app/l10n/app_localizations.dart';
import 'package:cropguard_app/l10n/localized_risk_text.dart';
import 'package:cropguard_app/main.dart';
import 'package:cropguard_app/models/assessment_model.dart';
import 'package:cropguard_app/models/farm_model.dart';
import 'package:cropguard_app/screens/dashboard_screen.dart';
import 'package:cropguard_app/screens/leaf_photo_screen.dart';
import 'package:cropguard_app/screens/sensor_pairing_screen.dart';
import 'package:cropguard_app/services/api_client.dart';
import 'package:cropguard_app/services/auth_service.dart';
import 'package:cropguard_app/services/cache_service.dart';
import 'package:cropguard_app/services/fcm_service.dart';
import 'package:cropguard_app/services/soil_sensor_source.dart';
import 'package:cropguard_app/services/tts_service.dart';
import 'package:cropguard_app/state/app_state.dart';
import 'package:flutter/material.dart';
import 'package:flutter_localizations/flutter_localizations.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:http/http.dart' as http;
import 'package:http/testing.dart';
import 'package:provider/provider.dart';
import 'package:shared_preferences/shared_preferences.dart';

class FakeAuthRepo implements AuthRepository {
  AuthUser? _user;

  @override
  AuthUser? get currentUser => _user;

  @override
  Stream<AuthUser?> authStateChanges() => const Stream.empty();

  @override
  Future<String> getIdToken({bool forceRefresh = false}) async => 'fake-token';

  @override
  Future<AuthUser> signInWithGoogle() async {
    _user = const AuthUser(
      uid: 'farmer-1',
      email: 'farmer@example.com',
      displayName: 'Test Farmer',
    );
    return _user!;
  }

  @override
  Future<void> signOut() async {
    _user = null;
  }
}

class RecordingTtsService extends TtsService {
  final Set<String> supportedLanguages;
  final List<({String text, String languageCode})> spokenCalls = [];

  RecordingTtsService({this.supportedLanguages = const {'en', 'mr', 'hi'}});

  String? get lastSpokenText =>
      spokenCalls.isEmpty ? null : spokenCalls.last.text;
  String? get lastLanguageCode =>
      spokenCalls.isEmpty ? null : spokenCalls.last.languageCode;

  @override
  Future<TtsSpeakResult> speak(String text, String languageCode) async {
    final locale = TtsService.mapLocale(languageCode);
    if (!supportedLanguages.contains(languageCode)) {
      return TtsSpeakResult(
        status: TtsSpeakStatus.voiceUnavailable,
        requestedLocale: locale,
        availableLocales: supportedLanguages.map(TtsService.mapLocale).toList(),
      );
    }
    spokenCalls.add((text: text, languageCode: languageCode));
    return TtsSpeakResult(
      status: TtsSpeakStatus.spoken,
      requestedLocale: locale,
      availableLocales: supportedLanguages.map(TtsService.mapLocale).toList(),
    );
  }

  @override
  Future<void> stop() async {}
}

class FixedSimulatedSoilSensor implements SoilSensorInterface {
  @override
  String get sourceType => 'simulated';

  @override
  Future<SoilSample> readSoil() async => SoilSample(
        soilMoisturePct: 64.2,
        soilPh: null,
        recordedAt: DateTime.utc(2026, 12, 8, 9, 30),
      );
}

http.Response _jsonResponse(Object data, [int status = 200]) {
  return http.Response.bytes(
    utf8.encode(jsonEncode(data)),
    status,
    headers: {'content-type': 'application/json; charset=utf-8'},
  );
}

MockClient _buildMockHttp({
  required List<String?> capturedLeafIdsOnAssess,
  bool includeScoredResult = true,
}) {
  var currentMoistureSource = 'esp32';
  var currentPhSource = 'manual';
  var currentMoisture = 55.0;
  var currentPh = 6.3;
  final assessments = <Map<String, dynamic>>[
    if (includeScoredResult)
      {
        'assessmentId': 'assess-1',
        'crop': 'cotton',
        'cropStage': 'vegetative',
        'leafImageId': 'leaf-img-1',
        'weatherSnapshot': {
          'source': 'Weather API',
          'status': 'cached',
          'tempC': 29.0,
          'humidityPct': 82.0,
          'rain24hMm': 1.5,
          'forecastRainMm': 4.0,
          'fetchedAt': '2026-12-08T09:00:00Z',
          'cached': true,
          'stale': true,
        },
        'sensorSnapshot': {
          'source': 'manual',
          'soilMoisturePct': 55.0,
          'soilPh': 6.3,
          'recordedAt': '2026-12-08T09:30:00Z',
        },
        'highestLevel': 'medium',
        'createdAt': '2026-12-08T09:31:00Z',
        'results': [
          {
            'rule_id': 'cotton__bacterial_blight',
            'crop': 'cotton',
            'disease_id': 'bacterial_blight',
            'score': 55.0,
            'level': 'medium',
            'data_completeness_pct': 80.0,
            'available_weight': 80.0,
            'total_configured_weight': 100.0,
            'verified_rule': false,
            'source': '',
            'matched': [
              {
                'key': 'air_temp_c',
                'status': 'matched',
                'actual_value': 29.0,
                'unit': '°C',
                'weight': 20.0,
                'param_type': 'numeric',
                'min_value': 24.0,
                'max_value': 33.0,
                'favourable_values': [],
              },
            ],
            'unmatched': [
              {
                'key': 'soil_ph',
                'status': 'unmatched',
                'actual_value': 8.2,
                'unit': 'pH',
                'weight': 10.0,
                'param_type': 'numeric',
                'min_value': 5.8,
                'max_value': 7.4,
                'favourable_values': [],
              },
            ],
            'missing': [
              {
                'key': 'soil_n',
                'status': 'missing',
                'actual_value': null,
                'unit': 'kg/ha',
                'weight': 1.0,
                'param_type': 'numeric',
                'min_value': 180.0,
                'max_value': 400.0,
                'favourable_values': [],
              },
            ],
            'not_configured': [],
            'preventive_actions_localized': [
              {
                'order': 1,
                'en': 'Demo English preventive action',
                'mr': 'डेमो मराठी प्रतिबंधात्मक उपाय',
                'hi': 'डेमो हिंदी रोकथाम उपाय',
                'source': '',
                'verified': false,
              }
            ],
          }
        ],
      },
  ];

  return MockClient((req) async {
    final path = req.url.path;
    if (path.endsWith('/users/me/sync')) {
      return _jsonResponse({'uid': 'farmer-1', 'role': 'farmer'});
    }
    if (path.endsWith('/farms')) {
      return _jsonResponse([
        {
          'farmId': 'farm-1',
          'ownerUid': 'farmer-1',
          'name': 'Plot A',
          'crop': 'cotton',
          'sowingDate': '2026-06-15',
          'district': 'Jalgaon',
          'latitude': 21.01,
          'longitude': 75.56,
          'pairedDeviceId': 'esp32-1',
          'soilNpk': {'n': null, 'p': null, 'k': null},
        }
      ]);
    }
    if (path.endsWith('/readings/manual')) {
      final decoded = jsonDecode(req.body) as Map<String, dynamic>;
      if (decoded['soilMoisturePct'] != null) {
        currentMoistureSource = 'manual';
        currentMoisture = (decoded['soilMoisturePct'] as num).toDouble();
      }
      if (decoded['soilPh'] != null) {
        currentPhSource = 'manual';
        currentPh = (decoded['soilPh'] as num).toDouble();
      }
      return _jsonResponse({
        'readingId': 'r-man-1',
        'farmId': 'farm-1',
        'source': 'manual',
        'recordedAt': '2026-12-08T09:30:00Z',
      }, 201);
    }
    if (path.endsWith('/readings/simulated')) {
      final decoded = jsonDecode(req.body) as Map<String, dynamic>;
      expect(decoded.containsKey('airTempC'), isFalse);
      expect(decoded.containsKey('airHumidityPct'), isFalse);
      expect(decoded.containsKey('soilPh'), isFalse);
      currentMoistureSource = 'simulated';
      currentMoisture = (decoded['soilMoisturePct'] as num).toDouble();
      return _jsonResponse({
        'readingId': 'r-sim-1',
        'farmId': 'farm-1',
        'source': 'simulated',
        'recordedAt': '2026-12-08T09:30:00Z',
      }, 201);
    }
    if (path.endsWith('/readings/latest')) {
      return _jsonResponse({
        'moisture': {
          'value': currentMoisture,
          'source': currentMoistureSource,
          'recordedAt': '2026-12-08T09:30:00Z',
          'ageMinutes': 1.0,
          'status': 'valid',
          'expired': false,
        },
        'ph': {
          'value': currentPh,
          'source': currentPhSource,
          'recordedAt': '2026-12-05T08:00:00Z',
          'ageMinutes': 4410.0,
          'status': 'valid',
          'expired': false,
        },
        'reading': {
          'readingId': 'r-1',
          'source': currentMoistureSource,
          'soilMoisturePct': currentMoisture,
          'soilPh': currentPh,
          'recordedAt': '2026-12-08T09:30:00Z',
        },
        'ageMinutes': 1.0,
        'expired': false,
      });
    }
    if (path.endsWith('/leaf-analyze')) {
      return _jsonResponse({
        'imageId': 'leaf-img-2',
        'accepted': false,
        'predictedLabel': null,
        'confidence': 0.0,
        'modelVersion': 'untrained',
        'reason': 'ml_model_not_trained_yet',
      }, 201);
    }
    if (path.endsWith('/assess')) {
      final decoded = jsonDecode(req.body) as Map<String, dynamic>;
      capturedLeafIdsOnAssess.add(decoded['leafImageId'] as String?);
      final newAssessment = Map<String, dynamic>.from(assessments.first)
        ..['assessmentId'] = 'assess-new'
        ..['leafImageId'] = decoded['leafImageId'];
      assessments.insert(0, newAssessment);
      return _jsonResponse(newAssessment, 201);
    }
    if (path.endsWith('/alerts')) {
      return _jsonResponse([]);
    }
    if (path.endsWith('/assessments')) {
      return _jsonResponse(assessments);
    }
    return _jsonResponse({}, 404);
  });
}

void main() {
  setUp(() {
    SharedPreferences.setMockInitialValues({});
  });

  testWidgets(
      'Dashboard displays weather, simulated soil, leaf attachment, and localized Why-Risk',
      (WidgetTester tester) async {
    final capturedLeafIds = <String?>[];
    final tts = RecordingTtsService();
    final state = AppState(
      authRepo: FakeAuthRepo(),
      apiClient: CropGuardApiClient(
        client: _buildMockHttp(capturedLeafIdsOnAssess: capturedLeafIds),
      ),
      cacheService: CacheService(),
      ttsService: tts,
      simulatedSoilSensor: FixedSimulatedSoilSensor(),
      listenAuth: false,
    );

    await tester.pumpWidget(CropGuardApp(appState: state));
    await tester.pumpAndSettle();

    // Sign in
    await tester.tap(find.text('Sign in with Google'));
    await tester.pumpAndSettle();

    // Dashboard checks (separate Moisture Sensor line & Manual pH line)
    expect(find.text('Local Weather'), findsOneWidget);
    expect(find.text('Cached (Stale)'), findsOneWidget);
    expect(find.textContaining('Temp: 29.0 °C'), findsOneWidget);
    expect(find.textContaining('Source: Weather API'), findsOneWidget);
    expect(find.text('Moisture: 55.0%'), findsOneWidget);
    expect(find.textContaining('Source: Sensor'), findsOneWidget);
    expect(find.text('pH: 6.3'), findsOneWidget);
    expect(find.textContaining('Source: Manual'), findsOneWidget);

    await tester.scrollUntilVisible(
      find.text('Bacterial Blight'),
      200,
      scrollable: find.byType(Scrollable).first,
    );
    await tester.pumpAndSettle();
    expect(find.text('Demo data, not farming advice'), findsWidgets);

    await tester.scrollUntilVisible(
      find.text('Sensor & Soil Entry'),
      -200,
      scrollable: find.byType(Scrollable).first,
    );
    await tester.pumpAndSettle();

    // Simulate moisture-only soil reading (pH remains manual)
    await tester.tap(find.text('Sensor & Soil Entry'));
    await tester.pumpAndSettle();
    expect(find.text('Soil pH (Farmer Entry)'), findsOneWidget);
    expect(find.textContaining('Soil Health Card'), findsOneWidget);
    await tester.tap(find.byType(Switch));
    await tester.pumpAndSettle();
    await tester.scrollUntilVisible(
      find.text('Generate & Send Simulated Moisture Reading'),
      200,
      scrollable: find.byType(Scrollable).first,
    );
    await tester.pumpAndSettle();
    await tester.tap(find.text('Generate & Send Simulated Moisture Reading'));
    await tester.pumpAndSettle();
    expect(find.text('Moisture: 64.2%'), findsOneWidget);
    expect(find.textContaining('Source: Simulated'), findsOneWidget);
    expect(find.text('pH: 6.3'), findsOneWidget);
    expect(find.textContaining('Source: Manual'), findsOneWidget);

    // Attach a leaf photo (via state upload) and run risk check -> leafImageId sent
    await state.uploadLeafPhoto(
      farmId: 'farm-1',
      crop: 'cotton',
      bytes: Uint8List.fromList([0xFF, 0xD8, 0xFF, 0xE0, 0x00, 0x10]),
      filename: 'leaf.jpg',
    );
    await tester.pumpAndSettle();
    expect(find.text('Leaf photo attached (AI: Coming soon)'), findsOneWidget);

    await tester.scrollUntilVisible(
      find.text('Check Disease Risk'),
      200,
      scrollable: find.byType(Scrollable).first,
    );
    await tester.pumpAndSettle();
    await tester.tap(find.text('Check Disease Risk'));
    await tester.pumpAndSettle();
    await tester.tap(find.text('Check Disease Risk').last);
    await tester.pumpAndSettle();
    expect(capturedLeafIds, ['leaf-img-2']);

    // Open Why this risk? screen and verify localized sections + TTS read-aloud
    await tester.scrollUntilVisible(
      find.text('Why this risk?'),
      200,
      scrollable: find.byType(Scrollable).first,
    );
    await tester.pumpAndSettle();
    await tester.tap(find.text('Why this risk?'));
    await tester.pumpAndSettle();

    expect(find.text('Bacterial Blight'), findsOneWidget);
    expect(find.text('Matched Risk Factors (1)'), findsOneWidget);
    await tester.scrollUntilVisible(
      find.text('Missing Inputs (Excluded) (1)'),
      200,
      scrollable: find.byType(Scrollable).last,
    );
    await tester.pumpAndSettle();
    expect(find.text('Unmatched Factors (1)'), findsOneWidget);
    expect(
      find.text('Soil pH is 8.2, outside favourable range (5.8 - 7.4).'),
      findsOneWidget,
    );
    expect(find.text('Missing Inputs (Excluded) (1)'), findsOneWidget);
    await tester.scrollUntilVisible(
      find.text('Demo English preventive action'),
      200,
      scrollable: find.byType(Scrollable).last,
    );
    await tester.pumpAndSettle();
    expect(find.text('Demo English preventive action'), findsOneWidget);

    await tester.scrollUntilVisible(
      find.text('Read Aloud'),
      -200,
      scrollable: find.byType(Scrollable).last,
    );
    await tester.pumpAndSettle();
    await tester.tap(find.text('Read Aloud'));
    await tester.pumpAndSettle();
    expect(tts.lastLanguageCode, 'en');
    expect(tts.lastSpokenText, contains('Bacterial Blight'));

    // Switch language to Marathi dynamically and confirm Why-Risk re-renders in Marathi
    await state.setLanguage('mr');
    await tester.pumpAndSettle();
    await tester.scrollUntilVisible(
      find.text('करपा (जिवाणूजन्य करपा)'),
      -200,
      scrollable: find.byType(Scrollable).last,
    );
    await tester.pumpAndSettle();
    expect(find.text('करपा (जिवाणूजन्य करपा)'), findsOneWidget);
    expect(find.text('डेमो डेटा, शेती सल्ला नाही'), findsOneWidget);
    await tester.scrollUntilVisible(
      find.text('डेमो मराठी प्रतिबंधात्मक उपाय'),
      200,
      scrollable: find.byType(Scrollable).last,
    );
    await tester.pumpAndSettle();
    expect(find.text('डेमो मराठी प्रतिबंधात्मक उपाय'), findsOneWidget);
  });

  testWidgets('History tab, Trend Chart, and standalone About & Privacy screen',
      (WidgetTester tester) async {
    final state = AppState(
      authRepo: FakeAuthRepo(),
      apiClient: CropGuardApiClient(
        client: _buildMockHttp(capturedLeafIdsOnAssess: <String?>[]),
      ),
      cacheService: CacheService(),
      ttsService: RecordingTtsService(),
      listenAuth: false,
    );

    await tester.pumpWidget(CropGuardApp(appState: state));
    await tester.pumpAndSettle();
    await tester.tap(find.text('Sign in with Google'));
    await tester.pumpAndSettle();

    // Open History tab
    await tester.tap(find.text('History'));
    await tester.pumpAndSettle();

    expect(find.text('Leaf photo saved'), findsOneWidget);
    expect(find.textContaining('Cotton • Stage: Vegetative'), findsOneWidget);
    expect(find.text('Bacterial Blight'), findsOneWidget);

    // Tap historical entry to open Why this risk?
    await tester.tap(find.text('Bacterial Blight'));
    await tester.pumpAndSettle();
    expect(find.text('Why this risk?'), findsOneWidget);
    await tester.pageBack();
    await tester.pumpAndSettle();

    // Open Settings -> standalone About & Privacy screen
    await tester.tap(find.text('Settings'));
    await tester.pumpAndSettle();
    await tester.scrollUntilVisible(
      find.text('About & Privacy'),
      200,
      scrollable: find.byType(Scrollable).first,
    );
    await tester.pumpAndSettle();
    await tester.tap(find.text('About & Privacy'));
    await tester.pumpAndSettle();

    expect(find.textContaining('early-warning system'), findsOneWidget);
    expect(find.text('Demo data, not farming advice'), findsOneWidget);
  });

  testWidgets(
      'Voice unavailable in Marathi does not speak and offers Read in English fallback',
      (WidgetTester tester) async {
    final tts = RecordingTtsService(supportedLanguages: {'en'});
    final state = AppState(
      authRepo: FakeAuthRepo(),
      apiClient: CropGuardApiClient(
        client: _buildMockHttp(capturedLeafIdsOnAssess: <String?>[]),
      ),
      cacheService: CacheService(),
      ttsService: tts,
      listenAuth: false,
    );
    await state.setLanguage('mr');

    await tester.pumpWidget(CropGuardApp(appState: state));
    await tester.pumpAndSettle();
    await tester.tap(find.text('Google द्वारे साइन इन करा'));
    await tester.pumpAndSettle();

    await tester.scrollUntilVisible(
      find.text('हा धोका का आहे?'),
      200,
      scrollable: find.byType(Scrollable).first,
    );
    await tester.pumpAndSettle();
    await tester.tap(find.text('हा धोका का आहे?'));
    await tester.pumpAndSettle();

    // Tap Marathi Read Aloud -> no Marathi voice -> must NOT speak
    await tester.tap(find.text('ऐका'));
    await tester.pumpAndSettle();
    expect(tts.spokenCalls, isEmpty);
    expect(
      find.text('या डिव्हाइसवर या भाषेसाठी आवाज उपलब्ध नाही'),
      findsOneWidget,
    );
    expect(find.text('इंग्रजीत ऐका'), findsOneWidget);
    // No hi-IN voice -> approximate Hindi voice button must NOT appear
    expect(find.text('हिंदी आवाजात ऐका (अंदाजे)'), findsNothing);

    // Tap Read in English -> speaks English localized words
    await tester.tap(find.text('इंग्रजीत ऐका'));
    await tester.pumpAndSettle();
    expect(tts.spokenCalls.length, 1);
    expect(tts.lastLanguageCode, 'en');
    expect(tts.lastSpokenText, contains('Bacterial Blight'));
    expect(tts.lastSpokenText, contains('MEDIUM RISK'));
    expect(tts.lastSpokenText, contains('Demo English preventive action'));
  });

  testWidgets(
      'Marathi voice unavailable offers Read with Hindi voice (approximate) when hi-IN exists',
      (WidgetTester tester) async {
    final tts = RecordingTtsService(supportedLanguages: {'en', 'hi'});
    final state = AppState(
      authRepo: FakeAuthRepo(),
      apiClient: CropGuardApiClient(
        client: _buildMockHttp(capturedLeafIdsOnAssess: <String?>[]),
      ),
      cacheService: CacheService(),
      ttsService: tts,
      listenAuth: false,
    );
    await state.setLanguage('mr');

    await tester.pumpWidget(CropGuardApp(appState: state));
    await tester.pumpAndSettle();
    await tester.tap(find.text('Google द्वारे साइन इन करा'));
    await tester.pumpAndSettle();

    await tester.scrollUntilVisible(
      find.text('हा धोका का आहे?'),
      200,
      scrollable: find.byType(Scrollable).first,
    );
    await tester.pumpAndSettle();
    await tester.tap(find.text('हा धोका का आहे?'));
    await tester.pumpAndSettle();

    // Tap Marathi Read Aloud -> no mr-IN voice, but hi-IN exists
    await tester.tap(find.text('ऐका'));
    await tester.pumpAndSettle();
    expect(tts.spokenCalls, isEmpty);
    expect(
      find.text('या डिव्हाइसवर या भाषेसाठी आवाज उपलब्ध नाही'),
      findsOneWidget,
    );
    expect(
      find.text('टीप: मराठी मजकुरासाठी हिंदी आवाज वापरल्यास उच्चार अचूक नसू शकतात.'),
      findsOneWidget,
    );
    expect(find.text('इंग्रजीत ऐका'), findsOneWidget);
    expect(find.text('हिंदी आवाजात ऐका (अंदाजे)'), findsOneWidget);

    // Tap Read with Hindi voice (approximate) -> speaks Marathi text via hi-IN voice
    await tester.tap(find.text('हिंदी आवाजात ऐका (अंदाजे)'));
    await tester.pumpAndSettle();
    expect(tts.spokenCalls.length, 1);
    expect(tts.lastLanguageCode, 'hi');
    expect(tts.lastSpokenText, contains('करपा (जिवाणूजन्य करपा)'));
    expect(tts.lastSpokenText, contains('डेमो मराठी प्रतिबंधात्मक उपाय'));
  });

  test('Input validators enforce pH 0-14 and moisture 0-100', () {
    expect(InputValidators.validatePh('6.5'), isNull);
    expect(InputValidators.validatePh('14.5'), isNotNull);
    expect(InputValidators.validatePh('-1'), isNotNull);
    expect(InputValidators.validateMoisture('55'), isNull);
    expect(InputValidators.validateMoisture('120'), isNotNull);
  });

  test('TtsService maps locales and checks voice availability accurately', () {
    expect(TtsService.mapLocale('en'), 'en-IN');
    expect(TtsService.mapLocale('hi'), 'hi-IN');
    expect(TtsService.mapLocale('mr'), 'mr-IN');

    expect(
      TtsService.findMatchingLocale('mr-IN', ['en-IN', 'en-US', 'hi-IN']),
      isNull,
    );
    expect(
      TtsService.findMatchingLocale('hi-IN', ['en_IN', 'hi_IN']),
      'hi_IN',
    );
    expect(
      TtsService.findMatchingLocale('en-IN', ['en-US', 'fr-FR']),
      'en-US',
    );
  });

  test('LocalizedErrorText translates 415 leaf error and HTTP errors in en/mr/hi',
      () {
    final en = lookupAppLocalizations(const Locale('en'));
    final mr = lookupAppLocalizations(const Locale('mr'));
    final hi = lookupAppLocalizations(const Locale('hi'));

    const err415 = ApiException(415, 'Only JPEG and PNG leaf images are supported.');
    expect(LocalizedErrorText.format(en, err415), 'Please choose a JPEG or PNG photo');
    expect(LocalizedErrorText.format(mr, err415), 'कृपया JPEG किंवा PNG फोटो निवडा');
    expect(LocalizedErrorText.format(hi, err415), 'कृपया JPEG या PNG फोटो चुनें');

    expect(
      LocalizedErrorText.format(en, const ApiException(503, 'Missing key')),
      'Server service is temporarily unavailable.',
    );
    expect(
      LocalizedErrorText.format(mr, const AuthException('sign_in_failed')),
      'Google साइन इन पूर्ण होऊ शकले नाही. कृपया पुन्हा प्रयत्न करा.',
    );
  });

  testWidgets(
      'Dashboard shows independent 24h moisture expiry and 30d pH expiry',
      (WidgetTester tester) async {
    final mockExpired = MockClient((req) async {
      final path = req.url.path;
      if (path.endsWith('/users/me/sync')) {
        return _jsonResponse({'uid': 'farmer-1', 'role': 'farmer'});
      }
      if (path.endsWith('/farms')) {
        return _jsonResponse([
          {
            'farmId': 'farm-1',
            'ownerUid': 'farmer-1',
            'name': 'Plot A',
            'crop': 'cotton',
            'sowingDate': '2026-06-15',
            'district': 'Jalgaon',
            'latitude': 21.01,
            'longitude': 75.56,
            'pairedDeviceId': 'esp32-1',
            'soilNpk': {'n': null, 'p': null, 'k': null},
          }
        ]);
      }
      if (path.endsWith('/readings/latest')) {
        return _jsonResponse({
          'moisture': {
            'value': null,
            'source': 'esp32',
            'recordedAt': '2026-12-06T08:00:00Z',
            'ageMinutes': 1500.0,
            'status': 'expired',
            'expired': true,
          },
          'ph': {
            'value': null,
            'source': 'manual',
            'recordedAt': '2026-11-01T08:00:00Z',
            'ageMinutes': 54000.0,
            'status': 'expired',
            'expired': true,
          },
          'reading': {
            'readingId': 'r-old',
            'source': 'esp32',
            'soilMoisturePct': 58.0,
            'soilPh': null,
            'recordedAt': '2026-12-06T08:00:00Z',
          },
          'ageMinutes': 1500.0,
          'expired': true,
        });
      }
      if (path.endsWith('/alerts')) return _jsonResponse([]);
      if (path.endsWith('/assessments')) return _jsonResponse([]);
      return _jsonResponse({}, 404);
    });

    final state = AppState(
      authRepo: FakeAuthRepo(),
      apiClient: CropGuardApiClient(client: mockExpired),
      cacheService: CacheService(),
      ttsService: RecordingTtsService(),
      listenAuth: false,
    );

    await tester.pumpWidget(CropGuardApp(appState: state));
    await tester.pumpAndSettle();
    await tester.tap(find.text('Sign in with Google'));
    await tester.pumpAndSettle();

    expect(find.text('Moisture expired (>24h)'), findsOneWidget);
    expect(find.text('pH expired (>30d)'), findsOneWidget);
    expect(find.textContaining('Source: Sensor'), findsOneWidget);
    expect(find.textContaining('Source: Manual'), findsOneWidget);
  });

  testWidgets('Farmer can enter Soil pH alone with 0-14 validation',
      (WidgetTester tester) async {
    final sentPayloads = <Map<String, dynamic>>[];
    final mockClient = MockClient((req) async {
      final path = req.url.path;
      if (path.endsWith('/users/me/sync')) {
        return _jsonResponse({'uid': 'farmer-1', 'role': 'farmer'});
      }
      if (path.endsWith('/farms')) {
        return _jsonResponse([
          {
            'farmId': 'farm-1',
            'ownerUid': 'farmer-1',
            'name': 'Plot A',
            'crop': 'cotton',
            'sowingDate': '2026-06-15',
            'district': 'Jalgaon',
            'latitude': 21.01,
            'longitude': 75.56,
            'pairedDeviceId': 'esp32-1',
            'soilNpk': {'n': null, 'p': null, 'k': null},
          }
        ]);
      }
      if (path.endsWith('/readings/manual')) {
        final body = jsonDecode(req.body) as Map<String, dynamic>;
        sentPayloads.add(body);
        return _jsonResponse({
          'readingId': 'r-ph-only',
          'farmId': 'farm-1',
          'source': 'manual',
          'recordedAt': '2026-12-08T10:00:00Z',
        }, 201);
      }
      if (path.endsWith('/readings/latest')) {
        return _jsonResponse({
          'moisture': {'status': 'unavailable', 'expired': false},
          'ph': {
            'value': 6.7,
            'source': 'manual',
            'recordedAt': '2026-12-08T10:00:00Z',
            'ageMinutes': 0.1,
            'status': 'valid',
            'expired': false,
          },
          'reading': null,
        });
      }
      if (path.endsWith('/alerts')) return _jsonResponse([]);
      if (path.endsWith('/assessments')) return _jsonResponse([]);
      return _jsonResponse({}, 404);
    });

    final state = AppState(
      authRepo: FakeAuthRepo(),
      apiClient: CropGuardApiClient(client: mockClient),
      cacheService: CacheService(),
      ttsService: RecordingTtsService(),
      listenAuth: false,
    );

    await tester.pumpWidget(CropGuardApp(appState: state));
    await tester.pumpAndSettle();
    await tester.tap(find.text('Sign in with Google'));
    await tester.pumpAndSettle();

    await tester.tap(find.text('Sensor & Soil Entry'));
    await tester.pumpAndSettle();

    // Invalid pH > 14 rejected by validator
    await tester.enterText(find.byType(TextFormField).first, '15.2');
    await tester.tap(find.text('Save Soil pH'));
    await tester.pumpAndSettle();
    expect(sentPayloads, isEmpty);
    expect(find.textContaining('Soil pH'), findsWidgets);

    // Valid pH saved alone (no soilMoisturePct sent)
    await tester.enterText(find.byType(TextFormField).first, '6.7');
    await tester.tap(find.text('Save Soil pH'));
    await tester.pumpAndSettle();
    expect(sentPayloads.length, 1);
    expect(sentPayloads.first, {'soilPh': 6.7});
  });

  test('detectImageTypeFromBytes identifies PNG/JPEG and fixes multipart upload headers',
      () async {
    final realPng = Uint8List.fromList([
      0x89, 0x50, 0x4E, 0x47, 0x0D, 0x0A, 0x1A, 0x0A, // PNG signature
      0x00, 0x00, 0x00, 0x0D, 0x49, 0x48, 0x44, 0x52, // IHDR chunk
    ]);
    final realJpeg = Uint8List.fromList([
      0xFF, 0xD8, 0xFF, 0xE0, 0x00, 0x10, 0x4A, 0x46, 0x49, 0x46,
    ]);
    final invalidBytes = Uint8List.fromList([0x47, 0x49, 0x46, 0x38, 0x39]);

    final pngType = detectImageTypeFromBytes(realPng);
    expect(pngType, isNotNull);
    expect(pngType!.mimeType, 'image/png');
    expect(normalizeLeafFilename('', pngType), 'leaf.png');
    expect(normalizeLeafFilename('web_blob_upload', pngType), 'web_blob_upload.png');
    expect(normalizeLeafFilename('camera_frame.bin', pngType), 'camera_frame.png');

    final jpgType = detectImageTypeFromBytes(realJpeg);
    expect(jpgType, isNotNull);
    expect(jpgType!.mimeType, 'image/jpeg');
    expect(normalizeLeafFilename('blob_123', jpgType), 'blob_123.jpg');

    expect(detectImageTypeFromBytes(invalidBytes), isNull);

    final capturedParts = <String>[];
    final mockUpload = MockClient((req) async {
      capturedParts.add(latin1.decode(req.bodyBytes));
      return _jsonResponse({
        'imageId': 'leaf-magic-1',
        'accepted': false,
        'predictedLabel': null,
        'confidence': 0.0,
        'modelVersion': 'untrained',
        'reason': 'ml_model_not_trained_yet',
      }, 201);
    });

    final client = CropGuardApiClient(client: mockUpload);

    // PNG bytes with empty extension (simulating Flutter web empty/wrong MIME pick)
    await client.uploadLeafPhoto(
      'http://localhost:8000/api/v1',
      'tok',
      'farm-1',
      crop: 'cotton',
      bytes: realPng,
      filename: 'picked_web_blob',
    );
    expect(capturedParts.last, contains('content-type: image/png'));
    expect(capturedParts.last, contains('filename="picked_web_blob.png"'));

    // JPEG bytes with wrong extension
    await client.uploadLeafPhoto(
      'http://localhost:8000/api/v1',
      'tok',
      'farm-1',
      crop: 'cotton',
      bytes: realJpeg,
      filename: 'image.bin',
    );
    expect(capturedParts.last, contains('content-type: image/jpeg'));
    expect(capturedParts.last, contains('filename="image.jpg"'));

    // Unsupported bytes rejected client-side cleanly
    await expectLater(
      client.uploadLeafPhoto(
        'http://localhost:8000/api/v1',
        'tok',
        'farm-1',
        crop: 'cotton',
        bytes: invalidBytes,
        filename: 'fake.png',
      ),
      throwsA(isA<ApiException>()),
    );
  });

  test('formatIstTimestamp converts UTC and naive UTC strings to IST (+05:30)', () {
    expect(
      formatIstTimestamp('2026-12-09T06:30:00Z'),
      '2026-12-09 12:00 IST',
    );
    expect(
      formatIstTimestamp('2026-12-09T06:30:00+00:00'),
      '2026-12-09 12:00 IST',
    );
    expect(
      formatIstTimestamp('2026-12-09T06:30:00'),
      '2026-12-09 12:00 IST',
    );
    expect(formatIstTimestamp(null), '--');
  });

  testWidgets('Unpaired farm never shows Source: Sensor even if stale esp32 reading exists',
      (WidgetTester tester) async {
    final mockUnpaired = MockClient((req) async {
      final path = req.url.path;
      if (path.endsWith('/users/me/sync')) {
        return _jsonResponse({'uid': 'farmer-1', 'role': 'farmer'});
      }
      if (path.endsWith('/farms')) {
        return _jsonResponse([
          {
            'farmId': 'farm-1',
            'ownerUid': 'farmer-1',
            'name': 'Plot Unpaired',
            'crop': 'onion',
            'sowingDate': '2026-10-15',
            'district': 'Nashik',
            'latitude': 19.99,
            'longitude': 73.79,
            'pairedDeviceId': null,
            'soilNpk': {'n': null, 'p': null, 'k': null},
          }
        ]);
      }
      if (path.endsWith('/readings/latest')) {
        return _jsonResponse({
          'moisture': {
            'value': 62.0,
            'source': 'esp32',
            'recordedAt': '2026-12-09T06:30:00Z',
            'ageMinutes': 1.0,
            'status': 'valid',
            'expired': false,
          },
          'ph': {
            'value': 6.8,
            'source': 'manual',
            'recordedAt': '2026-12-09T06:30:00Z',
            'ageMinutes': 1.0,
            'status': 'valid',
            'expired': false,
          },
          'reading': null,
        });
      }
      if (path.endsWith('/alerts')) return _jsonResponse([]);
      if (path.endsWith('/assessments')) return _jsonResponse([]);
      return _jsonResponse({}, 404);
    });

    final state = AppState(
      authRepo: FakeAuthRepo(),
      apiClient: CropGuardApiClient(client: mockUnpaired),
      cacheService: CacheService(),
      ttsService: RecordingTtsService(),
      listenAuth: false,
    );

    await tester.pumpWidget(CropGuardApp(appState: state));
    await tester.pumpAndSettle();
    await tester.tap(find.text('Sign in with Google'));
    await tester.pumpAndSettle();

    expect(find.textContaining('Source: Sensor'), findsNothing);
    expect(find.text('pH: 6.8'), findsOneWidget);
    expect(find.textContaining('Source: Manual'), findsOneWidget);
    expect(find.textContaining('2026-12-09 12:00 IST'), findsOneWidget);
  });

  test('Farmer app registers initial and refreshed FCM tokens on user sync', () async {
    final syncedPayloads = <Map<String, dynamic>>[];
    final refreshController = StreamController<String>.broadcast();
    addTearDown(refreshController.close);

    final mockSync = MockClient((req) async {
      final path = req.url.path;
      if (path.endsWith('/users/me/sync')) {
        syncedPayloads.add(jsonDecode(req.body) as Map<String, dynamic>);
        return _jsonResponse({'uid': 'farmer-1', 'role': 'farmer'});
      }
      if (path.endsWith('/farms')) return _jsonResponse([]);
      return _jsonResponse({}, 404);
    });

    final fcmRepo = _FakeFcmRepo(
      initialToken: 'fcm-token-initial-123',
      refreshStream: refreshController.stream,
    );

    final state = AppState(
      authRepo: FakeAuthRepo(),
      apiClient: CropGuardApiClient(client: mockSync),
      cacheService: CacheService(),
      ttsService: RecordingTtsService(),
      fcmRepo: fcmRepo,
      listenAuth: false,
    );

    await state.signInWithGoogle();
    expect(syncedPayloads.length, 1);
    expect(syncedPayloads.first['fcmToken'], 'fcm-token-initial-123');

    refreshController.add('fcm-token-refreshed-456');
    await Future<void>.delayed(const Duration(milliseconds: 20));
    expect(syncedPayloads.length, 2);
    expect(syncedPayloads.last['fcmToken'], 'fcm-token-refreshed-456');
  });

  testWidgets('LeafPhotoScreen renders accepted prediction, low confidence, wrong crop, and Coming soon in EN/MR/HI', (tester) async {
    const onionFarm = FarmModel(
      farmId: 'farm-leaf-1',
      ownerUid: 'farmer-1',
      name: 'Nashik Onion',
      crop: 'onion',
      sowingDate: '2026-10-01',
      district: 'Nashik',
      latitude: 19.9975,
      longitude: 73.7898,
      soilNpk: SoilNpkModel(),
    );

    Future<void> pumpLeafWithResult(
      Map<String, dynamic> backendResponse,
      String langCode,
    ) async {
      final mockClient = MockClient((req) async {
        final path = req.url.path;
        if (path.endsWith('/users/me/sync')) return _jsonResponse({'uid': 'farmer-1'});
        if (path.endsWith('/farms')) return _jsonResponse([onionFarm.toJson()]);
        if (path.endsWith('/readings/latest')) return _jsonResponse({'reading': null});
        if (path.endsWith('/alerts')) return _jsonResponse([]);
        if (path.endsWith('/assessments')) return _jsonResponse([]);
        if (path.endsWith('/leaf-analyze')) return _jsonResponse(backendResponse, 201);
        return _jsonResponse({}, 404);
      });

      final state = AppState(
        authRepo: FakeAuthRepo(),
        apiClient: CropGuardApiClient(client: mockClient),
        cacheService: CacheService(),
        ttsService: RecordingTtsService(),
        listenAuth: false,
      );
      await state.setLanguage(langCode);
      await state.uploadLeafPhoto(
        farmId: 'farm-leaf-1',
        crop: 'onion',
        bytes: Uint8List.fromList([0x89, 0x50, 0x4E, 0x47, 0x0D, 0x0A]),
        filename: 'leaf.png',
      );

      await tester.pumpWidget(
        ChangeNotifierProviderFallback(
          state: state,
          child: const LeafPhotoScreen(farm: onionFarm),
        ),
      );
      await tester.pumpAndSettle();
    }

    // 1. Model unavailable -> Coming soon in EN
    await pumpLeafWithResult({
      'imageId': 'img-untrained',
      'accepted': false,
      'predictedLabel': null,
      'confidence': 0.0,
      'modelVersion': 'untrained',
      'reason': 'ml_model_not_trained_yet',
    }, 'en');
    expect(find.text('Coming soon'), findsOneWidget);
    expect(find.textContaining('AI leaf analysis: Coming soon'), findsOneWidget);
    expect(find.text('Diseases Not Supported by Leaf AI'), findsOneWidget);
    expect(find.textContaining('Purple Blotch and Stemphylium Blight'), findsOneWidget);

    // 2. Accepted prediction in EN, MR, HI
    final acceptedResp = {
      'imageId': 'img-ok',
      'accepted': true,
      'predictedLabel': 'purple_blotch',
      'predictedCrop': 'onion',
      'confidence': 0.91,
      'modelVersion': 'mobilenet_v3_large_v1',
      'reason': null,
      'note': 'Suggestion only',
    };
    await pumpLeafWithResult(acceptedResp, 'en');
    expect(find.text('Coming soon'), findsNothing);
    expect(find.text('Experimental'), findsOneWidget);
    expect(find.textContaining('Experimental, not a confirmed diagnosis'), findsOneWidget);
    expect(find.text('Purple Blotch'), findsOneWidget);
    expect(find.text('Confidence: 91%'), findsOneWidget);
    expect(find.text('Detected crop: Onion'), findsOneWidget);

    await pumpLeafWithResult(acceptedResp, 'mr');
    expect(find.text('प्रायोगिक (Experimental)'), findsOneWidget);
    expect(find.textContaining('प्रायोगिक, पक्के निदान नाही'), findsOneWidget);
    expect(find.text('जांभळा करपा'), findsOneWidget);
    expect(find.text('विश्वासार्हता: 91%'), findsOneWidget);

    await pumpLeafWithResult(acceptedResp, 'hi');
    expect(find.text('प्रायोगिक (Experimental)'), findsOneWidget);
    expect(find.textContaining('प्रायोगिक, पक्का निदान नहीं'), findsOneWidget);
    expect(find.text('बैंगनी धब्बा'), findsOneWidget);
    expect(find.text('विश्वास: 91%'), findsOneWidget);

    // 3. Low confidence in EN, MR, HI
    final lowConfResp = {
      'imageId': 'img-low',
      'accepted': false,
      'status': 'unsure',
      'predictedLabel': null,
      'predictedCrop': 'onion',
      'confidence': 0.42,
      'modelVersion': 'mobilenet_v3_large_v1',
      'reason': 'low_confidence',
    };
    await pumpLeafWithResult(lowConfResp, 'en');
    expect(find.text('Unsure'), findsOneWidget);
    expect(find.text('Photo unclear — could not classify'), findsOneWidget);
    expect(find.textContaining('42%'), findsOneWidget);

    await pumpLeafWithResult(lowConfResp, 'mr');
    expect(find.text('अनिश्चित (Unsure)'), findsOneWidget);
    expect(find.text('फोटो अस्पष्ट — ओळखता आले नाही'), findsOneWidget);

    await pumpLeafWithResult(lowConfResp, 'hi');
    expect(find.text('अनिश्चित (Unsure)'), findsOneWidget);
    expect(find.text('फोटो अस्पष्ट — पहचान नहीं हो सकी'), findsOneWidget);

    // 4. Healthy-only crop (Onion) unsupported disease guard -> Unsure in EN, MR, HI
    final onionUnsureResp = {
      'imageId': 'img-onion-unsure',
      'accepted': false,
      'status': 'unsure',
      'predictedLabel': null,
      'predictedCrop': 'onion',
      'confidence': 1.0,
      'modelVersion': 'mobilenet_v3_large_v1',
      'reason': 'unsupported_crop_diseases',
    };
    await pumpLeafWithResult(onionUnsureResp, 'en');
    expect(find.text('Unsure'), findsOneWidget);
    expect(find.text('Unsure — unsupported crop diseases'), findsOneWidget);
    expect(find.textContaining('cannot screen diseases for this crop yet'), findsOneWidget);

    await pumpLeafWithResult(onionUnsureResp, 'mr');
    expect(find.text('अनिश्चित (Unsure)'), findsOneWidget);
    expect(find.text('अनिश्चित — या पिकाचे रोग समर्थित नाहीत'), findsOneWidget);

    await pumpLeafWithResult(onionUnsureResp, 'hi');
    expect(find.text('अनिश्चित (Unsure)'), findsOneWidget);
    expect(find.text('अनिश्चित — इस फसल के रोग समर्थित नहीं हैं'), findsOneWidget);

    // 4. Wrong crop in EN, MR, HI
    final wrongCropResp = {
      'imageId': 'img-wrong',
      'accepted': false,
      'predictedLabel': null,
      'predictedCrop': 'cotton',
      'confidence': 0.88,
      'modelVersion': 'mobilenet_v3_large_v1',
      'reason': 'wrong_crop',
    };
    await pumpLeafWithResult(wrongCropResp, 'en');
    expect(find.text('Wrong crop detected'), findsOneWidget);
    expect(find.textContaining('Cotton'), findsOneWidget);

    await pumpLeafWithResult(wrongCropResp, 'mr');
    expect(find.text('चुकीचे पीक आढळले'), findsOneWidget);
    expect(find.textContaining('कापूस'), findsOneWidget);

    await pumpLeafWithResult(wrongCropResp, 'hi');
    expect(find.text('गलत फसल की पहचान'), findsOneWidget);
    expect(find.textContaining('कपास'), findsOneWidget);
  });

  testWidgets('SensorPairingScreen shows No sensor connected until real device is paired', (tester) async {
    const unpairedFarm = FarmModel(
      farmId: 'farm-unpaired',
      ownerUid: 'farmer-1',
      name: 'Unpaired Farm',
      crop: 'onion',
      sowingDate: '2026-10-01',
      district: 'Pune',
      latitude: 18.52,
      longitude: 73.85,
      soilNpk: SoilNpkModel(),
      pairedDeviceId: null,
    );

    final state = AppState(
      authRepo: FakeAuthRepo(),
      apiClient: CropGuardApiClient(client: MockClient((_) async => _jsonResponse({}))),
      cacheService: CacheService(),
      ttsService: RecordingTtsService(),
      listenAuth: false,
    );

    await tester.pumpWidget(
      ChangeNotifierProviderFallback(
        state: state,
        child: const SensorPairingScreen(farm: unpairedFarm),
      ),
    );
    await tester.pumpAndSettle();

    expect(find.text('No sensor connected'), findsOneWidget);
  });

  testWidgets('Dashboard shows localized unavailable placeholder when rain24hMm is null (en/mr/hi)', (tester) async {
    const farm = FarmModel(
      farmId: 'farm-rain-null',
      ownerUid: 'farmer-1',
      name: 'Akola Cotton',
      crop: 'cotton',
      sowingDate: '2026-06-15',
      district: 'Akola',
      latitude: 20.70,
      longitude: 77.00,
      soilNpk: SoilNpkModel(),
    );
    final assessmentWithNullRain = AssessmentModel.fromJson({
      'assessmentId': 'assess-rain-null',
      'crop': 'cotton',
      'cropStage': 'vegetative',
      'createdAt': '2026-12-09T12:00:00Z',
      'weatherSnapshot': {
        'source': 'Weather API',
        'status': 'live',
        'tempC': 29.0,
        'humidityPct': 85.0,
        'rain24hMm': null,
        'fetchedAt': '2026-12-09T12:00:00Z',
        'cached': false,
        'stale': false,
      },
      'sensorSnapshot': {'status': 'unavailable'},
      'results': [],
    });

    final mockClient = MockClient((req) async {
      final path = req.url.path;
      if (path.endsWith('/users/me/sync')) return _jsonResponse({'uid': 'farmer-1'});
      if (path.endsWith('/farms')) return _jsonResponse([farm.toJson()]);
      if (path.endsWith('/readings/latest')) return _jsonResponse({'reading': null});
      if (path.endsWith('/alerts')) return _jsonResponse([]);
      if (path.endsWith('/assessments')) {
        return _jsonResponse([assessmentWithNullRain.toJson()]);
      }
      return _jsonResponse({}, 404);
    });

    final state = AppState(
      authRepo: FakeAuthRepo(),
      apiClient: CropGuardApiClient(client: mockClient),
      cacheService: CacheService(),
      ttsService: RecordingTtsService(),
      listenAuth: false,
    );
    await state.signInWithGoogle();

    Future<void> verifyLocale(String code, String expectedSub) async {
      await state.setLanguage(code);
      await tester.pumpWidget(
        ChangeNotifierProviderFallback(
          state: state,
          child: const Scaffold(body: DashboardScreen()),
        ),
      );
      await tester.pumpAndSettle();
      expect(find.textContaining('0 mm'), findsNothing);
      expect(find.textContaining(expectedSub), findsOneWidget);
    }

    await verifyLocale('en', 'Rain: unavailable');
    await verifyLocale('mr', 'पाऊस: उपलब्ध नाही');
    await verifyLocale('hi', 'वर्षा: उपलब्ध नहीं');
  });
}

class ChangeNotifierProviderFallback extends StatelessWidget {
  final AppState state;
  final Widget child;

  const ChangeNotifierProviderFallback({
    super.key,
    required this.state,
    required this.child,
  });

  @override
  Widget build(BuildContext context) {
    return ChangeNotifierProvider<AppState>.value(
      value: state,
      child: MaterialApp(
        locale: state.locale,
        supportedLocales: const [Locale('en'), Locale('mr'), Locale('hi')],
        localizationsDelegates: const [
          AppLocalizations.delegate,
          GlobalMaterialLocalizations.delegate,
          GlobalWidgetsLocalizations.delegate,
          GlobalCupertinoLocalizations.delegate,
        ],
        home: child,
      ),
    );
  }
}

class _FakeFcmRepo implements FcmTokenRepository {
  final String? initialToken;
  final Stream<String> refreshStream;

  _FakeFcmRepo({this.initialToken, required this.refreshStream});

  @override
  Future<String?> requestPermissionAndGetToken() async => initialToken;

  @override
  Stream<String> onTokenRefresh() => refreshStream;
}
