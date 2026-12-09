import 'package:flutter/material.dart';

import '../services/admin_api_client.dart';
import '../services/admin_auth_service.dart';

class AdminState extends ChangeNotifier {
  final AdminAuthRepository authRepo;
  final AdminApiClient apiClient;

  AdminUser? _user;
  String _backendUrl = 'http://127.0.0.1:8000/api/v1';

  Map<String, dynamic> _overview = const {};
  Map<String, dynamic> _analytics = const {};
  List<Map<String, dynamic>> _devices = const [];
  List<Map<String, dynamic>> _rules = const [];

  bool _isBusy = false;
  String? _errorMessage;

  AdminState({
    required this.authRepo,
    required this.apiClient,
    String? initialBackendUrl,
  }) {
    if (initialBackendUrl != null && initialBackendUrl.trim().isNotEmpty) {
      _backendUrl = _normalizeUrl(initialBackendUrl);
    }
  }

  AdminUser? get user => _user;
  String get backendUrl => _backendUrl;
  Map<String, dynamic> get overview => _overview;
  Map<String, dynamic> get analytics => _analytics;
  List<Map<String, dynamic>> get devices => _devices;
  List<Map<String, dynamic>> get rules => _rules;
  bool get isBusy => _isBusy;
  String? get errorMessage => _errorMessage;

  static String _normalizeUrl(String raw) {
    final trimmed = raw.trim().replaceAll(RegExp(r'/+$'), '');
    if (trimmed.isEmpty) return 'http://127.0.0.1:8000/api/v1';
    if (trimmed.endsWith('/api/v1')) return trimmed;
    return '$trimmed/api/v1';
  }

  void setBackendUrl(String raw) {
    _backendUrl = _normalizeUrl(raw);
    notifyListeners();
  }

  Future<void> restoreSession() async {
    _setBusy(true);
    try {
      _user = await authRepo.currentAdminUser();
      if (_user != null && _user!.isAdmin) {
        await refreshDashboard();
      }
    } catch (e) {
      _errorMessage = e.toString();
    } finally {
      _setBusy(false);
    }
  }

  Future<void> signInWithGoogle() async {
    _setBusy(true);
    _errorMessage = null;
    try {
      final candidate = await authRepo.signInWithGoogleAsAdmin();
      if (!candidate.isAdmin) {
        await authRepo.signOut();
        _user = null;
        _errorMessage =
            'Access denied: account lacks the admin custom claim.';
        return;
      }
      _user = candidate;
      await refreshDashboard();
    } catch (e) {
      _user = null;
      _errorMessage = e.toString();
    } finally {
      _setBusy(false);
    }
  }

  Future<void> signOut() async {
    await authRepo.signOut();
    _user = null;
    _overview = const {};
    _analytics = const {};
    _devices = const [];
    _rules = const [];
    _errorMessage = null;
    notifyListeners();
  }

  Future<void> refreshDashboard() async {
    if (_user == null || !_user!.isAdmin) return;
    _setBusy(true);
    _errorMessage = null;
    try {
      final token = await authRepo.getIdToken();
      final results = await Future.wait<dynamic>([
        apiClient.getOverview(_backendUrl, token),
        apiClient.getAnalytics(_backendUrl, token),
        apiClient.listDevices(_backendUrl, token),
        apiClient.listRules(_backendUrl, token),
      ]);
      _overview = results[0] as Map<String, dynamic>;
      _analytics = results[1] as Map<String, dynamic>;
      _devices = results[2] as List<Map<String, dynamic>>;
      _rules = results[3] as List<Map<String, dynamic>>;
    } catch (e) {
      _errorMessage = e.toString();
      if (e is AdminApiException && (e.statusCode == 401 || e.statusCode == 403)) {
        await authRepo.signOut();
        _user = null;
      }
    } finally {
      _setBusy(false);
    }
  }

  Future<Map<String, dynamic>?> provisionDevice(String deviceId) async {
    _setBusy(true);
    _errorMessage = null;
    try {
      final token = await authRepo.getIdToken();
      final created =
          await apiClient.provisionDevice(_backendUrl, token, deviceId);
      await refreshDashboard();
      return created;
    } catch (e) {
      _errorMessage = e.toString();
      return null;
    } finally {
      _setBusy(false);
    }
  }

  Future<bool> revokeDevice(String deviceId) async {
    _setBusy(true);
    _errorMessage = null;
    try {
      final token = await authRepo.getIdToken();
      await apiClient.revokeDevice(_backendUrl, token, deviceId);
      await refreshDashboard();
      return true;
    } catch (e) {
      _errorMessage = e.toString();
      return false;
    } finally {
      _setBusy(false);
    }
  }

  Future<bool> saveRule(
    String ruleId,
    Map<String, dynamic> updatedRulePayload,
  ) async {
    _setBusy(true);
    _errorMessage = null;
    try {
      final token = await authRepo.getIdToken();
      await apiClient.updateRule(_backendUrl, token, ruleId, updatedRulePayload);
      await refreshDashboard();
      return true;
    } catch (e) {
      _errorMessage = e.toString();
      return false;
    } finally {
      _setBusy(false);
    }
  }

  void _setBusy(bool value) {
    _isBusy = value;
    notifyListeners();
  }
}
