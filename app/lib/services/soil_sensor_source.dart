import 'dart:math';

/// Normalized soil-only sample (no temperature or humidity).
class SoilSample {
  final double soilMoisturePct;
  final double soilPh;
  final DateTime recordedAt;

  const SoilSample({
    required this.soilMoisturePct,
    required this.soilPh,
    required this.recordedAt,
  });
}

/// Interface shared by simulated soil readings and hardware-backed sensor reads.
abstract class SoilSensorInterface {
  String get sourceType;
  Future<SoilSample> readSoil();
}

/// Generates realistic Maharashtra soil moisture (%) and pH (0-14) readings
/// for hardware-free demos, using the exact same backend ingest pipeline.
class SimulatedSoilSensor implements SoilSensorInterface {
  final Random _random;

  SimulatedSoilSensor({Random? random}) : _random = random ?? Random();

  @override
  String get sourceType => 'simulated';

  @override
  Future<SoilSample> readSoil() async {
    final moisture = 35.0 + _random.nextDouble() * 45.0; // 35.0% - 80.0%
    final ph = 5.6 + _random.nextDouble() * 2.4; // 5.6 - 8.0 pH
    return SoilSample(
      soilMoisturePct: double.parse(moisture.toStringAsFixed(1)),
      soilPh: double.parse(ph.toStringAsFixed(2)),
      recordedAt: DateTime.now().toUtc(),
    );
  }
}
