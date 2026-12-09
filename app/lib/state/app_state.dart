import 'dart:async';
import 'dart:typed_data';

import 'package:flutter/material.dart';

import '../core/config/app_config.dart';
import '../models/alert_model.dart';
import '../models/assessment_model.dart';
import '../models/farm_model.dart';
import '../models/reading_model.dart';
import '../services/api_client.dart';
import '../services/auth_service.dart';
import '../services/cache_service.dart';
import '../services/fcm_service.dart';
import '../services/soil_sensor_source.dart';
import '../services/tts_service.dart';

class AppState extends ChangeNotifier {
  final AuthRepository authRepo;
  final CropGuardApiClient apiClient;
  final CacheService cacheService;
  final TtsService ttsService;
  final SoilSensorInterface simulatedSoilSensor;
  final FcmTokenRepository fcmRepo;

  StreamSubscription<AuthUser?>? _authSub;
  StreamSubscription<String>? _fcmSub;

  AuthUser? _user;
  String _languageCode = 'en';
  String _backendUrl = AppConfig.defaultBackendBaseUrl;
  bool _simulatedSensorMode = false;

  List<FarmModel> _farms = [];
  String? _selectedFarmId;
  SensorReadingModel? _latestReading;
  AssessmentModel? _latestAssessment;
  List<AssessmentModel> _assessmentsHistory = [];
  List<AlertModel> _alerts = [];
  String? _attachedLeafImageId;
  Map<String, dynamic>? _attachedLeafAnalysis;

  bool _isBusy = false;
  Object? _lastError;
  bool _isSpeaking = false;

  AppState({
    required this.authRepo,
    required this.apiClient,
    required this.cacheService,
    required this.ttsService,
    SoilSensorInterface? simulatedSoilSensor,
    FcmTokenRepository? fcmRepo,
    bool listenAuth = true,
  })  : simulatedSoilSensor = simulatedSoilSensor ?? SimulatedSoilSensor(),
        fcmRepo = fcmRepo ?? FirebaseFcmTokenRepository() {
    _user = authRepo.currentUser;
    if (listenAuth) {
      _authSub = authRepo.authStateChanges().listen((user) {
        _user = user;
        notifyListeners();
        if (user != null) {
          refreshAll();
        }
      });
    }
    _fcmSub = this.fcmRepo.onTokenRefresh().listen((newToken) async {
      if (_user == null) return;
      try {
        final idToken = await authRepo.getIdToken();
        await apiClient.syncUser(
          _backendUrl,
          idToken,
          language: _languageCode,
          fcmToken: newToken,
        );
      } catch (_) {}
    });
  }

  AuthUser? get user => _user;
  Locale get locale => Locale(_languageCode);
  String get languageCode => _languageCode;
  String get backendUrl => _backendUrl;
  bool get simulatedSensorMode => _simulatedSensorMode;
  List<FarmModel> get farms => _farms;
  FarmModel? get selectedFarm {
    if (_farms.isEmpty) return null;
    return _farms.firstWhere(
      (f) => f.farmId == _selectedFarmId,
      orElse: () => _farms.first,
    );
  }

  SensorReadingModel? get latestReading => _latestReading;
  AssessmentModel? get latestAssessment => _latestAssessment;
  List<AssessmentModel> get assessmentsHistory => _assessmentsHistory;
  List<AlertModel> get alerts => _alerts;
  String? get attachedLeafImageId => _attachedLeafImageId;
  Map<String, dynamic>? get attachedLeafAnalysis => _attachedLeafAnalysis;
  bool get isBusy => _isBusy;
  Object? get lastError => _lastError;
  String? get errorMessage => _lastError?.toString();
  bool get isSpeaking => _isSpeaking;

  void setLocalError(Object error) {
    _lastError = error;
    notifyListeners();
  }

  void clearError() {
    _lastError = null;
    notifyListeners();
  }

  Future<void> initPreferences() async {
    final savedLang = await cacheService.loadLanguage();
    if (savedLang != null && {'en', 'mr', 'hi'}.contains(savedLang)) {
      _languageCode = savedLang;
    }
    final savedUrl = await cacheService.loadBackendUrl();
    if (savedUrl != null &&
        savedUrl.trim().isNotEmpty &&
        !(AppConfig.hasExplicitEnvBackendUrl &&
            AppConfig.isLocalFallbackUrl(savedUrl))) {
      _backendUrl = AppConfig.normalizeUrl(savedUrl);
    }
    _simulatedSensorMode = await cacheService.loadSimulatedSensorMode();
    notifyListeners();
  }

  Future<void> setSimulatedSensorMode(bool enabled) async {
    _simulatedSensorMode = enabled;
    await cacheService.saveSimulatedSensorMode(enabled);
    notifyListeners();
  }

