import 'dart:convert';

import 'package:cropguard_admin/main.dart';
import 'package:cropguard_admin/screens/admin_shell.dart';
import 'package:cropguard_admin/services/admin_api_client.dart';
import 'package:cropguard_admin/services/admin_auth_service.dart';
import 'package:cropguard_admin/state/admin_state.dart';
import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:http/http.dart' as http;
import 'package:http/testing.dart';

class FakeAdminAuthRepo implements AdminAuthRepository {
  final bool allowAdmin;
  AdminUser? _user;

  FakeAdminAuthRepo({required this.allowAdmin});

  @override
  Future<AdminUser?> currentAdminUser() async => _user;

  @override
  Future<AdminUser> signInWithGoogleAsAdmin() async {
    if (!allowAdmin) {
      throw const AdminAuthException(
        'admin_claim_required',
        'Access denied: this Google account does not have the admin custom claim.',
      );
    }
    _user = const AdminUser(
      uid: 'admin-1',
      email: 'admin@cropguard.in',
      displayName: 'CropGuard Admin',
      isAdmin: true,
    );
    return _user!;
  }

  @override
  Future<String> getIdToken({bool forceRefresh = false}) async => 'admin-tok';

  @override
  Future<void> signOut() async {
    _user = null;
  }
}

void main() {
  testWidgets('Non-admin user is denied and cannot enter Admin dashboard',
      (WidgetTester tester) async {
    final state = AdminState(
      authRepo: FakeAdminAuthRepo(allowAdmin: false),
      apiClient: AdminApiClient(
        client: MockClient((_) async => http.Response('{}', 200)),
      ),
    );

    await tester.pumpWidget(CropGuardAdminApp(adminState: state));
    await tester.pumpAndSettle();

    await tester.tap(find.text('Sign in with Google (Admin)'));
    await tester.pumpAndSettle();

    expect(find.textContaining('does not have the admin custom claim'), findsOneWidget);
    expect(find.text('CropGuard Admin Dashboard'), findsNothing);
  });

  testWidgets(
      'Admin signs in and views Overview, Devices, Analytics, and edits Disease Rule',
      (WidgetTester tester) async {
    tester.view.physicalSize = const Size(1280, 900);
    tester.view.devicePixelRatio = 1.0;
    addTearDown(tester.view.resetPhysicalSize);

    final updatedRules = <Map<String, dynamic>>[];
    var deviceList = <Map<String, dynamic>>[
      {
        'deviceId': 'esp32-mh-001',
        'farmId': 'farm-1',
        'status': 'active',
        'ntpSyncedLastSeen': true,
        'lastSeenAt': '2026-12-09T06:30:00Z',
      }
    ];
    final rules = <Map<String, dynamic>>[
      {
        'ruleId': 'onion__purple_blotch',
        'crop': 'onion',
        'diseaseId': 'purple_blotch',
        'verified': false,
        'source': 'Plantix',
        'parameters': [
          {
            'key': 'air_temp_c',
            'type': 'numeric',
            'min': 21.0,
            'max': 30.0,
            'weight': 35.0,
            'source': 'Plantix',
            'verified': false,
          }
        ],
      }
    ];

    final mockClient = MockClient((req) async {
      final path = req.url.path;
      if (path.endsWith('/admin/overview')) {
        return http.Response(
          jsonEncode({
            'totalFarms': 1,
            'totalDevices': 1,
            'activeDevices': deviceList.where((d) => d['status'] == 'active').length,
            'riskCounts': {'high': 1, 'medium': 0, 'low': 0, 'insufficient_data': 0, 'unassessed': 0},
            'farms': [
              {
                'farmId': 'farm-1',
                'name': 'Nashik Onion',
                'crop': 'onion',
                'district': 'Nashik',
                'ownerUid': 'farmer-1',
                'pairedDeviceId': 'esp32-mh-001',
                'latestHighestLevel': 'high',
                'lastAssessedAt': '2026-12-09T06:30:00Z',
              }
            ],
          }),
          200,
        );
      }
      if (path.endsWith('/admin/analytics')) {
        return http.Response(
          jsonEncode({
            'byCrop': {'onion': 1},
            'byDistrict': {'Nashik': 1},
            'riskByCrop': {
              'onion': {'high': 1, 'medium': 0, 'low': 0, 'insufficient_data': 0, 'unassessed': 0, 'total': 1}
            },
            'riskByDistrict': {
              'Nashik': {'high': 1, 'medium': 0, 'low': 0, 'insufficient_data': 0, 'unassessed': 0, 'total': 1}
            },
          }),
          200,
        );
      }
      if (path.endsWith('/admin/devices') && req.method == 'GET') {
        return http.Response(jsonEncode(deviceList), 200);
      }
      if (path.endsWith('/rules') && req.method == 'GET') {
        return http.Response(jsonEncode(rules), 200);
      }
      if (path.endsWith('/admin/rules/onion__purple_blotch') && req.method == 'PUT') {
        final decoded = jsonDecode(req.body) as Map<String, dynamic>;
        updatedRules.add(decoded);
        rules[0] = decoded;
        return http.Response(jsonEncode(decoded), 200);
      }
      return http.Response('{}', 404);
    });

    final state = AdminState(
      authRepo: FakeAdminAuthRepo(allowAdmin: true),
      apiClient: AdminApiClient(client: mockClient),
    );

    await tester.pumpWidget(CropGuardAdminApp(adminState: state));
    await tester.pumpAndSettle();

    await tester.tap(find.text('Sign in with Google (Admin)'));
    await tester.pumpAndSettle();

    // Overview tab
    expect(find.text('CropGuard Admin Dashboard'), findsOneWidget);
    expect(find.textContaining('Nashik Onion (onion • Nashik)'), findsOneWidget);
    expect(find.textContaining('2026-12-09 12:00 IST'), findsOneWidget);
    expect(find.text('HIGH'), findsOneWidget);

    // Devices tab
    await tester.tap(find.text('Devices'));
    await tester.pumpAndSettle();
    expect(find.text('esp32-mh-001'), findsOneWidget);
    expect(find.text('Revoke'), findsOneWidget);

    // Analytics tab
    await tester.tap(find.text('Analytics'));
    await tester.pumpAndSettle();
    expect(find.textContaining('onion (1 farms)'), findsOneWidget);
    expect(find.textContaining('Nashik (1 farms)'), findsOneWidget);

    // Disease Rules Editor tab
    await tester.tap(find.text('Rules'));
    await tester.pumpAndSettle();
    expect(find.textContaining('onion__purple_blotch'), findsOneWidget);
    expect(find.text('Unverified'), findsOneWidget);

    await tester.tap(find.text('Edit'));
    await tester.pumpAndSettle();
    await tester.tap(find.byType(Switch));
    await tester.pumpAndSettle();
    await tester.tap(find.text('Save Rule'));
    await tester.pumpAndSettle();

    expect(updatedRules.length, 1);
    expect(updatedRules.first['verified'], isTrue);
    expect(find.text('Verified'), findsOneWidget);
  });

  testWidgets(
      'Rules editor shows parameter units and warns before saving mismatched values in mm field',
      (WidgetTester tester) async {
    tester.view.physicalSize = const Size(1280, 900);
    tester.view.devicePixelRatio = 1.0;
    addTearDown(tester.view.resetPhysicalSize);

    var putCalls = 0;
    final rules = <Map<String, dynamic>>[
      {
        'ruleId': 'onion__purple_blotch',
        'crop': 'onion',
        'diseaseId': 'purple_blotch',
        'verified': false,
        'source': 'Plantix',
        'parameters': [
          {
            'key': 'air_humidity_pct',
            'type': 'numeric',
            'unit': '%',
            'min': 80.0,
            'max': 100.0,
            'weight': 65.0,
            'source': 'Plantix',
            'verified': false,
          },
          {
            'key': 'rain_24h_mm',
            'type': 'numeric',
            'unit': 'mm',
            'min': null,
            'max': null,
            'weight': null,
            'source': '',
            'verified': false,
          },
        ],
      }
    ];

    final mockClient = MockClient((req) async {
      final path = req.url.path;
      if (path.endsWith('/admin/overview')) {
        return http.Response(
          jsonEncode({'totalFarms': 0, 'totalDevices': 0, 'activeDevices': 0, 'riskCounts': {}, 'farms': []}),
          200,
        );
      }
      if (path.endsWith('/admin/analytics')) {
        return http.Response(
          jsonEncode({'byCrop': {}, 'byDistrict': {}, 'riskByCrop': {}, 'riskByDistrict': {}}),
          200,
        );
      }
      if (path.endsWith('/admin/devices')) return http.Response('[]', 200);
      if (path.endsWith('/rules')) return http.Response(jsonEncode(rules), 200);
      if (path.contains('/admin/rules/') && req.method == 'PUT') {
        putCalls++;
        final body = jsonDecode(req.body) as Map<String, dynamic>;
        rules[0] = body;
        return http.Response(jsonEncode(body), 200);
      }
      return http.Response('{}', 404);
    });

    final state = AdminState(
      authRepo: FakeAdminAuthRepo(allowAdmin: true),
      apiClient: AdminApiClient(client: mockClient),
    );
    await tester.pumpWidget(CropGuardAdminApp(adminState: state));
    await tester.pumpAndSettle();

    await tester.tap(find.text('Sign in with Google (Admin)'));
    await tester.pumpAndSettle();
    await tester.tap(find.text('Rules'));
    await tester.pumpAndSettle();
    await tester.tap(find.text('Edit'));
    await tester.pumpAndSettle();

    // Units appear right next to parameter names
    expect(find.text('air_humidity_pct (%)'), findsOneWidget);
    expect(find.text('rain_24h_mm (mm)'), findsOneWidget);
    expect(collectUnitMismatchWarnings(
      (rules[0]['parameters'] as List).cast<Map<String, dynamic>>(),
    ), isEmpty);

    // Enter 80 to 90 in rain_24h_mm (mm) -> must warn before saving
    final minFields = find.widgetWithText(TextField, 'Min');
    final maxFields = find.widgetWithText(TextField, 'Max');
    final weightFields = find.widgetWithText(TextField, 'Weight');
    await tester.enterText(minFields.at(1), '80');
    await tester.enterText(maxFields.at(1), '90');
    await tester.enterText(weightFields.at(1), '20');
    await tester.pumpAndSettle();

    await tester.tap(find.text('Save Rule'));
    await tester.pumpAndSettle();

    expect(find.text('Unit Mismatch Warning'), findsOneWidget);
    expect(find.textContaining('rain_24h_mm (mm)'), findsWidgets);
    expect(putCalls, 0);

    // Clicking Review returns without saving
    await tester.tap(find.text('Review'));
    await tester.pumpAndSettle();
    expect(putCalls, 0);
  });
}
