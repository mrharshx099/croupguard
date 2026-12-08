import 'dart:convert';

import 'package:shared_preferences/shared_preferences.dart';

import '../models/assessment_model.dart';
import '../models/farm_model.dart';

class CacheService {
  static const _keyLanguage = 'cropguard_language';
  static const _keyBackendUrl = 'cropguard_backend_url';
  static const _keySimulatedSensor = 'cropguard_simulated_sensor';
  static const _keyFarms = 'cropguard_cached_farms';
  static const _keyAssessmentPrefix = 'cropguard_last_assessment_';

  Future<bool> loadSimulatedSensorMode() async {
    final prefs = await SharedPreferences.getInstance();
    return prefs.getBool(_keySimulatedSensor) ?? false;
  }

  Future<void> saveSimulatedSensorMode(bool enabled) async {
    final prefs = await SharedPreferences.getInstance();
    await prefs.setBool(_keySimulatedSensor, enabled);
  }

  Future<String?> loadLanguage() async {
    final prefs = await SharedPreferences.getInstance();
    return prefs.getString(_keyLanguage);
  }

  Future<void> saveLanguage(String code) async {
    final prefs = await SharedPreferences.getInstance();
    await prefs.setString(_keyLanguage, code);
  }

  Future<String?> loadBackendUrl() async {
    final prefs = await SharedPreferences.getInstance();
    return prefs.getString(_keyBackendUrl);
  }

  Future<void> saveBackendUrl(String url) async {
    final prefs = await SharedPreferences.getInstance();
    await prefs.setString(_keyBackendUrl, url);
  }

  Future<void> cacheFarms(List<FarmModel> farms) async {
    final prefs = await SharedPreferences.getInstance();
    final encoded = jsonEncode(farms.map((f) => f.toJson()).toList());
    await prefs.setString(_keyFarms, encoded);
  }

  Future<List<FarmModel>> loadCachedFarms() async {
    final prefs = await SharedPreferences.getInstance();
    final raw = prefs.getString(_keyFarms);
    if (raw == null || raw.isEmpty) return [];
    final list = jsonDecode(raw) as List<dynamic>;
    return list
        .map((e) => FarmModel.fromJson(e as Map<String, dynamic>))
        .toList();
  }

  Future<void> cacheLastAssessment(
    String farmId,
    AssessmentModel assessment,
  ) async {
    final prefs = await SharedPreferences.getInstance();
    await prefs.setString(
      '$_keyAssessmentPrefix$farmId',
      jsonEncode(assessment.toJson()),
    );
  }

  Future<AssessmentModel?> loadLastAssessment(String farmId) async {
    final prefs = await SharedPreferences.getInstance();
    final raw = prefs.getString('$_keyAssessmentPrefix$farmId');
    if (raw == null || raw.isEmpty) return null;
    final map = jsonDecode(raw) as Map<String, dynamic>;
    return AssessmentModel.fromJson(map, fromOfflineCache: true);
  }
}