  Future<void> setLanguage(String code) async {
    _languageCode = code;
    await cacheService.saveLanguage(code);
    notifyListeners();
    if (_user != null) {
      try {
        final token = await authRepo.getIdToken();
        await apiClient.syncUser(_backendUrl, token, language: code);
      } catch (_) {
        // Non-blocking when offline
      }
    }
  }

  Future<void> setBackendUrl(String rawUrl) async {
    _backendUrl = AppConfig.normalizeUrl(rawUrl);
    await cacheService.saveBackendUrl(_backendUrl);
    notifyListeners();
  }

  Future<HealthStatus> testBackendConnection() async {
    return apiClient.checkHealth(_backendUrl);
  }

  Future<void> signInWithGoogle() async {
    _setBusy(true);
    _lastError = null;
    try {
      _user = await authRepo.signInWithGoogle();
      final token = await authRepo.getIdToken();
      final fcmToken = await fcmRepo.requestPermissionAndGetToken();
      await apiClient.syncUser(
        _backendUrl,
        token,
        language: _languageCode,
        fcmToken: fcmToken,
      );
      await refreshAll();
    } catch (e) {
      _lastError = e;
    } finally {
      _setBusy(false);
    }
  }

  Future<void> signOut() async {
    await ttsService.stop();
    await authRepo.signOut();
    _user = null;
    _farms = [];
    _selectedFarmId = null;
    _latestReading = null;
    _latestAssessment = null;
    _assessmentsHistory = [];
    _alerts = [];
    _attachedLeafImageId = null;
    _attachedLeafAnalysis = null;
    _lastError = null;
    notifyListeners();
  }

  Future<void> refreshAll() async {
    if (_user == null) return;
    _setBusy(true);
    _lastError = null;
    try {
      final token = await authRepo.getIdToken();
      _farms = await apiClient.listFarms(_backendUrl, token);
      await cacheService.cacheFarms(_farms);

      final currentFarm = selectedFarm;
      if (currentFarm != null) {
        _selectedFarmId = currentFarm.farmId;
        await _loadFarmDetails(token, currentFarm.farmId);
      } else {
        _latestReading = null;
        _latestAssessment = null;
        _assessmentsHistory = [];
        _alerts = [];
      }
    } catch (e) {
      _lastError = e;
      // Offline fallback: show cached farms and last cached assessment
      if (_farms.isEmpty) {
        _farms = await cacheService.loadCachedFarms();
      }
      final farm = selectedFarm;
      if (farm != null) {
        _latestAssessment = await cacheService.loadLastAssessment(farm.farmId);
      }
    } finally {
      _setBusy(false);
    }
  }

  Future<void> selectFarm(String farmId) async {
    _selectedFarmId = farmId;
    _attachedLeafImageId = null;
    _attachedLeafAnalysis = null;
    notifyListeners();
    if (_user == null) return;
    _setBusy(true);
    _lastError = null;
    try {
      final token = await authRepo.getIdToken();
      await _loadFarmDetails(token, farmId);
    } catch (e) {
      _lastError = e;
      _latestAssessment = await cacheService.loadLastAssessment(farmId);
    } finally {
      _setBusy(false);
    }
  }

  Future<void> _loadFarmDetails(String token, String farmId) async {
    _latestReading = await apiClient.getLatestReading(_backendUrl, token, farmId);
    _assessmentsHistory = await apiClient.listAssessments(_backendUrl, token, farmId);
    _alerts = await apiClient.listAlerts(_backendUrl, token, farmId);

    if (_assessmentsHistory.isNotEmpty) {
      _latestAssessment = _assessmentsHistory.first;
      await cacheService.cacheLastAssessment(farmId, _latestAssessment!);
    } else {
      _latestAssessment = await cacheService.loadLastAssessment(farmId);
    }
  }

  Future<bool> saveFarm({
    String? editingFarmId,
    required String name,
    required String crop,
    required String sowingDate,
    required String district,
    required double latitude,
    required double longitude,
    double? n,
    double? p,
    double? k,
  }) async {
    _setBusy(true);
    _lastError = null;
    try {
      final token = await authRepo.getIdToken();
      final payload = <String, dynamic>{
        'name': name,
        'crop': crop,
        'sowingDate': sowingDate,
        'district': district,
        'latitude': latitude,
        'longitude': longitude,
        'soilNpk': {'n': n, 'p': p, 'k': k},
      };
      final farm = editingFarmId == null
          ? await apiClient.createFarm(_backendUrl, token, payload)
          : await apiClient.updateFarm(_backendUrl, token, editingFarmId, payload);
      _selectedFarmId = farm.farmId;
      await refreshAll();
      return true;
    } catch (e) {
      _lastError = e;
      return false;
    } finally {
      _setBusy(false);
    }
  }

