import 'package:flutter/material.dart';
import 'package:provider/provider.dart';

import '../core/utils/validators.dart';
import '../l10n/app_localizations.dart';
import '../l10n/localized_risk_text.dart';
import '../models/farm_model.dart';
import '../state/app_state.dart';

class SensorPairingScreen extends StatefulWidget {
  final FarmModel farm;

  const SensorPairingScreen({super.key, required this.farm});

  @override
  State<SensorPairingScreen> createState() => _SensorPairingScreenState();
}

class _SensorPairingScreenState extends State<SensorPairingScreen> {
  final _phFormKey = GlobalKey<FormState>();
  final _manualMoistureFormKey = GlobalKey<FormState>();
  final _pairFormKey = GlobalKey<FormState>();

  final _phCtrl = TextEditingController();
  final _moistureCtrl = TextEditingController();
  final _deviceIdCtrl = TextEditingController();
  final _deviceKeyCtrl = TextEditingController();

  @override
  void dispose() {
    _phCtrl.dispose();
    _moistureCtrl.dispose();
    _deviceIdCtrl.dispose();
    _deviceKeyCtrl.dispose();
    super.dispose();
  }

  Future<void> _savePhOnly() async {
    if (!_phFormKey.currentState!.validate()) return;
    final l10n = AppLocalizations.of(context)!;
    final ph = double.tryParse(_phCtrl.text.trim());
    if (ph == null) {
      ScaffoldMessenger.of(context).showSnackBar(
        SnackBar(content: Text(l10n.invalidNumberError(l10n.soilPh))),
      );
      return;
    }

    final state = context.read<AppState>();
    final ok = await state.submitManualReading(
      farmId: widget.farm.farmId,
      soilPh: ph,
    );
    if (!mounted) return;
    if (ok) {
      ScaffoldMessenger.of(context).showSnackBar(
        SnackBar(content: Text(l10n.soilPhSaved)),
      );
      Navigator.of(context).pop();
    } else if (state.lastError != null) {
      ScaffoldMessenger.of(context).showSnackBar(
        SnackBar(
          content: Text(LocalizedErrorText.format(l10n, state.lastError)),
        ),
      );
    }
  }

  Future<void> _saveManualMoisture() async {
    if (!_manualMoistureFormKey.currentState!.validate()) return;
    final l10n = AppLocalizations.of(context)!;
    final moisture = double.tryParse(_moistureCtrl.text.trim());
    if (moisture == null) {
      ScaffoldMessenger.of(context).showSnackBar(
        SnackBar(content: Text(l10n.invalidNumberError(l10n.soilMoisturePct))),
      );
      return;
    }

    final state = context.read<AppState>();
    final ok = await state.submitManualReading(
      farmId: widget.farm.farmId,
      soilMoisturePct: moisture,
    );
    if (!mounted) return;
    if (ok) {
      Navigator.of(context).pop();
    } else if (state.lastError != null) {
      ScaffoldMessenger.of(context).showSnackBar(
        SnackBar(
          content: Text(LocalizedErrorText.format(l10n, state.lastError)),
        ),
      );
    }
  }

  Future<void> _sendSimulated() async {
    final l10n = AppLocalizations.of(context)!;
    final state = context.read<AppState>();
    final sample = await state.sendSimulatedSoilReading(
      farmId: widget.farm.farmId,
    );
    if (!mounted) return;
    if (sample != null) {
      ScaffoldMessenger.of(context).showSnackBar(
        SnackBar(
          content: Text(
            l10n.simulatedReadingSaved(sample.soilMoisturePct.toString()),
          ),
        ),
      );
      Navigator.of(context).pop();
    } else if (state.lastError != null) {
      ScaffoldMessenger.of(context).showSnackBar(
        SnackBar(
          content: Text(LocalizedErrorText.format(l10n, state.lastError)),
        ),
      );
    }
  }

