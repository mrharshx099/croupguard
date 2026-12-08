class AlertModel {
  final String alertId;
  final String assessmentId;
  final String diseaseId;
  final String ruleId;
  final bool verifiedRule;
  final double? score;
  final String level;
  final String? sentAt;
  final bool read;

  const AlertModel({
    required this.alertId,
    required this.assessmentId,
    required this.diseaseId,
    required this.ruleId,
    required this.verifiedRule,
    required this.score,
    required this.level,
    this.sentAt,
    this.read = false,
  });

  factory AlertModel.fromJson(Map<String, dynamic> json) {
    return AlertModel(
      alertId: (json['alertId'] ?? '') as String,
      assessmentId: (json['assessmentId'] ?? '') as String,
      diseaseId: (json['diseaseId'] ?? '') as String,
      ruleId: (json['ruleId'] ?? '') as String,
      verifiedRule: (json['verifiedRule'] as bool?) ?? false,
      score: (json['score'] as num?)?.toDouble(),
      level: (json['level'] ?? 'high') as String,
      sentAt: json['sentAt']?.toString(),
      read: (json['read'] as bool?) ?? false,
    );
  }
}