  Future<bool> pairEsp32({
    required String farmId,
    required String deviceId,
    required String deviceKey,
  }) async {
    _setBusy(true);
    _lastError = null;
    try {
      final token = await authRepo.getIdToken();
      await apiClient.pairDevice(
        _backendUrl,
        token,
        farmId,
        deviceId: deviceId,
        deviceKey: deviceKey,
      );
      await refreshAll();
      return true;
    } catch (e) {
      _lastError = e;
      return false;
    } finally {
      _setBusy(false);
    }
  }

  Future<bool> submitManualReading({
    required String farmId,
    double? soilMoisturePct,
    double? soilPh,
  }) async {
    _setBusy(true);
    _lastError = null;
    try {
      final token = await authRepo.getIdToken();
      await apiClient.addManualReading(
        _backendUrl,
        token,
        farmId,
        soilMoisturePct: soilMoisturePct,
        soilPh: soilPh,
      );
      await _loadFarmDetails(token, farmId);
      notifyListeners();
      return true;
    } catch (e) {
      _lastError = e;
      return false;
    } finally {
      _setBusy(false);
    }
  }

  Future<SoilSample?> sendSimulatedSoilReading({
    required String farmId,
  }) async {
    _setBusy(true);
    _lastError = null;
    try {
      final sample = await simulatedSoilSensor.readSoil();
      final token = await authRepo.getIdToken();
      await apiClient.addSimulatedReading(
        _backendUrl,
        token,
        farmId,
        soilMoisturePct: sample.soilMoisturePct,
        soilPh: sample.soilPh,
      );
      await _loadFarmDetails(token, farmId);
      notifyListeners();
      return sample;
    } catch (e) {
      _lastError = e;
      return null;
    } finally {
      _setBusy(false);
    }
  }

  void attachLeafImage(String? imageId) {
    _attachedLeafImageId = imageId;
    if (imageId == null) {
      _attachedLeafAnalysis = null;
    }
    notifyListeners();
  }

  Future<AssessmentModel?> runRiskCheck({
    required String farmId,
    required Map<String, String> insectReports,
    String? leafImageId,
  }) async {
    _setBusy(true);
    _lastError = null;
    try {
      final token = await authRepo.getIdToken();
      final effectiveLeafId = leafImageId ?? _attachedLeafImageId;
      final result = await apiClient.runAssessment(
        _backendUrl,
        token,
        farmId,
        insectReports: insectReports,
        leafImageId: effectiveLeafId,
      );
      _attachedLeafImageId = null;
      _attachedLeafAnalysis = null;
      _latestAssessment = result;
      await cacheService.cacheLastAssessment(farmId, result);
      await _loadFarmDetails(token, farmId);
      notifyListeners();
      return result;
    } catch (e) {
      _lastError = e;
      return null;
    } finally {
      _setBusy(false);
    }
  }

  Future<Map<String, dynamic>?> uploadLeafPhoto({
    required String farmId,
    required String crop,
    required Uint8List bytes,
    required String filename,
  }) async {
    _setBusy(true);
    _lastError = null;
    try {
      final token = await authRepo.getIdToken();
      final res = await apiClient.uploadLeafPhoto(
        _backendUrl,
        token,
        farmId,
        crop: crop,
        bytes: bytes,
        filename: filename,
      );
      final id = res['imageId']?.toString();
      if (id != null && id.isNotEmpty) {
        _attachedLeafImageId = id;
        _attachedLeafAnalysis = res;
        notifyListeners();
      }
      return res;
    } catch (e) {
      _lastError = e;
      return null;
    } finally {
      _setBusy(false);
    }
  }

  Future<void> markAlertRead(String farmId, String alertId) async {
    try {
      final token = await authRepo.getIdToken();
      await apiClient.markAlertRead(_backendUrl, token, farmId, alertId);
      _alerts = await apiClient.listAlerts(_backendUrl, token, farmId);
      notifyListeners();
    } catch (e) {
      _lastError = e;
      notifyListeners();
    }
  }

  Future<TtsSpeakResult> speakText(
    String text, {
    String? languageOverride,
  }) async {
    _isSpeaking = true;
    notifyListeners();
    try {
      return await ttsService.speak(text, languageOverride ?? _languageCode);
    } finally {
      _isSpeaking = false;
      notifyListeners();
    }
  }

  Future<void> stopSpeaking() async {
    await ttsService.stop();
    _isSpeaking = false;
    notifyListeners();
  }

  void _setBusy(bool value) {
    _isBusy = value;
    notifyListeners();
  }

  @override
  void dispose() {
    _authSub?.cancel();
    _fcmSub?.cancel();
    super.dispose();
  }
}
