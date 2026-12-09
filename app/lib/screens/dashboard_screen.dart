import 'package:flutter/material.dart';
import 'package:provider/provider.dart';

import '../core/constants/maharashtra_districts.dart';
import '../core/utils/date_time_utils.dart';
import '../l10n/app_localizations.dart';
import '../l10n/localized_risk_text.dart';
import '../models/assessment_model.dart';
import '../models/farm_model.dart';
import '../models/reading_model.dart';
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

  String _formatTimestamp(dynamic raw) => formatIstTimestamp(raw);

  String _attachedLeafChipLabel(
    AppLocalizations l10n,
    Map<String, dynamic>? analysis,
  ) {
    if (analysis == null ||
        analysis['reason'] == 'ml_model_not_trained_yet') {
      return l10n.leafPhotoAttached;
    }
    if (analysis['accepted'] == true) {
      final rawLabel = (analysis['predictedLabel'] ?? '').toString();
      final label = rawLabel == 'healthy'
          ? l10n.leafHealthyLabel
          : LocalizedRiskText.diseaseName(l10n, rawLabel);
      final pct = (((analysis['confidence'] as num?)?.toDouble() ?? 0.0) * 100)
          .round();
      return '${l10n.leafPhotoSavedBadge} (${l10n.leafExperimentalBadge}): $label ($pct%)';
    }
    return '${l10n.leafPhotoSavedBadge} (${l10n.leafUnsureBadge})';
  }

  Widget _buildWeatherCard(BuildContext context, AssessmentModel assessment) {
    final l10n = AppLocalizations.of(context)!;
    final w = assessment.weatherSnapshot;
    final status = (w['status'] ?? 'live').toString();
    final isCached = (w['cached'] as bool?) ?? false;
    final isStale = (w['stale'] as bool?) ?? false;

    if (status == 'unavailable' || status == 'expired') {
      final msg =
          status == 'expired' ? l10n.weatherExpired : l10n.weatherUnavailable;
      return Card(
        color: Colors.amber.shade50,
        child: ListTile(
          leading: Icon(Icons.cloud_off, color: Colors.amber.shade900),
          title: Text(l10n.weatherTitle),
          subtitle: Text('$msg\n${l10n.weatherSource}'),
        ),
      );
    }

    final temp = (w['tempC'] ?? '--').toString();
    final hum = (w['humidityPct'] ?? '--').toString();
    final rawRain = w['rain24hMm'];
    final rain = rawRain != null ? '$rawRain mm' : l10n.metricUnavailable;
    final fcRain = w['forecastRainMm'];
    final fetchedAt = _formatTimestamp(w['fetchedAt']);
    final baseMetrics = l10n.weatherMetricsLine(temp, hum, rain);
    final metricsText = fcRain != null
        ? '$baseMetrics${l10n.forecastRainAddon(fcRain.toString())}'
        : baseMetrics;

    return Card(
      child: Padding(
        padding: const EdgeInsets.all(14),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            Row(
              children: [
                const Icon(Icons.wb_sunny_outlined, color: Color(0xFF1B6B3A)),
                const SizedBox(width: 8),
                Expanded(
                  child: Text(
                    l10n.weatherTitle,
                    style: Theme.of(context).textTheme.titleMedium?.copyWith(
                          fontWeight: FontWeight.bold,
                        ),
                  ),
                ),
                if (isStale)
                  Chip(
                    label: Text(l10n.weatherStaleLabel),
                    backgroundColor: Colors.amber.shade100,
                  )
                else if (isCached)
                  Chip(
                    label: Text(l10n.weatherCachedLabel),
                    backgroundColor: Colors.blueGrey.shade50,
                  ),
              ],
            ),
            const SizedBox(height: 8),
            Text(
              metricsText,
              style: const TextStyle(fontSize: 15, fontWeight: FontWeight.w500),
            ),
            const SizedBox(height: 6),
            Text(
              '${l10n.weatherSource}  •  ${l10n.lastUpdated}: $fetchedAt',
              style: Theme.of(context).textTheme.bodySmall,
            ),
          ],
        ),
      ),
    );
  }

  SoilMetricSnapshot _resolveMetricSnapshot({
    required SoilMetricSnapshot? fromReading,
    required dynamic fromAssessmentMap,
    required dynamic legacyValue,
    required String? legacySource,
    required dynamic legacyRecordedAt,
    required bool legacyExpired,
    required bool hasPairedDevice,
  }) {
    if (fromReading != null && fromReading.hasAnyData) {
      if (hasPairedDevice || fromReading.source != 'esp32') {
        return fromReading;
      }
    }
    if (fromAssessmentMap is Map<String, dynamic>) {
      final parsed = SoilMetricSnapshot.fromJson(fromAssessmentMap);
      if (parsed.hasAnyData && (hasPairedDevice || parsed.source != 'esp32')) {
        return parsed;
      }
    }
    if ((legacyValue != null || legacyExpired) &&
        (hasPairedDevice || legacySource != 'esp32')) {
      return SoilMetricSnapshot(
        value: legacyExpired ? null : (legacyValue as num?)?.toDouble(),
        source: legacySource,
        recordedAt: legacyRecordedAt?.toString(),
        status: legacyExpired ? 'expired' : 'valid',
        expired: legacyExpired,
      );
    }
    return const SoilMetricSnapshot();
  }

  Widget _buildSoilMetricRow(
    BuildContext context, {
    required IconData icon,
    required String titleText,
    required SoilMetricSnapshot metric,
    required String expiredText,
    required String missingValueText,
  }) {
    final l10n = AppLocalizations.of(context)!;
    final hasMetadata = metric.source != null || metric.recordedAt != null;
    final sourceLabel = LocalizedRiskText.soilSourceLabel(l10n, metric.source);

    return Row(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        Icon(
          metric.expired ? Icons.schedule_outlined : icon,
          color: metric.expired
              ? Colors.amber.shade900
              : const Color(0xFF1B6B3A),
        ),
        const SizedBox(width: 12),
        Expanded(
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              Text(
                metric.expired
                    ? expiredText
                    : (metric.value != null
                        ? titleText
                        : '$titleText ($missingValueText)'),
                style: TextStyle(
                  fontWeight: FontWeight.w500,
                  color: metric.expired ? Colors.amber.shade900 : null,
                ),
              ),
              if (hasMetadata) ...[
                const SizedBox(height: 2),
                Text(
                  '${l10n.soilSourceLabel}: $sourceLabel  •  ${l10n.lastUpdated}: ${_formatTimestamp(metric.recordedAt)}',
                  style: Theme.of(context).textTheme.bodySmall,
                ),
              ],
            ],
          ),
        ),
      ],
    );
  }

  Widget _buildSoilCard(
    BuildContext context,
    FarmModel farm,
    SensorReadingModel? reading,
    AssessmentModel? assessment,
  ) {
    final l10n = AppLocalizations.of(context)!;
    final hasPairedDevice = (farm.pairedDeviceId ?? '').trim().isNotEmpty;
    final snap = assessment?.sensorSnapshot ?? const <String, dynamic>{};
    final snapExpired = snap['status']?.toString() == 'expired';
    final legacyExpired = snapExpired || (reading?.expired == true);
    final legacySource = reading?.source ?? snap['source']?.toString();
    final legacyRecordedAt = reading?.recordedAt ?? snap['recordedAt'];

    final moisture = _resolveMetricSnapshot(
      fromReading: reading?.moisture,
      fromAssessmentMap: snap['moisture'],
      legacyValue: reading?.soilMoisturePct ?? snap['soilMoisturePct'],
      legacySource: legacySource,
      legacyRecordedAt: legacyRecordedAt,
      legacyExpired: legacyExpired,
      hasPairedDevice: hasPairedDevice,
    );
    final ph = _resolveMetricSnapshot(
      fromReading: reading?.ph,
      fromAssessmentMap: snap['ph'],
      legacyValue: reading?.soilPh ?? snap['soilPh'],
      legacySource: legacySource,
      legacyRecordedAt: legacyRecordedAt,
      legacyExpired: legacyExpired,
      hasPairedDevice: hasPairedDevice,
    );

    if (!moisture.hasAnyData && !ph.hasAnyData) {
      return const SizedBox.shrink();
    }

    final anyExpired = moisture.expired || ph.expired;
    final moistureIcon = moisture.source == 'esp32'
        ? Icons.sensors
        : (moisture.source == 'simulated'
            ? Icons.science
            : Icons.water_drop_outlined);
    final phIcon = ph.source == 'simulated'
        ? Icons.science
        : Icons.science_outlined;

    return Card(
      color: anyExpired ? Colors.amber.shade50 : null,
      child: Padding(
        padding: const EdgeInsets.all(14),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            Text(
              l10n.soilCardTitle,
              style: Theme.of(context)
                  .textTheme
                  .titleSmall
                  ?.copyWith(fontWeight: FontWeight.w600),
            ),
            const SizedBox(height: 10),
            _buildSoilMetricRow(
              context,
              icon: moistureIcon,
              titleText: l10n.soilMoistureLine(
                (moisture.value ?? '--').toString(),
              ),
              metric: moisture,
              expiredText: l10n.moistureExpiredLabel,
              missingValueText: l10n.soilValueMissing,
            ),
            const Divider(height: 18),
            _buildSoilMetricRow(
              context,
              icon: phIcon,
              titleText: l10n.soilPhLine(
                (ph.value ?? '--').toString(),
              ),
              metric: ph,
              expiredText: l10n.phExpiredLabel,
              missingValueText: l10n.soilValueMissing,
            ),
          ],
        ),
      ),
    );
  }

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
                            LocalizedRiskText.parameterLabel(l10n, pest.key),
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
      final state = context.read<AppState>();
      await state.runRiskCheck(
        farmId: farm.farmId,
        insectReports: Map<String, String>.from(_pestSelections),
        leafImageId: state.attachedLeafImageId,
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
                            child: Text(
                              '${f.name} (${LocalizedRiskText.cropName(l10n, f.crop)})',
                            ),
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
            if (state.attachedLeafImageId != null) ...[
              const SizedBox(height: 8),
              Align(
                alignment: Alignment.centerLeft,
                child: InputChip(
                  avatar: const Icon(Icons.photo_camera_back, size: 18),
                  label: Text(_attachedLeafChipLabel(l10n, state.attachedLeafAnalysis)),
                  onDeleted: () => state.attachLeafImage(null),
                ),
              ),
            ],
            const SizedBox(height: 12),
            if (state.latestAssessment != null) ...[
              _buildWeatherCard(context, state.latestAssessment!),
              const SizedBox(height: 8),
            ],
            _buildSoilCard(
              context,
              farm,
              state.latestReading,
              state.latestAssessment,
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
            if (state.lastError != null)
              Container(
                margin: const EdgeInsets.only(bottom: 12),
                padding: const EdgeInsets.all(12),
                decoration: BoxDecoration(
                  color: Colors.red.shade50,
                  borderRadius: BorderRadius.circular(12),
                  border: Border.all(color: Colors.red.shade400),
                ),
                child: Text(
                  LocalizedErrorText.format(l10n, state.lastError),
                  style: TextStyle(color: Colors.red.shade900),
                ),
              ),
            if (state.latestAssessment != null) ...[
              if (state.latestAssessment!.results.any((r) => !r.verifiedRule))
                Container(
                  margin: const EdgeInsets.only(bottom: 12),
                  padding: const EdgeInsets.all(12),
                  decoration: BoxDecoration(
                    color: Colors.amber.shade50,
                    borderRadius: BorderRadius.circular(12),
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
                            fontWeight: FontWeight.w600,
                          ),
                        ),
                      ),
                    ],
                  ),
                ),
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
