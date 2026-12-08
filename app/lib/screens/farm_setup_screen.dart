import 'package:flutter/material.dart';
import 'package:provider/provider.dart';

import '../core/constants/maharashtra_districts.dart';
import '../core/utils/validators.dart';
import '../l10n/app_localizations.dart';
import '../l10n/localized_risk_text.dart';
import '../models/farm_model.dart';
import '../services/location_service.dart';
import '../state/app_state.dart';

class FarmSetupScreen extends StatefulWidget {
  final FarmModel? existingFarm;

  const FarmSetupScreen({super.key, this.existingFarm});

  @override
  State<FarmSetupScreen> createState() => _FarmSetupScreenState();
}

class _FarmSetupScreenState extends State<FarmSetupScreen> {
  final _formKey = GlobalKey<FormState>();
  final _locationService = LocationService();

  late final TextEditingController _nameCtrl;
  late final TextEditingController _nCtrl;
  late final TextEditingController _pCtrl;
  late final TextEditingController _kCtrl;

  late String _crop;
  late DateTime _sowingDate;
  late MaharashtraDistrict _district;
  late double _lat;
  late double _lon;
  bool _gpsUsed = false;

  @override
  void initState() {
    super.initState();
    final farm = widget.existingFarm;
    _nameCtrl = TextEditingController(text: farm?.name ?? '');
    _nCtrl = TextEditingController(text: farm?.soilNpk.n?.toString() ?? '');
    _pCtrl = TextEditingController(text: farm?.soilNpk.p?.toString() ?? '');
    _kCtrl = TextEditingController(text: farm?.soilNpk.k?.toString() ?? '');
    _crop = farm?.crop ?? 'cotton';
    _sowingDate = DateTime.tryParse(farm?.sowingDate ?? '') ??
        DateTime.now().subtract(const Duration(days: 30));
    _district = maharashtraDistricts.firstWhere(
      (d) => d.name == farm?.district,
      orElse: () => maharashtraDistricts.first,
    );
    _lat = farm?.latitude ?? _district.latitude;
    _lon = farm?.longitude ?? _district.longitude;
  }

  @override
  void dispose() {
    _nameCtrl.dispose();
    _nCtrl.dispose();
    _pCtrl.dispose();
    _kCtrl.dispose();
    super.dispose();
  }

  Future<void> _pickGps() async {
    final l10n = AppLocalizations.of(context)!;
    final point = await _locationService.requestGpsWithConsent(
      context,
      title: l10n.consentLocationTitle,
      body: l10n.consentLocationBody,
      allowLabel: l10n.allow,
      cancelLabel: l10n.cancel,
    );
    if (!mounted) return;
    if (point == null) {
      ScaffoldMessenger.of(context).showSnackBar(
        SnackBar(content: Text(l10n.selectDistrict)),
      );
      return;
    }
    setState(() {
      _lat = point.latitude;
      _lon = point.longitude;
      _gpsUsed = true;
    });
  }

  Future<void> _pickDate() async {
    final chosen = await showDatePicker(
      context: context,
      initialDate: _sowingDate,
      firstDate: DateTime(2024),
      lastDate: DateTime.now(),
    );
    if (chosen != null) {
      setState(() => _sowingDate = chosen);
    }
  }

  Future<void> _save() async {
    if (!_formKey.currentState!.validate()) return;
    final state = context.read<AppState>();
    final dateStr =
        '${_sowingDate.year.toString().padLeft(4, '0')}-${_sowingDate.month.toString().padLeft(2, '0')}-${_sowingDate.day.toString().padLeft(2, '0')}';

    final ok = await state.saveFarm(
      editingFarmId: widget.existingFarm?.farmId,
      name: _nameCtrl.text.trim(),
      crop: _crop,
      sowingDate: dateStr,
      district: _district.name,
      latitude: _lat,
      longitude: _lon,
      n: double.tryParse(_nCtrl.text.trim()),
      p: double.tryParse(_pCtrl.text.trim()),
      k: double.tryParse(_kCtrl.text.trim()),
    );
    if (!mounted) return;
    if (ok) {
      Navigator.of(context).pop();
    } else if (state.lastError != null) {
      final l10n = AppLocalizations.of(context)!;
      ScaffoldMessenger.of(context).showSnackBar(
        SnackBar(content: Text(LocalizedErrorText.format(l10n, state.lastError))),
      );
    }
  }

