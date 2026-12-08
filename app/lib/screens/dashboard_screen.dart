import 'package:flutter/material.dart';
import 'package:provider/provider.dart';

import '../core/constants/maharashtra_districts.dart';
import '../l10n/app_localizations.dart';
import '../models/farm_model.dart';
import '../state/app_state.dart';
import '../widgets/disease_risk_card.dart';
import 'farm_setup_screen.dart';
import 'leaf_photo_screen.dart';
import 'sensor_pairing_screen.dart';
import 'why_risk_screen.dart';

class DashboardScreen extends StatefulWidget {
  const DashboardScreen({super.key});

  @override
  State<DashboardScreen> createState() => _DashboardScreenState();
}

class _DashboardScreenState extends State<DashboardScreen> {
  final Map<String, String> _pestSelections = {};

  Future<void> _openPestAndAssessDialog(FarmModel farm) async {
    final l10n = AppLocalizations.of(context)!;
    final pests = cropPestsByCrop[farm.crop] ?? const [];
    for (final p in pests) {
      _pestSelections.putIfAbsent(p.key, () => 'none');
    }

    final confirmed = await showModalBottomSheet<bool>(
      context: context,
      isScrollControlled: true,
      builder: (ctx) {
        return StatefulBuilder(
          builder: (ctx, setModalState) {
            return Padding(
              padding: const EdgeInsets.fromLTRB(16, 20, 16, 24),
              child: Column(
                mainAxisSize: MainAxisSize.min,
                crossAxisAlignment: CrossAxisAlignment.stretch,
                children: [
                  Text(
                    l10n.insectActivity,
                    style: Theme.of(ctx).textTheme.titleLarge,
                  ),
                  const SizedBox(height: 12),
                  ...pests.map(
                    (pest) => Padding(
                      padding: const EdgeInsets.only(bottom: 10),
                      child: Column(
                        crossAxisAlignment: CrossAxisAlignment.start,
                        children: [
                          Text(
                            pest.label,
                            style: const TextStyle(fontWeight: FontWeight.w600),
                          ),
                          const SizedBox(height: 4),
                          SegmentedButton<String>(
                            segments: [
                              ButtonSegment(
                                value: 'none',
                                label: Text(l10n.pestNone),
                              ),
                              ButtonSegment(
                                value: 'low',
                                label: Text(l10n.pestLow),
                              ),
                              ButtonSegment(
                                value: 'high',
                                label: Text(l10n.pestHigh),
                              ),
                            ],
                            selected: {_pestSelections[pest.key] ?? 'none'},
                            onSelectionChanged: (val) {
                              setModalState(() {
                                _pestSelections[pest.key] = val.first;
                              });
                            },
                          ),
                        ],
                      ),
                    ),
                  ),
                  const SizedBox(height: 12),
                  FilledButton.icon(
                    onPressed: () => Navigator.of(ctx).pop(true),
                    icon: const Icon(Icons.analytics_outlined),
                    label: Text(l10n.runRiskCheck),
                  ),
                ],
              ),
            );
          },
        );
      },
    );

    if (confirmed == true && mounted) {
      await context.read<AppState>().runRiskCheck(
            farmId: farm.farmId,
            insectReports: Map<String, String>.from(_pestSelections),
          );
    }
  }

