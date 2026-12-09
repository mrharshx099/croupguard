import 'package:flutter/material.dart';
import 'package:provider/provider.dart';

import '../core/utils/date_time_utils.dart';
import '../l10n/app_localizations.dart';
import '../l10n/localized_risk_text.dart';
import '../state/app_state.dart';
import '../widgets/risk_badge.dart';
import '../widgets/trend_chart.dart';
import 'why_risk_screen.dart';

class HistoryScreen extends StatelessWidget {
  const HistoryScreen({super.key});

  @override
  Widget build(BuildContext context) {
    final l10n = AppLocalizations.of(context)!;
    final state = context.watch<AppState>();
    final items = state.assessmentsHistory;

    return ListView(
      padding: const EdgeInsets.all(16),
      children: [
        Card(
          child: Padding(
            padding: const EdgeInsets.all(16),
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Text(
                  l10n.history,
                  style: Theme.of(context).textTheme.titleLarge,
                ),
                const SizedBox(height: 12),
                RiskTrendChart(assessments: items),
              ],
            ),
          ),
        ),
        const SizedBox(height: 12),
        if (items.isEmpty)
          Card(
            child: Padding(
              padding: const EdgeInsets.all(16),
              child: Text(l10n.noAssessmentsYet),
            ),
          )
        else
          ...items.map(
            (assessment) => Card(
              margin: const EdgeInsets.only(bottom: 10),
              child: Padding(
                padding: const EdgeInsets.all(14),
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    Row(
                      mainAxisAlignment: MainAxisAlignment.spaceBetween,
                      children: [
                        Expanded(
                          child: Text(
                            '${LocalizedRiskText.cropName(l10n, assessment.crop)} • ${l10n.stageLabel}: ${LocalizedRiskText.stageName(l10n, assessment.cropStage)}',
                            style: const TextStyle(fontWeight: FontWeight.bold),
                          ),
                        ),
                        RiskBadge(level: assessment.highestLevel, score: null),
                      ],
                    ),
                    const SizedBox(height: 4),
                    Text(
                      assessment.createdAt != null
                          ? formatIstTimestamp(assessment.createdAt)
                          : '',
                      style: Theme.of(context).textTheme.bodySmall,
                    ),
                    if (assessment.leafImageId != null) ...[
                      const SizedBox(height: 6),
                      Chip(
                        avatar: const Icon(Icons.photo_camera_back, size: 16),
                        label: Text(l10n.leafPhotoSavedBadge),
                      ),
                    ],
                    const Divider(),
                    ...assessment.results.map(
                      (r) => ListTile(
                        dense: true,
                        contentPadding: EdgeInsets.zero,
                        title: Text(
                          LocalizedRiskText.diseaseName(l10n, r.diseaseId),
                        ),
                        trailing: RiskBadge(level: r.level, score: r.score),
                        onTap: () => Navigator.of(context).push(
                          MaterialPageRoute(
                            builder: (_) => WhyRiskScreen(result: r),
                          ),
                        ),
                      ),
                    ),
                  ],
                ),
              ),
            ),
          ),
      ],
    );
  }
}
