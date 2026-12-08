/// Input validators matching backend FastAPI constraints.
class InputValidators {
  static String? optionalRange(
    String? raw, {
    required double min,
    required double max,
    required String label,
  }) {
    if (raw == null || raw.trim().isEmpty) return null;
    final parsed = double.tryParse(raw.trim());
    if (parsed == null) {
      return '$label must be a valid number.';
    }
    if (parsed < min || parsed > max) {
      return '$label must be between $min and $max.';
    }
    return null;
  }

  static String? validatePh(String? raw) =>
      optionalRange(raw, min: 0, max: 14, label: 'Soil pH');

  static String? validateMoisture(String? raw) =>
      optionalRange(raw, min: 0, max: 100, label: 'Soil moisture');

  static String? validateHumidity(String? raw) =>
      optionalRange(raw, min: 0, max: 100, label: 'Air humidity');

  static String? validateTemp(String? raw) =>
      optionalRange(raw, min: -10, max: 65, label: 'Air temperature');

  static String? validateNpk(String? raw, String nutrient, {double max = 2000}) =>
      optionalRange(raw, min: 0, max: max, label: nutrient);
}
