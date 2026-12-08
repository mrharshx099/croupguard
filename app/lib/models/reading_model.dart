class SensorReadingModel {
  final String? readingId;
  final String source;
  final String? deviceId;
  final double? airTempC;
  final double? airHumidityPct;
  final double? soilMoisturePct;
  final double? soilPh;
  final String? recordedAt;
  final double? ageMinutes;

  const SensorReadingModel({
    this.readingId,
    required this.source,
    this.deviceId,
    this.airTempC,
    this.airHumidityPct,
    this.soilMoisturePct,
    this.soilPh,
    this.recordedAt,
    this.ageMinutes,
  });

  factory SensorReadingModel.fromLatestResponse(Map<String, dynamic> json) {
    final reading = json['reading'] as Map<String, dynamic>?;
    if (reading == null) {
      throw const FormatException('No reading present');
    }
    return SensorReadingModel(
      readingId: reading['readingId'] as String?,
      source: (reading['source'] ?? 'manual') as String,
      deviceId: reading['deviceId'] as String?,
      airTempC: (reading['airTempC'] as num?)?.toDouble(),
      airHumidityPct: (reading['airHumidityPct'] as num?)?.toDouble(),
      soilMoisturePct: (reading['soilMoisturePct'] as num?)?.toDouble(),
      soilPh: (reading['soilPh'] as num?)?.toDouble(),
      recordedAt: reading['recordedAt']?.toString(),
      ageMinutes: (json['ageMinutes'] as num?)?.toDouble(),
    );
  }
}
