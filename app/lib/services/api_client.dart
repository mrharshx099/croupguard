import 'dart:convert';
import 'dart:typed_data';

import 'package:http/http.dart' as http;
import 'package:http_parser/http_parser.dart';

import '../core/utils/image_type_detector.dart';

import '../models/alert_model.dart';
import '../models/assessment_model.dart';
import '../models/farm_model.dart';
import '../models/reading_model.dart';

class ApiException implements Exception {
  final int statusCode;
  final String message;

  const ApiException(this.statusCode, this.message);

  @override
  String toString() => 'HTTP $statusCode: $message';
}

class HealthStatus {
  final String status;
  final bool firebaseConfigured;
  final bool openweatherConfigured;

  const HealthStatus({
    required this.status,
    required this.firebaseConfigured,
    required this.openweatherConfigured,
  });
}

class CropGuardApiClient {
  final http.Client _client;

  CropGuardApiClient({http.Client? client}) : _client = client ?? http.Client();

  Map<String, String> _headers(String token) => {
        'Content-Type': 'application/json',
        'Authorization': 'Bearer $token',
      };

  dynamic _decodeResponse(http.Response response) {
    final body = response.body.isEmpty ? null : jsonDecode(response.body);
    if (response.statusCode >= 200 && response.statusCode < 300) {
      return body;
    }
    String detail = 'Request failed with status ${response.statusCode}';
    if (body is Map<String, dynamic> && body['detail'] != null) {
      detail = body['detail'].toString();
    }
    throw ApiException(response.statusCode, detail);
  }

  Future<HealthStatus> checkHealth(String baseUrl) async {
    final resp = await _client
        .get(Uri.parse('$baseUrl/health'))
        .timeout(const Duration(seconds: 8));
    final data = _decodeResponse(resp) as Map<String, dynamic>;
    return HealthStatus(
      status: (data['status'] ?? 'unknown') as String,
      firebaseConfigured: (data['firebaseConfigured'] as bool?) ?? false,
      openweatherConfigured: (data['openweatherConfigured'] as bool?) ?? false,
    );
  }

  Future<void> syncUser(
    String baseUrl,
    String token, {
    required String language,
    String? fcmToken,
  }) async {
    final payload = <String, dynamic>{'language': language};
    if (fcmToken != null && fcmToken.trim().isNotEmpty) {
      payload['fcmToken'] = fcmToken.trim();
    }
    final resp = await _client
        .post(
          Uri.parse('$baseUrl/users/me/sync'),
          headers: _headers(token),
          body: jsonEncode(payload),
        )
        .timeout(const Duration(seconds: 12));
    _decodeResponse(resp);
  }

  Future<List<FarmModel>> listFarms(String baseUrl, String token) async {
    final resp = await _client
        .get(Uri.parse('$baseUrl/farms'), headers: _headers(token))
        .timeout(const Duration(seconds: 12));
    final list = _decodeResponse(resp) as List<dynamic>;
    return list
        .map((e) => FarmModel.fromJson(e as Map<String, dynamic>))
        .toList();
  }

  Future<FarmModel> createFarm(
    String baseUrl,
    String token,
    Map<String, dynamic> payload,
  ) async {
    final resp = await _client
        .post(
          Uri.parse('$baseUrl/farms'),
          headers: _headers(token),
          body: jsonEncode(payload),
        )
        .timeout(const Duration(seconds: 12));
    final data = _decodeResponse(resp) as Map<String, dynamic>;
    return FarmModel.fromJson(data);
  }

  Future<FarmModel> updateFarm(
    String baseUrl,
    String token,
    String farmId,
    Map<String, dynamic> payload,
  ) async {
    final resp = await _client
        .patch(
          Uri.parse('$baseUrl/farms/$farmId'),
          headers: _headers(token),
          body: jsonEncode(payload),
        )
        .timeout(const Duration(seconds: 12));
    final data = _decodeResponse(resp) as Map<String, dynamic>;
    return FarmModel.fromJson(data);
  }

  Future<void> pairDevice(
    String baseUrl,
    String token,
    String farmId, {
    required String deviceId,
    required String deviceKey,
  }) async {
    final resp = await _client
        .post(
          Uri.parse('$baseUrl/farms/$farmId/pair-device'),
          headers: _headers(token),
          body: jsonEncode({'deviceId': deviceId, 'deviceKey': deviceKey}),
        )
        .timeout(const Duration(seconds: 12));
    _decodeResponse(resp);
  }

  Future<void> addManualReading(
    String baseUrl,
    String token,
    String farmId, {
    double? soilMoisturePct,
    double? soilPh,
  }) async {
    await _postSoilReading(
      '$baseUrl/farms/$farmId/readings/manual',
      token,
      soilMoisturePct: soilMoisturePct,
      soilPh: soilPh,
    );
  }

