import 'dart:convert';

import 'package:cropguard_app/core/utils/validators.dart';
import 'package:cropguard_app/main.dart';
import 'package:cropguard_app/services/api_client.dart';
import 'package:cropguard_app/services/auth_service.dart';
import 'package:cropguard_app/services/cache_service.dart';
import 'package:cropguard_app/services/soil_sensor_source.dart';
import 'package:cropguard_app/services/tts_service.dart';
import 'package:cropguard_app/state/app_state.dart';
import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:http/http.dart' as http;
import 'package:http/testing.dart';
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

class NoOpTtsService extends TtsService {
  @override
  Future<void> speak(String text, String languageCode) async {}

  @override
  Future<void> stop() async {}
}

class FixedSimulatedSoilSensor implements SoilSensorInterface {
  @override
  String get sourceType => 'simulated';

  @override
  Future<SoilSample> readSoil() async => SoilSample(
        soilMoisturePct: 64.2,
        soilPh: 6.5,
        recordedAt: DateTime.utc(2026, 12, 8, 9, 30),
      );
}

void main() {
  setUp(() {
    SharedPreferences.setMockInitialValues({});
  });

  testWidgets(
      'Dashboard shows Weather API (cached), Simulated soil source, and Why this risk',
      (WidgetTester tester) async {
    var currentSource = 'manual';
    var currentMoisture = 55.0;
    var currentPh = 6.3;

    final mockHttp = MockClient((req) async {
      final path = req.url.path;
      if (path.endsWith('/users/me/sync')) {
        return http.Response(jsonEncode({'uid': 'farmer-1', 'role': 'farmer'}), 200);
      }
      if (path.endsWith('/farms')) {
        return http.Response(
          jsonEncode([
            {
              'farmId': 'farm-1',
              'ownerUid': 'farmer-1',
              'name': 'Plot A',
              'crop': 'cotton',
              'sowingDate': '2026-06-15',
              'district': 'Jalgaon',
              'latitude': 21.01,
              'longitude': 75.56,
              'soilNpk': {'n': null, 'p': null, 'k': null},
            }
          ]),
          200,
        );
      }
      if (path.endsWith('/readings/simulated')) {
        final decoded = jsonDecode(req.body) as Map<String, dynamic>;
        expect(decoded.containsKey('airTempC'), isFalse);
        expect(decoded.containsKey('airHumidityPct'), isFalse);
        currentSource = 'simulated';
        currentMoisture = (decoded['soilMoisturePct'] as num).toDouble();
        currentPh = (decoded['soilPh'] as num).toDouble();
        return http.Response(
          jsonEncode({
            'readingId': 'r-sim-1',
            'farmId': 'farm-1',
            'source': 'simulated',
            'recordedAt': '2026-12-08T09:30:00Z',
          }),
          201,
        );
      }
      if (path.endsWith('/readings/latest')) {
        return http.Response(
          jsonEncode({
            'reading': {
              'readingId': 'r-1',
              'source': currentSource,
              'soilMoisturePct': currentMoisture,
              'soilPh': currentPh,
              'recordedAt': '2026-12-08T09:30:00Z',
            },
            'ageMinutes': 1.0,
          }),
          200,
        );
      }
      if (path.endsWith('/alerts')) {
        return http.Response(jsonEncode([]), 200);
      }
      if (path.endsWith('/assessments')) {
        return http.Response(
          jsonEncode([
            {
              'assessmentId': 'assess-1',
              'crop': 'cotton',
              'cropStage': 'vegetative',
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
                'source': currentSource,
                'soilMoisturePct': currentMoisture,
                'soilPh': currentPh,
                'recordedAt': '2026-12-08T09:30:00Z',
              },
              'highestLevel': 'insufficient_data',
              'createdAt': '2026-12-08T09:31:00Z',
              'results': [
                {
                  'rule_id': 'cotton__bacterial_blight',
                  'crop': 'cotton',
                  'disease_id': 'bacterial_blight',
                  'disease_name': 'Bacterial Blight',
                  'score': null,
                  'level': 'insufficient_data',
                  'data_completeness_pct': 0.0,
                  'available_weight': 0.0,
                  'total_configured_weight': 0.0,
                  'verified_rule': false,
                  'source': '',
                  'summary_reason':
                      'No configured rules exist for Bacterial Blight yet.',
                  'matched': [],
                  'unmatched': [],
                  'missing': [],
                  'not_configured': [
                    {
                      'key': 'air_temp_c',
                      'label': 'Air Temperature',
                      'status': 'not_configured',
                      'actual_value': 29.0,
                      'unit': '°C',
                      'weight': null,
                      'expected': 'not configured',
                      'reason':
                          'Air Temperature rule is not configured yet (favourable range or weight missing).',
                    }
                  ],
                  'preventive_actions': [],
                }
              ],
            }
          ]),
          200,
        );
      }
      return http.Response(jsonEncode({}), 404);
    });

    final state = AppState(
      authRepo: FakeAuthRepo(),
      apiClient: CropGuardApiClient(client: mockHttp),
      cacheService: CacheService(),
      ttsService: NoOpTtsService(),
      simulatedSoilSensor: FixedSimulatedSoilSensor(),
      listenAuth: false,
    );

    await tester.pumpWidget(CropGuardApp(appState: state));
    await tester.pumpAndSettle();

    // Switch language to Marathi and back to English
    expect(find.text('Sign in with Google'), findsOneWidget);
    await tester.tap(find.text('मराठी'));
    await tester.pumpAndSettle();
    expect(find.text('Google द्वारे साइन इन करा'), findsOneWidget);

    await tester.tap(find.text('English'));
    await tester.pumpAndSettle();

    // Sign in and verify Weather API card (with Cached (Stale)) and Soil source label
    await tester.tap(find.text('Sign in with Google'));
    await tester.pumpAndSettle();

    expect(find.text('Local Weather'), findsOneWidget);
    expect(find.text('Cached (Stale)'), findsOneWidget);
    expect(find.textContaining('Temp: 29.0 °C'), findsOneWidget);
    expect(find.textContaining('Source: Weather API'), findsOneWidget);
    expect(find.textContaining('Source: Manual'), findsOneWidget);

    await tester.scrollUntilVisible(find.text('NOT ENOUGH DATA'), 200);
    await tester.pumpAndSettle();
    expect(find.text('Demo data, not farming advice'), findsWidgets);
    expect(find.text('NOT ENOUGH DATA'), findsOneWidget);
    expect(find.text('Rules not configured yet'), findsOneWidget);
    expect(find.textContaining('LOW RISK'), findsNothing);

    // Scroll back up to tap Sensor & Soil Entry
    await tester.scrollUntilVisible(find.text('Sensor & Soil Entry'), -200);
    await tester.pumpAndSettle();
    await tester.tap(find.text('Sensor & Soil Entry'));
    await tester.pumpAndSettle();
    await tester.tap(find.byType(Switch));
    await tester.pumpAndSettle();
    await tester.tap(find.text('Generate & Send Simulated Soil Reading'));
    await tester.pumpAndSettle();

    expect(find.textContaining('Source: Simulated'), findsOneWidget);
    expect(find.textContaining('Moisture: 64.2%'), findsOneWidget);

    // Open "Why this risk?"
    await tester.ensureVisible(find.text('Why this risk?'));
    await tester.pumpAndSettle();
    await tester.tap(find.text('Why this risk?'));
    await tester.pumpAndSettle();

    expect(find.text('Read Aloud'), findsOneWidget);
    expect(find.textContaining('Not Configured Parameters'), findsOneWidget);
  });

  test('Input validators enforce pH 0-14 and moisture 0-100', () {
    expect(InputValidators.validatePh('6.5'), isNull);
    expect(InputValidators.validatePh('14.5'), isNotNull);
    expect(InputValidators.validatePh('-1'), isNotNull);
    expect(InputValidators.validateMoisture('55'), isNull);
    expect(InputValidators.validateMoisture('120'), isNotNull);
  });
}
