import 'dart:convert';

import 'package:cropguard_app/core/utils/validators.dart';
import 'package:cropguard_app/main.dart';
import 'package:cropguard_app/services/api_client.dart';
import 'package:cropguard_app/services/auth_service.dart';
import 'package:cropguard_app/services/cache_service.dart';
import 'package:cropguard_app/services/tts_service.dart';
import 'package:cropguard_app/state/app_state.dart';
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

void main() {
  setUp(() {
    SharedPreferences.setMockInitialValues({});
  });

  testWidgets('Login language switch and insufficient/unconfigured dashboard flow',
      (WidgetTester tester) async {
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
      if (path.endsWith('/readings/latest')) {
        return http.Response(jsonEncode({'reading': null}), 200);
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
              'weatherSnapshot': {},
              'sensorSnapshot': {},
              'highestLevel': 'insufficient_data',
              'createdAt': '2026-12-08T09:00:00Z',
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

    // Sign in and verify insufficient_data + unconfigured rules NEVER show as LOW RISK
    await tester.tap(find.text('Sign in with Google'));
    await tester.pumpAndSettle();

    expect(find.text('Bacterial Blight'), findsOneWidget);
    expect(find.text('NOT ENOUGH DATA'), findsOneWidget);
    expect(find.text('Rules not configured yet'), findsOneWidget);
    expect(find.textContaining('LOW RISK'), findsNothing);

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
