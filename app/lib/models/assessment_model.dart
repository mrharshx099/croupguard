class ParameterEvalModel {
  final String key;
  final String status;
  final dynamic actualValue;
  final String unit;
  final double? weight;
  final String paramType;
  final double? minValue;
  final double? maxValue;
  final List<String> favourableValues;

  const ParameterEvalModel({
    required this.key,
    required this.status,
    required this.actualValue,
    required this.unit,
    required this.weight,
    required this.paramType,
    this.minValue,
    this.maxValue,
    this.favourableValues = const [],
  });

  factory ParameterEvalModel.fromJson(Map<String, dynamic> json) {
    final rawFav = json['favourable_values'] as List<dynamic>? ?? const [];
    return ParameterEvalModel(
      key: (json['key'] ?? '') as String,
      status: (json['status'] ?? '') as String,
      actualValue: json['actual_value'],
      unit: (json['unit'] ?? '') as String,
      weight: (json['weight'] as num?)?.toDouble(),
      paramType: (json['param_type'] ?? 'numeric') as String,
      minValue: (json['min_value'] as num?)?.toDouble(),
      maxValue: (json['max_value'] as num?)?.toDouble(),
      favourableValues: rawFav.map((e) => e.toString()).toList(),
    );
  }

  Map<String, dynamic> toJson() => {
        'key': key,
        'status': status,
        'actual_value': actualValue,
        'unit': unit,
        'weight': weight,
        'param_type': paramType,
        'min_value': minValue,
        'max_value': maxValue,
        'favourable_values': favourableValues,
      };
}

class LocalizedActionModel {
  final int order;
  final String en;
  final String mr;
  final String hi;
  final String source;
  final bool verified;

  const LocalizedActionModel({
    required this.order,
    required this.en,
    required this.mr,
    required this.hi,
    this.source = '',
    this.verified = false,
  });

  String textForLanguage(String lang) {
    switch (lang) {
      case 'mr':
        return mr.isNotEmpty ? mr : en;
      case 'hi':
        return hi.isNotEmpty ? hi : en;
      default:
        return en;
    }
  }

  factory LocalizedActionModel.fromJson(dynamic json) {
    if (json is String) {
      return LocalizedActionModel(order: 1, en: json, mr: json, hi: json);
    }
    final map = json as Map<String, dynamic>;
    return LocalizedActionModel(
      order: (map['order'] as num?)?.toInt() ?? 1,
      en: (map['en'] ?? '') as String,
      mr: (map['mr'] ?? '') as String,
      hi: (map['hi'] ?? '') as String,
      source: (map['source'] ?? '') as String,
      verified: (map['verified'] as bool?) ?? false,
    );
  }

  Map<String, dynamic> toJson() => {
        'order': order,
        'en': en,
        'mr': mr,
        'hi': hi,
        'source': source,
        'verified': verified,
      };
}

class DiseaseRiskModel {
  final String ruleId;
  final String crop;
  final String diseaseId;
  final double? score;
  final String level; // low | medium | high | insufficient_data
  final double dataCompletenessPct;
  final double availableWeight;
  final double totalConfiguredWeight;
  final bool verifiedRule;
  final String source;
  final List<ParameterEvalModel> matched;
  final List<ParameterEvalModel> unmatched;
  final List<ParameterEvalModel> missing;
  final List<ParameterEvalModel> notConfigured;
  final List<LocalizedActionModel> preventiveActions;

  const DiseaseRiskModel({
    required this.ruleId,
    required this.crop,
    required this.diseaseId,
    required this.score,
    required this.level,
    required this.dataCompletenessPct,
    required this.availableWeight,
    required this.totalConfiguredWeight,
    required this.verifiedRule,
    required this.source,
    required this.matched,
    required this.unmatched,
    required this.missing,
    required this.notConfigured,
    required this.preventiveActions,
  });

  bool get isNotConfigured => totalConfiguredWeight <= 0;

