import 'package:flutter/material.dart';
import 'package:provider/provider.dart';

import '../l10n/app_localizations.dart';
import '../l10n/localized_risk_text.dart';
import '../models/assessment_model.dart';
import '../state/app_state.dart';
import '../widgets/risk_badge.dart';

class WhyRiskScreen extends StatelessWidget {
  final DiseaseRiskModel result;

  const WhyRiskScreen({super.key, required this.result});

  String _buildSpeechText(AppLocalizations l10n, String lang) {
    final buffer = StringBuffer();
    buffer.write('${LocalizedRiskText.diseaseSummary(l10n, result)} ');
    if (result.matched.isNotEmpty) {
      buffer.write('${l10n.matchedFactors}: ');
      for (final item in result.matched) {
        buffer.write('${LocalizedRiskText.parameterReason(l10n, item)} ');
      }
    }
    if (result.preventiveActions.isNotEmpty) {
      buffer.write('${l10n.preventiveActions}: ');
      for (final action in result.preventiveActions) {
        buffer.write('${action.textForLanguage(lang)} ');
      }
    }
    return buffer.toString();
  }

  Widget _buildParamSection(
    BuildContext context, {
    required String title,
    required IconData icon,
    required Color color,
    required List<ParameterEvalModel> items,
  }) {
    if (items.isEmpty) return const SizedBox.shrink();
    final l10n = AppLocalizations.of(context)!;

    return Card(
      margin: const EdgeInsets.only(bottom: 12),
      child: Padding(
        padding: const EdgeInsets.all(14),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            Row(
              children: [
                Icon(icon, color: color),
                const SizedBox(width: 8),
                Expanded(
                  child: Text(
                    '$title (${items.length})',
                    style: Theme.of(context).textTheme.titleMedium?.copyWith(
                          fontWeight: FontWeight.bold,
                        ),
                  ),
                ),
              ],
            ),
            const Divider(),
            ...items.map(
              (item) => Padding(
                padding: const EdgeInsets.symmetric(vertical: 6),
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    Text(
                      LocalizedRiskText.parameterLabel(l10n, item.key),
                      style: const TextStyle(fontWeight: FontWeight.w600),
                    ),
                    const SizedBox(height: 2),
                    Text(LocalizedRiskText.parameterReason(l10n, item)),
                  ],
                ),
              ),
            ),
          ],
        ),
      ),
    );
  }

  @override
  Widget build(BuildContext context) {
    final l10n = AppLocalizations.of(context)!;
    final state = context.watch<AppState>();
    final diseaseTitle = LocalizedRiskText.diseaseName(l10n, result.diseaseId);
    final summaryText = LocalizedRiskText.diseaseSummary(l10n, result);

    return Scaffold(
      appBar: AppBar(title: Text(l10n.whyThisRisk)),
      body: ListView(
        padding: const EdgeInsets.all(16),
        children: [
          Text(
            diseaseTitle,
            style: Theme.of(context).textTheme.headlineSmall?.copyWith(
                  fontWeight: FontWeight.bold,
                ),
          ),
          const SizedBox(height: 10),
          Align(
            alignment: Alignment.centerLeft,
            child: RiskBadge(level: result.level, score: result.score),
          ),
          const SizedBox(height: 12),
          FilledButton.icon(
            onPressed: () {
              if (state.isSpeaking) {
                state.stopSpeaking();
              } else {
                state.speakText(_buildSpeechText(l10n, state.languageCode));
              }
            },
            icon: Icon(state.isSpeaking ? Icons.stop : Icons.volume_up),
            label: Text(state.isSpeaking ? l10n.stopReading : l10n.readAloud),
          ),
          const SizedBox(height: 12),
          if (!result.verifiedRule)
            Container(
              margin: const EdgeInsets.only(bottom: 12),
              padding: const EdgeInsets.all(12),
              decoration: BoxDecoration(
                color: Colors.amber.shade50,
                borderRadius: BorderRadius.circular(12),
                border: Border.all(color: Colors.amber.shade700),
              ),
              child: Text(l10n.unverifiedWarning),
            ),
          Card(
            margin: const EdgeInsets.only(bottom: 12),
            child: Padding(
              padding: const EdgeInsets.all(14),
              child: Text(
                result.level == 'insufficient_data'
                    ? '$summaryText\n\n${l10n.notEnoughDataExplain}'
                    : summaryText,
              ),
            ),
          ),
          _buildParamSection(
            context,
            title: l10n.matchedFactors,
            icon: Icons.warning_amber,
            color: Colors.red.shade700,
            items: result.matched,
          ),
          _buildParamSection(
            context,
            title: l10n.unmatchedFactors,
            icon: Icons.check_circle_outline,
            color: Colors.green.shade700,
            items: result.unmatched,
          ),
          _buildParamSection(
            context,
            title: l10n.missingFactors,
            icon: Icons.help_outline,
            color: Colors.blueGrey,
            items: result.missing,
          ),
          _buildParamSection(
            context,
            title: l10n.notConfiguredFactors,
            icon: Icons.tune,
            color: Colors.grey.shade700,
            items: result.notConfigured,
          ),
          Card(
            child: Padding(
              padding: const EdgeInsets.all(14),
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  Row(
                    children: [
                      const Icon(Icons.medical_services_outlined),
                      const SizedBox(width: 8),
                      Text(
                        l10n.preventiveActions,
                        style: Theme.of(context).textTheme.titleMedium?.copyWith(
                              fontWeight: FontWeight.bold,
                            ),
                      ),
                    ],
                  ),
                  const Divider(),
                  if (result.preventiveActions.isEmpty)
                    Text(l10n.noPreventiveActions)
                  else
                    ...result.preventiveActions.map(
                      (a) => Padding(
                        padding: const EdgeInsets.symmetric(vertical: 4),
                        child: Row(
                          crossAxisAlignment: CrossAxisAlignment.start,
                          children: [
                            const Text('• '),
                            Expanded(
                              child: Text(
                                a.textForLanguage(state.languageCode),
                              ),
                            ),
                          ],
                        ),
                      ),
                    ),
                  if (result.source.isNotEmpty) ...[
                    const SizedBox(height: 8),
                    Text(
                      l10n.sourceLabel(result.source),
                      style: Theme.of(context).textTheme.bodySmall,
                    ),
                  ],
                ],
              ),
            ),
          ),
        ],
      ),
    );
  }
}