  Future<void> addSimulatedReading(
    String baseUrl,
    String token,
    String farmId, {
    double? soilMoisturePct,
    double? soilPh,
  }) async {
    await _postSoilReading(
      '$baseUrl/farms/$farmId/readings/simulated',
      token,
      soilMoisturePct: soilMoisturePct,
      soilPh: soilPh,
    );
  }

  Future<void> _postSoilReading(
    String url,
    String token, {
    double? soilMoisturePct,
    double? soilPh,
  }) async {
    final payload = <String, dynamic>{};
    if (soilMoisturePct != null) {
      payload['soilMoisturePct'] = soilMoisturePct;
    }
    if (soilPh != null) {
      payload['soilPh'] = soilPh;
    }
    final resp = await _client
        .post(
          Uri.parse(url),
          headers: _headers(token),
          body: jsonEncode(payload),
        )
        .timeout(const Duration(seconds: 12));
    _decodeResponse(resp);
  }

  Future<SensorReadingModel?> getLatestReading(
    String baseUrl,
    String token,
    String farmId,
  ) async {
    final resp = await _client
        .get(
          Uri.parse('$baseUrl/farms/$farmId/readings/latest'),
          headers: _headers(token),
        )
        .timeout(const Duration(seconds: 12));
    final data = _decodeResponse(resp) as Map<String, dynamic>;
    final mStatus = (data['moisture'] as Map?)?['status'];
    final pStatus = (data['ph'] as Map?)?['status'];
    if (data['reading'] == null &&
        (mStatus == null || mStatus == 'unavailable') &&
        (pStatus == null || pStatus == 'unavailable')) {
      return null;
    }
    return SensorReadingModel.fromLatestResponse(data);
  }

  Future<AssessmentModel> runAssessment(
    String baseUrl,
    String token,
    String farmId, {
    required Map<String, String> insectReports,
    String? leafImageId,
  }) async {
    final resp = await _client
        .post(
          Uri.parse('$baseUrl/farms/$farmId/assess'),
          headers: _headers(token),
          body: jsonEncode({
            'insectReports': insectReports,
            'leafImageId': leafImageId,
          }),
        )
        .timeout(const Duration(seconds: 20));
    final data = _decodeResponse(resp) as Map<String, dynamic>;
    return AssessmentModel.fromJson(data);
  }

  Future<List<AssessmentModel>> listAssessments(
    String baseUrl,
    String token,
    String farmId,
  ) async {
    final resp = await _client
        .get(
          Uri.parse('$baseUrl/farms/$farmId/assessments?limit=20'),
          headers: _headers(token),
        )
        .timeout(const Duration(seconds: 12));
    final list = _decodeResponse(resp) as List<dynamic>;
    return list
        .map((e) => AssessmentModel.fromJson(e as Map<String, dynamic>))
        .toList();
  }

  Future<List<AlertModel>> listAlerts(
    String baseUrl,
    String token,
    String farmId,
  ) async {
    final resp = await _client
        .get(
          Uri.parse('$baseUrl/farms/$farmId/alerts'),
          headers: _headers(token),
        )
        .timeout(const Duration(seconds: 12));
    final list = _decodeResponse(resp) as List<dynamic>;
    return list
        .map((e) => AlertModel.fromJson(e as Map<String, dynamic>))
        .toList();
  }

  Future<void> markAlertRead(
    String baseUrl,
    String token,
    String farmId,
    String alertId,
  ) async {
    final resp = await _client
        .patch(
          Uri.parse('$baseUrl/farms/$farmId/alerts/$alertId/read'),
          headers: _headers(token),
        )
        .timeout(const Duration(seconds: 10));
    _decodeResponse(resp);
  }

  Future<Map<String, dynamic>> uploadLeafPhoto(
    String baseUrl,
    String token,
    String farmId, {
    required String crop,
    required Uint8List bytes,
    required String filename,
  }) async {
    final detected = detectImageTypeFromBytes(bytes);
    if (detected == null) {
      throw const ApiException(
        415,
        'Only JPEG and PNG leaf images are supported.',
      );
    }

    final safeFilename = normalizeLeafFilename(filename, detected);
    final request = http.MultipartRequest(
      'POST',
      Uri.parse('$baseUrl/farms/$farmId/leaf-analyze'),
    );
    request.headers['Authorization'] = 'Bearer $token';
    request.fields['crop'] = crop;
    request.files.add(
      http.MultipartFile.fromBytes(
        'file',
        bytes,
        filename: safeFilename,
        contentType: MediaType.parse(detected.mimeType),
      ),
    );
    final streamed = await _client.send(request).timeout(
          const Duration(seconds: 25),
        );
    final resp = await http.Response.fromStream(streamed);
    return _decodeResponse(resp) as Map<String, dynamic>;
  }
}