  factory DiseaseRiskModel.fromJson(Map<String, dynamic> json) {
    List<ParameterEvalModel> parseList(String key) {
      final raw = json[key] as List<dynamic>? ?? const [];
      return raw
          .map((e) => ParameterEvalModel.fromJson(e as Map<String, dynamic>))
          .toList();
    }

    final rawActions =
        (json['preventive_actions_localized'] as List<dynamic>?) ??
            (json['preventive_actions'] as List<dynamic>?) ??
            const [];
    return DiseaseRiskModel(
      ruleId: (json['rule_id'] ?? '') as String,
      crop: (json['crop'] ?? '') as String,
      diseaseId: (json['disease_id'] ?? '') as String,
      score: (json['score'] as num?)?.toDouble(),
      level: (json['level'] ?? 'insufficient_data') as String,
      dataCompletenessPct:
          (json['data_completeness_pct'] as num?)?.toDouble() ?? 0.0,
      availableWeight: (json['available_weight'] as num?)?.toDouble() ?? 0.0,
      totalConfiguredWeight:
          (json['total_configured_weight'] as num?)?.toDouble() ?? 0.0,
      verifiedRule: (json['verified_rule'] as bool?) ?? false,
      source: (json['source'] ?? '') as String,
      matched: parseList('matched'),
      unmatched: parseList('unmatched'),
      missing: parseList('missing'),
      notConfigured: parseList('not_configured'),
      preventiveActions:
          rawActions.map(LocalizedActionModel.fromJson).toList(),
    );
  }

  Map<String, dynamic> toJson() => {
        'rule_id': ruleId,
        'crop': crop,
        'disease_id': diseaseId,
        'score': score,
        'level': level,
        'data_completeness_pct': dataCompletenessPct,
        'available_weight': availableWeight,
        'total_configured_weight': totalConfiguredWeight,
        'verified_rule': verifiedRule,
        'source': source,
        'matched': matched.map((e) => e.toJson()).toList(),
        'unmatched': unmatched.map((e) => e.toJson()).toList(),
        'missing': missing.map((e) => e.toJson()).toList(),
        'not_configured': notConfigured.map((e) => e.toJson()).toList(),
        'preventive_actions_localized':
            preventiveActions.map((e) => e.toJson()).toList(),
      };
}

class AssessmentModel {
  final String assessmentId;
  final String crop;
  final String? cropStage;
  final String? leafImageId;
  final Map<String, dynamic> weatherSnapshot;
  final Map<String, dynamic> sensorSnapshot;
  final List<DiseaseRiskModel> results;
  final String highestLevel;
  final String? createdAt;
  final int alertsTriggered;
  final bool fromOfflineCache;

  const AssessmentModel({
    required this.assessmentId,
    required this.crop,
    required this.cropStage,
    this.leafImageId,
    required this.weatherSnapshot,
    required this.sensorSnapshot,
    required this.results,
    required this.highestLevel,
    this.createdAt,
    this.alertsTriggered = 0,
    this.fromOfflineCache = false,
  });

  AssessmentModel copyWith({bool? fromOfflineCache}) {
    return AssessmentModel(
      assessmentId: assessmentId,
      crop: crop,
      cropStage: cropStage,
      leafImageId: leafImageId,
      weatherSnapshot: weatherSnapshot,
      sensorSnapshot: sensorSnapshot,
      results: results,
      highestLevel: highestLevel,
      createdAt: createdAt,
      alertsTriggered: alertsTriggered,
      fromOfflineCache: fromOfflineCache ?? this.fromOfflineCache,
    );
  }

  factory AssessmentModel.fromJson(
    Map<String, dynamic> json, {
    bool fromOfflineCache = false,
  }) {
    final rawResults = json['results'] as List<dynamic>? ?? const [];
    return AssessmentModel(
      assessmentId: (json['assessmentId'] ?? '') as String,
      crop: (json['crop'] ?? '') as String,
      cropStage: json['cropStage'] as String?,
      leafImageId: json['leafImageId'] as String?,
      weatherSnapshot:
          (json['weatherSnapshot'] as Map<String, dynamic>?) ?? const {},
      sensorSnapshot:
          (json['sensorSnapshot'] as Map<String, dynamic>?) ?? const {},
      results: rawResults
          .map((e) => DiseaseRiskModel.fromJson(e as Map<String, dynamic>))
          .toList(),
      highestLevel: (json['highestLevel'] ?? 'insufficient_data') as String,
      createdAt: json['createdAt']?.toString(),
      alertsTriggered: (json['alertsTriggered'] as num?)?.toInt() ?? 0,
      fromOfflineCache: fromOfflineCache,
    );
  }

  Map<String, dynamic> toJson() => {
        'assessmentId': assessmentId,
        'crop': crop,
        'cropStage': cropStage,
        'leafImageId': leafImageId,
        'weatherSnapshot': weatherSnapshot,
        'sensorSnapshot': sensorSnapshot,
        'results': results.map((e) => e.toJson()).toList(),
        'highestLevel': highestLevel,
        'createdAt': createdAt,
        'alertsTriggered': alertsTriggered,
      };
}