  Future<void> _pairEsp32() async {
    if (!_pairFormKey.currentState!.validate()) return;
    final l10n = AppLocalizations.of(context)!;
    final state = context.read<AppState>();
    final ok = await state.pairEsp32(
      farmId: widget.farm.farmId,
      deviceId: _deviceIdCtrl.text.trim(),
      deviceKey: _deviceKeyCtrl.text.trim(),
    );
    if (!mounted) return;
    ScaffoldMessenger.of(context).showSnackBar(
      SnackBar(
        content: Text(
          ok
              ? l10n.devicePairedSuccess
              : (state.lastError != null
                  ? LocalizedErrorText.format(l10n, state.lastError)
                  : l10n.devicePairFailed),
        ),
      ),
    );
  }

  @override
  Widget build(BuildContext context) {
    final l10n = AppLocalizations.of(context)!;
    final state = context.watch<AppState>();
    final currentFarm = state.selectedFarm ?? widget.farm;
    final pairedId = currentFarm.pairedDeviceId?.trim();
    final isPaired = pairedId != null && pairedId.isNotEmpty;

    return Scaffold(
      appBar: AppBar(title: Text(l10n.pairSensor)),
      body: ListView(
        padding: const EdgeInsets.all(16),
        children: [
          Align(
            alignment: Alignment.centerLeft,
            child: Chip(
              avatar: Icon(
                isPaired ? Icons.link : Icons.sensors_off,
                size: 18,
                color: isPaired ? Colors.green.shade800 : Colors.grey.shade700,
              ),
              label: Text(
                isPaired ? l10n.pairedLabel(pairedId) : l10n.noSensorConnected,
              ),
            ),
          ),
          const SizedBox(height: 12),
          // Soil pH is always entered manually by the farmer (valid 30 days).
          Card(
            child: Padding(
              padding: const EdgeInsets.all(16),
              child: Form(
                key: _phFormKey,
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    Row(
                      children: [
                        const Icon(Icons.science_outlined, size: 28),
                        const SizedBox(width: 8),
                        Expanded(
                          child: Text(
                            l10n.soilPhCardTitle,
                            style: Theme.of(context).textTheme.titleLarge,
                          ),
                        ),
                      ],
                    ),
                    const SizedBox(height: 6),
                    Text(
                      l10n.soilPhHealthCardHint,
                      style: Theme.of(context).textTheme.bodySmall,
                    ),
                    const SizedBox(height: 12),
                    TextFormField(
                      controller: _phCtrl,
                      decoration: InputDecoration(
                        labelText: l10n.soilPh,
                        hintText: '6.5',
                        prefixIcon: const Icon(Icons.science_outlined),
                      ),
                      keyboardType:
                          const TextInputType.numberWithOptions(decimal: true),
                      validator: (v) {
                        if (v == null || v.trim().isEmpty) {
                          return l10n.requiredField;
                        }
                        return InputValidators.validatePh(v, l10n: l10n);
                      },
                    ),
                    const SizedBox(height: 14),
                    FilledButton.icon(
                      onPressed: state.isBusy ? null : _savePhOnly,
                      icon: const Icon(Icons.save),
                      label: Text(l10n.saveSoilPh),
                    ),
                  ],
                ),
              ),
            ),
          ),
          const SizedBox(height: 12),
          Card(
            child: SwitchListTile(
              secondary: const Icon(Icons.science),
              title: Text(l10n.simulatedModeTitle),
              subtitle: Text(l10n.simulatedModeSubtitle),
              value: state.simulatedSensorMode,
              onChanged: (val) => state.setSimulatedSensorMode(val),
            ),
          ),
          const SizedBox(height: 12),
          if (state.simulatedSensorMode)
            Card(
              child: Padding(
                padding: const EdgeInsets.all(16),
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    Row(
                      children: [
                        const Icon(Icons.memory, size: 28),
                        const SizedBox(width: 8),
                        Expanded(
                          child: Text(
                            l10n.simulatedModeTitle,
                            style: Theme.of(context).textTheme.titleLarge,
                          ),
                        ),
                      ],
                    ),
                    const SizedBox(height: 8),
                    Text(l10n.simulatedModeSubtitle),
                    const SizedBox(height: 16),
                    FilledButton.icon(
                      onPressed: state.isBusy ? null : _sendSimulated,
                      icon: const Icon(Icons.play_arrow),
                      label: Text(l10n.sendSimulatedReading),
                    ),
                  ],
                ),
              ),
            )
          else ...[
            Card(
              child: Padding(
                padding: const EdgeInsets.all(16),
                child: Form(
                  key: _manualMoistureFormKey,
                  child: Column(
                    crossAxisAlignment: CrossAxisAlignment.start,
                    children: [
                      Row(
                        children: [
                          const Icon(Icons.water_drop_outlined, size: 28),
                          const SizedBox(width: 8),
                          Expanded(
                            child: Text(
                              l10n.manualEntryTitle,
                              style: Theme.of(context).textTheme.titleLarge,
                            ),
                          ),
                        ],
                      ),
                      const SizedBox(height: 6),
                      Text(
                        l10n.manualMoistureHint,
                        style: Theme.of(context).textTheme.bodySmall,
                      ),
                      const SizedBox(height: 12),
                      TextFormField(
                        controller: _moistureCtrl,
                        decoration: InputDecoration(
                          labelText: l10n.soilMoisturePct,
                          prefixIcon: const Icon(Icons.water_drop_outlined),
                        ),
                        keyboardType: const TextInputType.numberWithOptions(
                            decimal: true),
                        validator: (v) {
                          if (v == null || v.trim().isEmpty) {
                            return l10n.requiredField;
                          }
                          return InputValidators.validateMoisture(v,
                              l10n: l10n);
                        },
                      ),
                      const SizedBox(height: 14),
                      FilledButton.icon(
                        onPressed: state.isBusy ? null : _saveManualMoisture,
                        icon: const Icon(Icons.save),
                        label: Text(l10n.saveReading),
                      ),
                    ],
                  ),
                ),
              ),
            ),
            const SizedBox(height: 16),
            Card(
              child: Padding(
                padding: const EdgeInsets.all(16),
                child: Form(
                  key: _pairFormKey,
                  child: Column(
                    crossAxisAlignment: CrossAxisAlignment.start,
                    children: [
                      Row(
                        children: [
                          const Icon(Icons.sensors, size: 28),
                          const SizedBox(width: 8),
                          Expanded(
                            child: Text(
                              l10n.pairDeviceBtn,
                              style: Theme.of(context).textTheme.titleLarge,
                            ),
                          ),
                        ],
                      ),
                      const SizedBox(height: 6),
                      Text(
                        l10n.esp32MoistureNote,
                        style: Theme.of(context).textTheme.bodySmall,
                      ),
                      if (isPaired) ...[
                        const SizedBox(height: 8),
                        Chip(
                          avatar: const Icon(Icons.link),
                          label: Text(l10n.pairedLabel(pairedId)),
                        ),
                      ],
                      const SizedBox(height: 12),
                      TextFormField(
                        controller: _deviceIdCtrl,
                        decoration: InputDecoration(
                          labelText: l10n.esp32DeviceId,
                          prefixIcon: const Icon(Icons.memory),
                        ),
                        validator: (v) => (v == null || v.trim().length < 3)
                            ? l10n.requiredField
                            : null,
                      ),
                      const SizedBox(height: 12),
                      TextFormField(
                        controller: _deviceKeyCtrl,
                        decoration: InputDecoration(
                          labelText: l10n.esp32DeviceKey,
                          prefixIcon: const Icon(Icons.key),
                        ),
                        obscureText: true,
                        validator: (v) => (v == null || v.trim().length < 8)
                            ? l10n.minEightChars
                            : null,
                      ),
                      const SizedBox(height: 16),
                      OutlinedButton.icon(
                        onPressed: state.isBusy ? null : _pairEsp32,
                        icon: const Icon(Icons.link),
                        label: Text(l10n.pairDeviceBtn),
                      ),
                    ],
                  ),
                ),
              ),
            ),
          ],
        ],
      ),
    );
  }
}
