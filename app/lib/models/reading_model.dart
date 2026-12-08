class SensorReadingModel {
  final String? readingId;
  final String source; // esp32 | manual | simulated
  final String? deviceId;
  final double? soilMoisturePct;
  final double? soilPh;
  final String? recordedAt;
  final double? ageMinutes;
  final bool expired;

  const SensorReadingModel({
    this.readingId,
    required this.source,
    this.deviceId,
    this.soilMoisturePct,
    this.soilPh,
    this.recordedAt,
    this.ageMinutes,
    this.expired = false,
  });

  String get sourceDisplayLabel {
    switch (source) {
      case 'esp32':
        return 'Soil sensor';
      case 'simulated':
        return 'Simulated';
      default:
        return 'Manual';
    }
  }

  factory SensorReadingModel.fromLatestResponse(Map<String, dynamic> json) {
    final reading = json['reading'] as Map<String, dynamic>?;
    if (reading == null) {
      throw const FormatException('No reading present');
    }
    final ageMins = (json['ageMinutes'] as num?)?.toDouble();
    final isExpired =
        (json['expired'] as bool?) ?? (ageMins != null && ageMins > 24 * 60);
    return SensorReadingModel(
      readingId: reading['readingId'] as String?,
      source: (reading['source'] ?? 'manual') as String,
      deviceId: reading['deviceId'] as String?,
      soilMoisturePct: (reading['soilMoisturePct'] as num?)?.toDouble(),
      soilPh: (reading['soilPh'] as num?)?.toDouble(),
      recordedAt: reading['recordedAt']?.toString(),
      ageMinutes: ageMins,
      expired: isExpired,
    );
  }
}