  @override
  Widget build(BuildContext context) {
    final l10n = AppLocalizations.of(context)!;
    final state = context.watch<AppState>();
    final crops = [
      ('cotton', l10n.cropCotton, Icons.spa),
      ('onion', l10n.cropOnion, Icons.circle_outlined),
      ('turmeric', l10n.cropTurmeric, Icons.grass),
      ('groundnut', l10n.cropGroundnut, Icons.eco),
    ];

    return Scaffold(
      appBar: AppBar(
        title: Text(widget.existingFarm == null ? l10n.createFarm : l10n.editFarm),
      ),
      body: Form(
        key: _formKey,
        child: ListView(
          padding: const EdgeInsets.all(16),
          children: [
            TextFormField(
              controller: _nameCtrl,
              decoration: InputDecoration(
                labelText: l10n.farmName,
                prefixIcon: const Icon(Icons.agriculture),
              ),
              validator: (v) =>
                  (v == null || v.trim().isEmpty) ? l10n.requiredField : null,
            ),
            const SizedBox(height: 16),
            Text(l10n.selectCrop, style: Theme.of(context).textTheme.titleMedium),
            const SizedBox(height: 8),
            Wrap(
              spacing: 8,
              runSpacing: 8,
              children: crops.map((item) {
                final selected = _crop == item.$1;
                return ChoiceChip(
                  avatar: Icon(item.$3, size: 20),
                  label: Text(item.$2),
                  selected: selected,
                  onSelected: (_) => setState(() => _crop = item.$1),
                );
              }).toList(),
            ),
            const SizedBox(height: 16),
            ListTile(
              tileColor: Colors.white,
              shape: RoundedRectangleBorder(
                borderRadius: BorderRadius.circular(12),
                side: BorderSide(color: Colors.grey.shade400),
              ),
              leading: const Icon(Icons.calendar_today),
              title: Text(l10n.sowingDate),
              subtitle: Text(
                '${_sowingDate.year}-${_sowingDate.month.toString().padLeft(2, '0')}-${_sowingDate.day.toString().padLeft(2, '0')}',
              ),
              onTap: _pickDate,
            ),
            const SizedBox(height: 16),
            Text(l10n.location, style: Theme.of(context).textTheme.titleMedium),
            const SizedBox(height: 8),
            OutlinedButton.icon(
              onPressed: _pickGps,
              icon: const Icon(Icons.my_location),
              label: Text(l10n.useGps),
            ),
            const SizedBox(height: 10),
            DropdownButtonFormField<MaharashtraDistrict>(
              initialValue: _district,
              decoration: InputDecoration(
                labelText: l10n.selectDistrict,
                prefixIcon: const Icon(Icons.location_city),
              ),
              items: maharashtraDistricts
                  .map((d) => DropdownMenuItem(value: d, child: Text(d.name)))
                  .toList(),
              onChanged: (d) {
                if (d == null) return;
                setState(() {
                  _district = d;
                  if (!_gpsUsed) {
                    _lat = d.latitude;
                    _lon = d.longitude;
                  }
                });
              },
            ),
            const SizedBox(height: 6),
            Text(
              l10n.coordinatesLabel(
                _lat.toStringAsFixed(4),
                _lon.toStringAsFixed(4),
              ),
              style: Theme.of(context).textTheme.bodySmall,
            ),
            const SizedBox(height: 16),
            Text(
              l10n.soilHealthCard,
              style: Theme.of(context).textTheme.titleMedium,
            ),
            const SizedBox(height: 8),
            Row(
              children: [
                Expanded(
                  child: TextFormField(
                    controller: _nCtrl,
                    decoration: InputDecoration(labelText: l10n.nitrogenLabel),
                    keyboardType: TextInputType.number,
                    validator: (v) => InputValidators.validateNpk(
                      v,
                      l10n.nitrogenLabel,
                      l10n: l10n,
                    ),
                  ),
                ),
                const SizedBox(width: 8),
                Expanded(
                  child: TextFormField(
                    controller: _pCtrl,
                    decoration: InputDecoration(labelText: l10n.phosphorusLabel),
                    keyboardType: TextInputType.number,
                    validator: (v) => InputValidators.validateNpk(
                      v,
                      l10n.phosphorusLabel,
                      l10n: l10n,
                    ),
                  ),
                ),
                const SizedBox(width: 8),
                Expanded(
                  child: TextFormField(
                    controller: _kCtrl,
                    decoration: InputDecoration(labelText: l10n.potassiumLabel),
                    keyboardType: TextInputType.number,
                    validator: (v) => InputValidators.validateNpk(
                      v,
                      l10n.potassiumLabel,
                      max: 5000,
                      l10n: l10n,
                    ),
                  ),
                ),
              ],
            ),
            const SizedBox(height: 24),
            FilledButton.icon(
              onPressed: state.isBusy ? null : _save,
              icon: const Icon(Icons.save),
              label: Text(l10n.saveFarm),
            ),
          ],
        ),
      ),
    );
  }
}
