class SoilMetricSnapshot {
  final double? value;
  final String? source; // esp32 | manual | simulated
  final String? recordedAt;
  final double? ageMinutes;
  final String status; // valid | expired | unavailable
  final bool expired;

  const SoilMetricSnapshot({
    this.value,
    this.source,
    this.recordedAt,
    this.ageMinutes,
    this.status = 'unavailable',
    this.expired = false,
  });

  bool get hasAnyData =>
      value != null || recordedAt != null || status != 'unavailable';

  factory SoilMetricSnapshot.fromJson(Map<String, dynamic> json) {
    final status = (json['status'] ?? 'unavailable').toString();
    final isExpired = (json['expired'] as bool?) ?? (status == 'expired');
    return SoilMetricSnapshot(
      value: isExpired ? null : (json['value'] as num?)?.toDouble(),
      source: json['source']?.toString(),
      recordedAt: json['recordedAt']?.toString(),
      ageMinutes: (json['ageMinutes'] as num?)?.toDouble(),
      status: status,
      expired: isExpired,
    );
  }
}

class SensorReadingModel {
  final String? readingId;
  final String source; // esp32 | manual | simulated
  final String? deviceId;
  final double? soilMoisturePct;
  final double? soilPh;
  final String? recordedAt;
  final double? ageMinutes;
  final bool expired;
  final SoilMetricSnapshot? moisture;
  final SoilMetricSnapshot? ph;

  const SensorReadingModel({
    this.readingId,
    required this.source,
    this.deviceId,
    this.soilMoisturePct,
    this.soilPh,
    this.recordedAt,
    this.ageMinutes,
    this.expired = false,
    this.moisture,
    this.ph,
  });

  String get sourceDisplayLabel {
    switch (source) {
      case 'esp32':
        return 'Sensor';
      case 'simulated':
        return 'Simulated';
      default:
        return 'Manual';
    }
  }

  factory SensorReadingModel.fromLatestResponse(Map<String, dynamic> json) {
    final rawMoisture = json['moisture'] as Map<String, dynamic>?;
    final rawPh = json['ph'] as Map<String, dynamic>?;
    final reading = json['reading'] as Map<String, dynamic>?;

    if (reading == null && rawMoisture == null && rawPh == null) {
      throw const FormatException('No reading present');
    }

    final ageMins = (json['ageMinutes'] as num?)?.toDouble();
    final isExpired =
        (json['expired'] as bool?) ?? (ageMins != null && ageMins > 24 * 60);

    final moistureSnap = rawMoisture != null
        ? SoilMetricSnapshot.fromJson(rawMoisture)
        : (reading?['soilMoisturePct'] != null
            ? SoilMetricSnapshot(
                value: isExpired
                    ? null
                    : (reading?['soilMoisturePct'] as num?)?.toDouble(),
                source: reading?['source']?.toString(),
                recordedAt: reading?['recordedAt']?.toString(),
                ageMinutes: ageMins,
                status: isExpired ? 'expired' : 'valid',
                expired: isExpired,
              )
            : null);

    final phSnap = rawPh != null
        ? SoilMetricSnapshot.fromJson(rawPh)
        : (reading?['soilPh'] != null
            ? SoilMetricSnapshot(
                value: isExpired
                    ? null
                    : (reading?['soilPh'] as num?)?.toDouble(),
                source: reading?['source']?.toString(),
                recordedAt: reading?['recordedAt']?.toString(),
                ageMinutes: ageMins,
                status: isExpired ? 'expired' : 'valid',
                expired: isExpired,
              )
            : null);

    return SensorReadingModel(
      readingId: reading?['readingId'] as String?,
      source: (reading?['source'] ??
              moistureSnap?.source ??
              phSnap?.source ??
              'manual')
          .toString(),
      deviceId: reading?['deviceId'] as String?,
      soilMoisturePct:
          moistureSnap?.value ?? (reading?['soilMoisturePct'] as num?)?.toDouble(),
      soilPh: phSnap?.value ?? (reading?['soilPh'] as num?)?.toDouble(),
      recordedAt: reading?['recordedAt']?.toString() ??
          moistureSnap?.recordedAt ??
          phSnap?.recordedAt,
      ageMinutes: ageMins,
      expired: isExpired,
      moisture: moistureSnap,
      ph: phSnap,
    );
  }
}
