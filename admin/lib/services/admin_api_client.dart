import 'dart:convert';

import 'package:http/http.dart' as http;

class AdminApiException implements Exception {
  final int statusCode;
  final String message;

  const AdminApiException(this.statusCode, this.message);

  @override
  String toString() => 'HTTP $statusCode: $message';
}

class AdminApiClient {
  final http.Client _client;

  AdminApiClient({http.Client? client}) : _client = client ?? http.Client();

  Map<String, String> _headers(String token) => {
        'Content-Type': 'application/json',
        'Authorization': 'Bearer $token',
      };

  dynamic _decode(http.Response resp) {
    final body = resp.body.isEmpty ? null : jsonDecode(resp.body);
    if (resp.statusCode >= 200 && resp.statusCode < 300) {
      return body;
    }
    String detail = 'Request failed with HTTP ${resp.statusCode}';
    if (body is Map<String, dynamic> && body['detail'] != null) {
      detail = body['detail'].toString();
    }
    throw AdminApiException(resp.statusCode, detail);
  }

  Future<Map<String, dynamic>> getOverview(String baseUrl, String token) async {
    final resp = await _client
        .get(Uri.parse('$baseUrl/admin/overview'), headers: _headers(token))
        .timeout(const Duration(seconds: 12));
    return _decode(resp) as Map<String, dynamic>;
  }

  Future<Map<String, dynamic>> getAnalytics(
      String baseUrl, String token) async {
    final resp = await _client
        .get(Uri.parse('$baseUrl/admin/analytics'), headers: _headers(token))
        .timeout(const Duration(seconds: 12));
    return _decode(resp) as Map<String, dynamic>;
  }

  Future<List<Map<String, dynamic>>> listDevices(
      String baseUrl, String token) async {
    final resp = await _client
        .get(Uri.parse('$baseUrl/admin/devices'), headers: _headers(token))
        .timeout(const Duration(seconds: 12));
    final list = _decode(resp) as List<dynamic>;
    return list.cast<Map<String, dynamic>>();
  }

  Future<Map<String, dynamic>> provisionDevice(
    String baseUrl,
    String token,
    String deviceId,
  ) async {
    final resp = await _client
        .post(
          Uri.parse('$baseUrl/admin/devices'),
          headers: _headers(token),
          body: jsonEncode({'deviceId': deviceId}),
        )
        .timeout(const Duration(seconds: 12));
    return _decode(resp) as Map<String, dynamic>;
  }

  Future<void> revokeDevice(
    String baseUrl,
    String token,
    String deviceId,
  ) async {
    final resp = await _client
        .post(
          Uri.parse('$baseUrl/admin/devices/$deviceId/revoke'),
          headers: _headers(token),
        )
        .timeout(const Duration(seconds: 12));
    _decode(resp);
  }

  Future<List<Map<String, dynamic>>> listRules(
    String baseUrl,
    String token, {
    String? crop,
  }) async {
    final query = crop == null || crop.isEmpty ? '' : '?crop=$crop';
    final resp = await _client
        .get(Uri.parse('$baseUrl/rules$query'), headers: _headers(token))
        .timeout(const Duration(seconds: 12));
    final list = _decode(resp) as List<dynamic>;
    return list.cast<Map<String, dynamic>>();
  }

  Future<Map<String, dynamic>> updateRule(
    String baseUrl,
    String token,
    String ruleId,
    Map<String, dynamic> payload,
  ) async {
    final resp = await _client
        .put(
          Uri.parse('$baseUrl/admin/rules/$ruleId'),
          headers: _headers(token),
          body: jsonEncode(payload),
        )
        .timeout(const Duration(seconds: 12));
    return _decode(resp) as Map<String, dynamic>;
  }
}
