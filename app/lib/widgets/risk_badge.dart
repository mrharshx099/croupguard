import 'package:flutter/material.dart';

import '../core/theme/app_theme.dart';
import '../l10n/app_localizations.dart';

class RiskBadge extends StatelessWidget {
  final String level;
  final double? score;

  const RiskBadge({
    super.key,
    required this.level,
    required this.score,
  });

  @override
  Widget build(BuildContext context) {
    final l10n = AppLocalizations.of(context)!;

    late final Color color;
    late final IconData icon;
    late final String label;

    switch (level) {
      case 'high':
        color = AppTheme.highRiskColor;
        icon = Icons.dangerous;
        label = l10n.riskHigh;
        break;
      case 'medium':
        color = AppTheme.mediumRiskColor;
        icon = Icons.warning_amber_rounded;
        label = l10n.riskMedium;
        break;
      case 'low':
        color = AppTheme.lowRiskColor;
        icon = Icons.check_circle;
        label = l10n.riskLow;
        break;
      default:
        color = AppTheme.insufficientColor;
        icon = Icons.help_outline;
        label = l10n.riskInsufficient;
        break;
    }

    final scoreText = score != null ? ' • ${score!.toStringAsFixed(0)}/100' : '';

    return Container(
      padding: const EdgeInsets.symmetric(horizontal: 12, vertical: 8),
      decoration: BoxDecoration(
        color: color.withValues(alpha: 0.12),
        borderRadius: BorderRadius.circular(12),
        border: Border.all(color: color, width: 1.5),
      ),
      child: Row(
        mainAxisSize: MainAxisSize.min,
        children: [
          Icon(icon, color: color, size: 22),
          const SizedBox(width: 8),
          Text(
            '$label$scoreText',
            style: TextStyle(
              color: color,
              fontWeight: FontWeight.bold,
              fontSize: 14,
            ),
          ),
        ],
      ),
    );
  }
}
