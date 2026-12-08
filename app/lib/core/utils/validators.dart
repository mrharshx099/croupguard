import '../../l10n/app_localizations.dart';

/// Input validators matching backend FastAPI constraints (soil & NPK only).
class InputValidators {
  static String? optionalRange(
    String? raw, {
    required double min,
    required double max,
    required String label,
    AppLocalizations? l10n,
  }) {
    if (raw == null || raw.trim().isEmpty) return null;
    final parsed = double.tryParse(raw.trim());
    if (parsed == null) {
      return l10n != null
          ? l10n.invalidNumberError(label)
          : '$label must be a valid number.';
    }
    if (parsed < min || parsed > max) {
      return l10n != null
          ? l10n.rangeValidationError(label, min.toString(), max.toString())
          : '$label must be between $min and $max.';
    }
    return null;
  }

  static String? validatePh(String? raw, {AppLocalizations? l10n}) =>
      optionalRange(
        raw,
        min: 0,
        max: 14,
        label: l10n?.paramSoilPh ?? 'Soil pH',
        l10n: l10n,
      );

  static String? validateMoisture(String? raw, {AppLocalizations? l10n}) =>
      optionalRange(
        raw,
        min: 0,
        max: 100,
        label: l10n?.paramSoilMoisture ?? 'Soil moisture',
        l10n: l10n,
      );

  static String? validateNpk(
    String? raw,
    String nutrient, {
    double max = 2000,
    AppLocalizations? l10n,
  }) =>
      optionalRange(raw, min: 0, max: max, label: nutrient, l10n: l10n);
}
