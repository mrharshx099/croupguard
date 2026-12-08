import 'package:flutter/material.dart';

import '../l10n/app_localizations.dart';
import '../l10n/localized_risk_text.dart';
import '../models/assessment_model.dart';
import 'risk_badge.dart';

class DiseaseRiskCard extends StatelessWidget {
  final DiseaseRiskModel result;
  final VoidCallback onWhyTap;

  const DiseaseRiskCard({
    super.key,
    required this.result,
    required this.onWhyTap,
  });

  @override
  Widget build(BuildContext context) {
    final l10n = AppLocalizations.of(context)!;
    final theme = Theme.of(context);
    final diseaseName = LocalizedRiskText.diseaseName(l10n, result.diseaseId);
    final summaryText = LocalizedRiskText.diseaseSummary(l10n, result);

    return Card(
      margin: const EdgeInsets.only(bottom: 14),
      child: Padding(
        padding: const EdgeInsets.all(16),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            Row(
              children: [
                Expanded(
                  child: Text(
                    diseaseName,
                    style: theme.textTheme.titleLarge?.copyWith(
                      fontWeight: FontWeight.bold,
                    ),
                  ),
                ),
              ],
            ),
            const SizedBox(height: 10),
            RiskBadge(level: result.level, score: result.score),
            if (result.isNotConfigured) ...[
              const SizedBox(height: 8),
              Chip(
                avatar: const Icon(Icons.tune, size: 18),
                label: Text(l10n.notConfiguredBadge),
              ),
            ],
            if (!result.verifiedRule) ...[
              const SizedBox(height: 8),
              Container(
                padding: const EdgeInsets.all(10),
                decoration: BoxDecoration(
                  color: Colors.amber.shade50,
                  borderRadius: BorderRadius.circular(10),
                  border: Border.all(color: Colors.amber.shade700),
                ),
                child: Row(
                  children: [
                    Icon(Icons.info_outline, color: Colors.amber.shade900),
                    const SizedBox(width: 8),
                    Expanded(
                      child: Text(
                        l10n.unverifiedWarning,
                        style: TextStyle(
                          color: Colors.amber.shade900,
                          fontSize: 13,
                        ),
                      ),
                    ),
                  ],
                ),
              ),
            ],
            const SizedBox(height: 10),
            Text(
              result.level == 'insufficient_data'
                  ? '$summaryText\n${l10n.notEnoughDataExplain}'
                  : summaryText,
              style: theme.textTheme.bodyMedium,
            ),
            const SizedBox(height: 8),
            Text(
              '${l10n.dataCompleteness}: ${result.dataCompletenessPct.toStringAsFixed(0)}%',
              style: theme.textTheme.bodySmall?.copyWith(
                color: Colors.grey.shade700,
              ),
            ),
            const SizedBox(height: 12),
            OutlinedButton.icon(
              onPressed: onWhyTap,
              icon: const Icon(Icons.help_center_outlined),
              label: Text(l10n.whyThisRisk),
            ),
          ],
        ),
      ),
    );
  }
}