  @override
  Widget build(BuildContext context) {
    final l10n = AppLocalizations.of(context)!;
    final state = context.watch<AppState>();
    final farm = state.selectedFarm;

    return RefreshIndicator(
      onRefresh: state.refreshAll,
      child: ListView(
        padding: const EdgeInsets.all(16),
        children: [
          if (state.farms.isEmpty)
            Card(
              child: Padding(
                padding: const EdgeInsets.all(20),
                child: Column(
                  children: [
                    const Icon(Icons.agriculture, size: 54, color: Color(0xFF1B6B3A)),
                    const SizedBox(height: 12),
                    Text(l10n.noFarmsYet, textAlign: TextAlign.center),
                    const SizedBox(height: 16),
                    FilledButton.icon(
                      onPressed: () => Navigator.of(context).push(
                        MaterialPageRoute(builder: (_) => const FarmSetupScreen()),
                      ),
                      icon: const Icon(Icons.add),
                      label: Text(l10n.createFarm),
                    ),
                  ],
                ),
              ),
            )
          else ...[
            Row(
              children: [
                Expanded(
                  child: DropdownButtonFormField<String>(
                    initialValue: farm!.farmId,
                    decoration: const InputDecoration(
                      prefixIcon: Icon(Icons.agriculture),
                    ),
                    items: state.farms
                        .map(
                          (f) => DropdownMenuItem(
                            value: f.farmId,
                            child: Text('${f.name} (${f.crop})'),
                          ),
                        )
                        .toList(),
                    onChanged: (id) {
                      if (id != null) state.selectFarm(id);
                    },
                  ),
                ),
                const SizedBox(width: 8),
                IconButton.filledTonal(
                  tooltip: l10n.createFarm,
                  onPressed: () => Navigator.of(context).push(
                    MaterialPageRoute(builder: (_) => const FarmSetupScreen()),
                  ),
                  icon: const Icon(Icons.add),
                ),
              ],
            ),
            const SizedBox(height: 12),
            Wrap(
              spacing: 8,
              runSpacing: 8,
              children: [
                ActionChip(
                  avatar: const Icon(Icons.edit),
                  label: Text(l10n.editFarm),
                  onPressed: () => Navigator.of(context).push(
                    MaterialPageRoute(
                      builder: (_) => FarmSetupScreen(existingFarm: farm),
                    ),
                  ),
                ),
                ActionChip(
                  avatar: const Icon(Icons.sensors),
                  label: Text(l10n.pairSensor),
                  onPressed: () => Navigator.of(context).push(
                    MaterialPageRoute(
                      builder: (_) => SensorPairingScreen(farm: farm),
                    ),
                  ),
                ),
                ActionChip(
                  avatar: const Icon(Icons.camera_alt),
                  label: Text(l10n.leafPhotoTitle),
                  onPressed: () => Navigator.of(context).push(
                    MaterialPageRoute(
                      builder: (_) => LeafPhotoScreen(farm: farm),
                    ),
                  ),
                ),
              ],
            ),
            const SizedBox(height: 12),
            if (state.latestReading != null)
              Card(
                child: ListTile(
                  leading: const Icon(Icons.water_drop),
                  title: Text(
                    'Moisture: ${state.latestReading!.soilMoisturePct ?? '--'}%  •  pH: ${state.latestReading!.soilPh ?? '--'}',
                  ),
                  subtitle: Text(
                    'Source: ${state.latestReading!.source} • ${state.latestReading!.recordedAt ?? ''}',
                  ),
                ),
              ),
            const SizedBox(height: 12),
            FilledButton.icon(
              onPressed: state.isBusy ? null : () => _openPestAndAssessDialog(farm),
              icon: const Icon(Icons.health_and_safety),
              label: Text(
                state.isBusy ? l10n.checkingRisk : l10n.runRiskCheck,
              ),
            ),
            const SizedBox(height: 14),
            if (state.errorMessage != null)
              Container(
                margin: const EdgeInsets.only(bottom: 12),
                padding: const EdgeInsets.all(12),
                decoration: BoxDecoration(
                  color: Colors.red.shade50,
                  borderRadius: BorderRadius.circular(12),
                  border: Border.all(color: Colors.red.shade400),
                ),
                child: Text(
                  state.errorMessage!,
                  style: TextStyle(color: Colors.red.shade900),
                ),
              ),
            if (state.latestAssessment != null) ...[
              if (state.latestAssessment!.fromOfflineCache)
                Container(
                  margin: const EdgeInsets.only(bottom: 12),
                  padding: const EdgeInsets.all(10),
                  decoration: BoxDecoration(
                    color: Colors.blueGrey.shade50,
                    borderRadius: BorderRadius.circular(10),
                  ),
                  child: Row(
                    children: [
                      const Icon(Icons.cloud_off),
                      const SizedBox(width: 8),
                      Expanded(child: Text(l10n.offlineCachedBanner)),
                    ],
                  ),
                ),
              ...state.latestAssessment!.results.map(
                (result) => DiseaseRiskCard(
                  result: result,
                  onWhyTap: () => Navigator.of(context).push(
                    MaterialPageRoute(
                      builder: (_) => WhyRiskScreen(result: result),
                    ),
                  ),
                ),
              ),
            ] else
              Card(
                child: Padding(
                  padding: const EdgeInsets.all(16),
                  child: Text(l10n.noAssessmentsYet),
                ),
              ),
          ],
        ],
      ),
    );
  }
}
