import '../models/assessment_model.dart';
import 'app_localizations.dart';

/// Translates backend codes (`diseaseId`, `parameter.key`, `level`, `status`)
/// into localized strings built from `.arb` translations.
class LocalizedRiskText {
  static String cropName(AppLocalizations l10n, String crop) {
    switch (crop) {
      case 'cotton':
        return l10n.cropCotton;
      case 'onion':
        return l10n.cropOnion;
      case 'turmeric':
        return l10n.cropTurmeric;
      case 'groundnut':
        return l10n.cropGroundnut;
      default:
        return crop;
    }
  }

  static String diseaseName(AppLocalizations l10n, String diseaseId) {
    switch (diseaseId) {
      case 'bacterial_blight':
        return l10n.diseaseBacterialBlight;
      case 'alternaria_leaf_spot':
        return l10n.diseaseAlternariaLeafSpot;
      case 'purple_blotch':
        return l10n.diseasePurpleBlotch;
      case 'stemphylium_blight':
        return l10n.diseaseStemphyliumBlight;
      case 'leaf_blotch':
        return l10n.diseaseLeafBlotch;
      case 'rhizome_rot':
        return l10n.diseaseRhizomeRot;
      case 'early_leaf_spot':
        return l10n.diseaseEarlyLeafSpot;
      case 'late_leaf_spot':
        return l10n.diseaseLateLeafSpot;
      case 'rust':
        return l10n.diseaseRust;
      default:
        return diseaseId;
    }
  }

  static String parameterLabel(AppLocalizations l10n, String key) {
    switch (key) {
      case 'air_temp_c':
        return l10n.paramAirTemp;
      case 'air_humidity_pct':
        return l10n.paramAirHumidity;
      case 'rain_24h_mm':
        return l10n.paramRain24h;
      case 'forecast_max_humidity_pct':
        return l10n.paramForecastHumidity;
      case 'forecast_rain_mm':
        return l10n.paramForecastRain;
      case 'soil_moisture_pct':
        return l10n.paramSoilMoisture;
      case 'soil_ph':
        return l10n.paramSoilPh;
      case 'soil_n':
        return l10n.paramSoilN;
      case 'soil_p':
        return l10n.paramSoilP;
      case 'soil_k':
        return l10n.paramSoilK;
      case 'crop_stage':
        return l10n.paramCropStage;
      case 'leaf_disease_match':
        return l10n.paramLeafMatch;
      case 'pest_whitefly':
        return l10n.pestWhitefly;
      case 'pest_bollworm':
        return l10n.pestBollworm;
      case 'pest_jassid':
        return l10n.pestJassid;
      case 'pest_thrips':
        return l10n.pestThrips;
      case 'pest_caterpillar':
        return l10n.pestCaterpillar;
      case 'pest_rhizome_fly':
        return l10n.pestRhizomeFly;
      case 'pest_shoot_borer':
        return l10n.pestShootBorer;
      case 'pest_aphid':
        return l10n.pestAphid;
      case 'pest_leaf_miner':
        return l10n.pestLeafMiner;
      default:
        return key;
    }
  }

  static String riskLevelLabel(AppLocalizations l10n, String level) {
    switch (level) {
      case 'high':
        return l10n.riskHigh;
      case 'medium':
        return l10n.riskMedium;
      case 'low':
        return l10n.riskLow;
      default:
        return l10n.riskInsufficient;
    }
  }

  static String stageName(AppLocalizations l10n, String? stage) {
    switch (stage) {
      case 'pre_sowing':
        return l10n.stagePreSowing;
      case 'establishment':
        return l10n.stageEstablishment;
      case 'vegetative':
        return l10n.stageVegetative;
      case 'reproductive':
        return l10n.stageReproductive;
      case 'maturity':
        return l10n.stageMaturity;
      default:
        return '--';
    }
  }

  static String soilSourceLabel(AppLocalizations l10n, String? source) {
    switch (source) {
      case 'esp32':
        return l10n.sourceSoilSensor;
      case 'simulated':
        return l10n.sourceSimulated;
      default:
        return l10n.sourceManual;
    }
  }

  static String formatCategoryToken(AppLocalizations l10n, String token) {
    switch (token.toLowerCase()) {
      case 'none':
        return l10n.pestNone;
      case 'low':
        return l10n.pestLow;
      case 'high':
        return l10n.pestHigh;
      case 'pre_sowing':
        return l10n.stagePreSowing;
      case 'establishment':
        return l10n.stageEstablishment;
      case 'vegetative':
        return l10n.stageVegetative;
      case 'reproductive':
        return l10n.stageReproductive;
      case 'maturity':
        return l10n.stageMaturity;
      default:
        return diseaseName(l10n, token);
    }
  }

  static String formatExpected(AppLocalizations l10n, ParameterEvalModel item) {
    final unitSuffix = item.unit.isNotEmpty ? ' ${item.unit}' : '';
    if (item.paramType == 'numeric') {
      if (item.minValue != null && item.maxValue != null) {
        return '${item.minValue} - ${item.maxValue}$unitSuffix';
      }
      if (item.minValue != null) return '>= ${item.minValue}$unitSuffix';
      if (item.maxValue != null) return '<= ${item.maxValue}$unitSuffix';
      return l10n.notConfiguredBadge;
    }
    if (item.favourableValues.isEmpty) return l10n.notConfiguredBadge;
    return item.favourableValues
        .map((v) => formatCategoryToken(l10n, v))
        .join(', ');
  }

  static String formatActual(AppLocalizations l10n, ParameterEvalModel item) {
    final raw = item.actualValue;
    if (raw == null) return '--';
    if (item.paramType == 'categorical') {
      return formatCategoryToken(l10n, raw.toString());
    }
    return item.unit.isNotEmpty ? '$raw ${item.unit}' : raw.toString();
  }

  static String parameterReason(
    AppLocalizations l10n,
    ParameterEvalModel item,
  ) {
    final label = parameterLabel(l10n, item.key);
    switch (item.status) {
      case 'matched':
        return l10n.paramMatchedReason(
          label,
          formatActual(l10n, item),
          formatExpected(l10n, item),
        );
      case 'unmatched':
        return l10n.paramUnmatchedReason(
          label,
          formatActual(l10n, item),
          formatExpected(l10n, item),
        );
      case 'missing':
        return l10n.paramMissingReason(label);
      default:
        return l10n.paramNotConfiguredReason(label);
    }
  }

  static String diseaseSummary(AppLocalizations l10n, DiseaseRiskModel result) {
    final name = diseaseName(l10n, result.diseaseId);
    if (result.isNotConfigured) {
      return l10n.noRulesConfiguredSummaryText(name);
    }
    final completeness = result.dataCompletenessPct.toStringAsFixed(0);
    if (result.level == 'insufficient_data' || result.score == null) {
      return l10n.insufficientSummaryText(name, completeness);
    }
    return l10n.riskSummaryText(
      name,
      riskLevelLabel(l10n, result.level),
      result.score!.toStringAsFixed(0),
      result.matched.length,
      result.unmatched.length,
      completeness,
    );
  }
}
