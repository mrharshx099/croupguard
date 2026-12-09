import 'package:flutter/material.dart';
import 'package:provider/provider.dart';

import '../core/utils/date_time_utils.dart';
import '../l10n/app_localizations.dart';
import '../l10n/localized_risk_text.dart';
import '../state/app_state.dart';

class AlertsScreen extends StatelessWidget {
  const AlertsScreen({super.key});

  @override
  Widget build(BuildContext context) {
    final l10n = AppLocalizations.of(context)!;
    final state = context.watch<AppState>();
    final farm = state.selectedFarm;
    final alerts = state.alerts;

    if (farm == null) {
      return Center(child: Text(l10n.noFarmsYet));
    }

    if (alerts.isEmpty) {
      return Center(
        child: Padding(
          padding: const EdgeInsets.all(24),
          child: Column(
            mainAxisSize: MainAxisSize.min,
            children: [
              const Icon(Icons.notifications_none, size: 54, color: Colors.grey),
              const SizedBox(height: 12),
              Text(l10n.noAlertsYet, textAlign: TextAlign.center),
            ],
          ),
        ),
      );
    }

    return ListView.builder(
      padding: const EdgeInsets.all(16),
      itemCount: alerts.length,
      itemBuilder: (ctx, i) {
        final alert = alerts[i];
        final diseaseTitle =
            LocalizedRiskText.diseaseName(l10n, alert.diseaseId);
        return Card(
          margin: const EdgeInsets.only(bottom: 10),
          child: ListTile(
            leading: Icon(
              Icons.dangerous,
              color: alert.read ? Colors.grey : Colors.red.shade700,
              size: 32,
            ),
            title: Text(
              '$diseaseTitle • ${alert.score?.toStringAsFixed(0) ?? '--'}/100',
              style: TextStyle(
                fontWeight: alert.read ? FontWeight.normal : FontWeight.bold,
              ),
            ),
            subtitle: Text(
              l10n.sentLabel(
                alert.sentAt != null ? formatIstTimestamp(alert.sentAt) : '',
              ),
            ),
            trailing: alert.read
                ? const Icon(Icons.done_all, color: Colors.green)
                : TextButton(
                    onPressed: () =>
                        state.markAlertRead(farm.farmId, alert.alertId),
                    child: Text(l10n.markRead),
                  ),
          ),
        );
      },
    );
  }
}
