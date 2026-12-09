import 'package:flutter/material.dart';
import 'package:provider/provider.dart';

import '../state/admin_state.dart';
import '../utils/date_time_utils.dart';

/// Formats a parameter key with its measurement unit directly beside the name.
String formatParameterHeading(Map<String, dynamic> param) {
  final key = (param['key'] ?? '').toString();
  final unit = (param['unit'] ?? '').toString().trim();
  final type = (param['type'] ?? '').toString().trim();
  if (unit.isNotEmpty) {
    return '$key ($unit)';
  }
  return type.isNotEmpty ? '$key ($type)' : key;
}

/// Checks whether edited min/max bounds look physically mismatched for the unit.
List<String> collectUnitMismatchWarnings(List<Map<String, dynamic>> params) {
  final warnings = <String>[];
  for (final p in params) {
    final key = (p['key'] ?? '').toString();
    final unit = (p['unit'] ?? '').toString().trim();
    final minVal = (p['min'] as num?)?.toDouble();
    final maxVal = (p['max'] as num?)?.toDouble();
    if (minVal == null && maxVal == null) continue;

    final heading = formatParameterHeading(p);
    if (minVal != null && maxVal != null && minVal > maxVal) {
      warnings.add('$heading: Min ($minVal) is greater than Max ($maxVal).');
      continue;
    }

    if (unit == '%') {
      if ((minVal != null && (minVal < 0 || minVal > 100)) ||
          (maxVal != null && (maxVal < 0 || maxVal > 100))) {
        warnings.add('$heading: Percentage must be within 0–100%.');
      }
    } else if (unit == 'mm' ||
        key == 'rain_24h_mm' ||
        key == 'forecast_rain_mm') {
      if ((minVal != null && minVal < 0) || (maxVal != null && maxVal < 0)) {
        warnings.add('$heading: Rainfall (mm) cannot be negative.');
      } else if (minVal != null && minVal >= 60) {
        warnings.add(
          '$heading: Min $minVal mm is unusually high for rainfall (check you did not paste % humidity into mm).',
        );
      } else if (maxVal != null && maxVal >= 250) {
        warnings.add(
          '$heading: Max $maxVal mm is unusually high for a single rainfall threshold.',
        );
      }
    } else if (unit == '°C' || key == 'air_temp_c') {
      if ((minVal != null && (minVal < -10 || minVal > 55)) ||
          (maxVal != null && (maxVal < -10 || maxVal > 55))) {
        warnings.add(
          '$heading: Value is outside expected ambient °C range (-10 to 55).',
        );
      }
    } else if (unit.toLowerCase() == 'ph' || key == 'soil_ph') {
      if ((minVal != null && (minVal < 0 || minVal > 14)) ||
          (maxVal != null && (maxVal < 0 || maxVal > 14))) {
        warnings.add('$heading: Soil pH must be within 0–14.');
      }
    } else if (unit == 'kg/ha') {
      if ((minVal != null && (minVal < 0 || minVal > 1000)) ||
          (maxVal != null && (maxVal < 0 || maxVal > 1000))) {
        warnings.add('$heading: NPK value looks outside 0–1000 kg/ha.');
      }
    }
  }
  return warnings;
}

class AdminShell extends StatefulWidget {
  const AdminShell({super.key});

  @override
  State<AdminShell> createState() => _AdminShellState();
}

class _AdminShellState extends State<AdminShell> {
  int _tabIndex = 0;
  String _selectedCropFilter = 'all';

  Future<void> _openProvisionDialog(AdminState state) async {
    final idCtrl = TextEditingController();
    final created = await showDialog<Map<String, dynamic>?>(
      context: context,
      builder: (ctx) => AlertDialog(
        title: const Text('Provision New ESP32 Device'),
        content: TextField(
          controller: idCtrl,
          decoration: const InputDecoration(
            labelText: 'Device ID (e.g. esp32-mh-001)',
            border: OutlineInputBorder(),
          ),
        ),
        actions: [
          TextButton(
            onPressed: () => Navigator.of(ctx).pop(null),
            child: const Text('Cancel'),
          ),
          FilledButton(
            onPressed: () async {
              final rawId = idCtrl.text.trim();
              if (rawId.length < 3) return;
              final nav = Navigator.of(ctx);
              final res = await state.provisionDevice(rawId);
              nav.pop(res);
            },
            child: const Text('Provision'),
          ),
        ],
      ),
    );
    idCtrl.dispose();
    if (!mounted || created == null) return;

    await showDialog<void>(
      context: context,
      builder: (ctx) => AlertDialog(
        title: const Text('One-Time Device Key'),
        content: SelectableText(
          'Device ID: ${created['deviceId']}\n'
          'Device Key: ${created['deviceKey']}\n\n'
          'Save this key into secrets.h now — it will not be shown again.',
        ),
        actions: [
          FilledButton(
            onPressed: () => Navigator.of(ctx).pop(),
            child: const Text('Done'),
          ),
        ],
      ),
    );
  }

  Future<void> _openRuleEditor(
    AdminState state,
    Map<String, dynamic> rule,
  ) async {
    final ruleId = (rule['ruleId'] ?? '').toString();
    final sourceCtrl = TextEditingController(
      text: (rule['source'] ?? '').toString(),
    );
    bool verified = (rule['verified'] as bool?) ?? false;

    final rawParams = (rule['parameters'] as List<dynamic>? ?? const [])
        .map((e) => Map<String, dynamic>.from(e as Map))
        .toList();

    final paramCtrls = rawParams.map((p) {
      return {
        'min': TextEditingController(text: p['min']?.toString() ?? ''),
        'max': TextEditingController(text: p['max']?.toString() ?? ''),
        'weight': TextEditingController(text: p['weight']?.toString() ?? ''),
        'source': TextEditingController(text: p['source']?.toString() ?? ''),
      };
    }).toList();
    final paramVerified =
        rawParams.map((p) => (p['verified'] as bool?) ?? false).toList();

    String? localError;

    await showDialog<void>(
      context: context,
      builder: (ctx) {
        return StatefulBuilder(
          builder: (ctx, setModalState) {
            return AlertDialog(
              title: Text('Edit Rule: $ruleId'),
              content: SizedBox(
                width: 640,
                child: SingleChildScrollView(
                  child: Column(
                    crossAxisAlignment: CrossAxisAlignment.start,
                    mainAxisSize: MainAxisSize.min,
                    children: [
                      if (localError != null)
                        Padding(
                          padding: const EdgeInsets.only(bottom: 10),
                          child: Text(
                            localError!,
                            style: TextStyle(color: Colors.red.shade800),
                          ),
                        ),
                      TextField(
                        controller: sourceCtrl,
                        decoration: const InputDecoration(
                          labelText: 'Disease-Level Source Citation',
                          border: OutlineInputBorder(),
                        ),
                        maxLines: 2,
                      ),
                      const SizedBox(height: 8),
                      SwitchListTile(
                        contentPadding: EdgeInsets.zero,
                        title: const Text('Verified Rule (enables High-Risk alerts)'),
                        value: verified,
                        onChanged: (v) => setModalState(() => verified = v),
                      ),
                      const Divider(),
                      const Text(
                        'Parameters (leave min/max/weight empty for Not Configured)',
                        style: TextStyle(fontWeight: FontWeight.bold),
                      ),
                      const SizedBox(height: 8),
                      for (var i = 0; i < rawParams.length; i++) ...[
                        Card(
                          margin: const EdgeInsets.only(bottom: 10),
                          child: Padding(
                            padding: const EdgeInsets.all(10),
                            child: Column(
                              crossAxisAlignment: CrossAxisAlignment.start,
                              children: [
                                Row(
                                  children: [
                                    Expanded(
                                      child: Text(
                                        formatParameterHeading(rawParams[i]),
                                        style: const TextStyle(
                                          fontWeight: FontWeight.w600,
                                        ),
                                      ),
                                    ),
                                    Row(
                                      mainAxisSize: MainAxisSize.min,
                                      children: [
                                        const Text('Verified'),
                                        Checkbox(
                                          value: paramVerified[i],
                                          onChanged: (v) => setModalState(
                                            () => paramVerified[i] = v ?? false,
                                          ),
                                        ),
                                      ],
                                    ),
                                  ],
                                ),
                                if (rawParams[i]['type'] == 'numeric')
                                  Row(
                                    children: [
                                      Expanded(
                                        child: TextField(
                                          controller: paramCtrls[i]['min'],
                                          decoration: const InputDecoration(
                                            labelText: 'Min',
                                            isDense: true,
                                          ),
                                        ),
                                      ),
                                      const SizedBox(width: 8),
                                      Expanded(
                                        child: TextField(
                                          controller: paramCtrls[i]['max'],
                                          decoration: const InputDecoration(
                                            labelText: 'Max',
                                            isDense: true,
                                          ),
                                        ),
                                      ),
                                      const SizedBox(width: 8),
                                      Expanded(
                                        child: TextField(
                                          controller: paramCtrls[i]['weight'],
                                          decoration: const InputDecoration(
                                            labelText: 'Weight',
                                            isDense: true,
                                          ),
                                        ),
                                      ),
                                    ],
                                  )
                                else
                                  TextField(
                                    controller: paramCtrls[i]['weight'],
                                    decoration: const InputDecoration(
                                      labelText: 'Weight',
                                      isDense: true,
                                    ),
                                  ),
                                const SizedBox(height: 6),
                                TextField(
                                  controller: paramCtrls[i]['source'],
                                  decoration: const InputDecoration(
                                    labelText: 'Parameter Source',
                                    isDense: true,
                                  ),
                                ),
                              ],
                            ),
                          ),
                        ),
                      ],
                    ],
                  ),
                ),
              ),
              actions: [
                TextButton(
                  onPressed: () => Navigator.of(ctx).pop(),
                  child: const Text('Cancel'),
                ),
                FilledButton(
                  onPressed: () async {
                    final trimmedSource = sourceCtrl.text.trim();
                    if (verified && trimmedSource.isEmpty) {
                      setModalState(() {
                        localError =
                            'Verified rules must include a non-empty source citation.';
                      });
                      return;
                    }
                    final updatedParams = <Map<String, dynamic>>[];
                    for (var i = 0; i < rawParams.length; i++) {
                      final p = Map<String, dynamic>.from(rawParams[i]);
                      final minText = paramCtrls[i]['min']!.text.trim();
                      final maxText = paramCtrls[i]['max']!.text.trim();
                      final wText = paramCtrls[i]['weight']!.text.trim();
                      p['min'] =
                          minText.isEmpty ? null : double.tryParse(minText);
                      p['max'] =
                          maxText.isEmpty ? null : double.tryParse(maxText);
                      p['weight'] =
                          wText.isEmpty ? null : double.tryParse(wText);
                      p['source'] = paramCtrls[i]['source']!.text.trim();
                      p['verified'] = paramVerified[i];
                      updatedParams.add(p);
                    }

                    final nav = Navigator.of(ctx);
                    final warnings = collectUnitMismatchWarnings(updatedParams);
                    if (warnings.isNotEmpty) {
                      final proceed = await showDialog<bool>(
                        context: ctx,
                        builder: (warnCtx) => AlertDialog(
                          title: const Text('Unit Mismatch Warning'),
                          content: Column(
                            mainAxisSize: MainAxisSize.min,
                            crossAxisAlignment: CrossAxisAlignment.start,
                            children: [
                              for (final w in warnings)
                                Padding(
                                  padding: const EdgeInsets.only(bottom: 6),
                                  child: Text('• $w'),
                                ),
                            ],
                          ),
                          actions: [
                            TextButton(
                              onPressed: () => Navigator.of(warnCtx).pop(false),
                              child: const Text('Review'),
                            ),
                            FilledButton(
                              onPressed: () => Navigator.of(warnCtx).pop(true),
                              child: const Text('Save Anyway'),
                            ),
                          ],
                        ),
                      );
                      if (proceed != true || !ctx.mounted) {
                        return;
                      }
                    }

                    final payload = {
                      ...rule,
                      'source': trimmedSource,
                      'verified': verified,
                      'parameters': updatedParams,
                    };
                    final ok = await state.saveRule(ruleId, payload);
                    if (ok) {
                      nav.pop();
                    } else {
                      setModalState(() {
                        localError =
                            state.errorMessage ?? 'Failed to save rule.';
                      });
                    }
                  },
                  child: const Text('Save Rule'),
                ),
              ],
            );
          },
        );
      },
    );

    sourceCtrl.dispose();
    for (final cMap in paramCtrls) {
      for (final ctrl in cMap.values) {
        ctrl.dispose();
      }
    }
  }

  Widget _riskChip(String level) {
    switch (level) {
      case 'high':
        return Chip(
          avatar: Icon(Icons.dangerous, color: Colors.red.shade900, size: 18),
          label: const Text('HIGH'),
          backgroundColor: Colors.red.shade100,
        );
      case 'medium':
        return Chip(
          avatar:
              Icon(Icons.warning_amber, color: Colors.amber.shade900, size: 18),
          label: const Text('MEDIUM'),
          backgroundColor: Colors.amber.shade100,
        );
      case 'low':
        return Chip(
          avatar:
              Icon(Icons.check_circle, color: Colors.green.shade900, size: 18),
          label: const Text('LOW'),
          backgroundColor: Colors.green.shade100,
        );
      case 'insufficient_data':
        return const Chip(
          avatar: Icon(Icons.help_outline, size: 18),
          label: Text('INSUFFICIENT'),
        );
      default:
        return const Chip(
          avatar: Icon(Icons.schedule, size: 18),
          label: Text('UNASSESSED'),
        );
    }
  }

  Widget _buildOverviewTab(AdminState state) {
    final ov = state.overview;
    final riskCounts =
        (ov['riskCounts'] as Map<String, dynamic>?) ?? const <String, dynamic>{};
    final farms = (ov['farms'] as List<dynamic>? ?? const [])
        .cast<Map<String, dynamic>>();

    return ListView(
      padding: const EdgeInsets.all(20),
      children: [
        Wrap(
          spacing: 12,
          runSpacing: 12,
          children: [
            _statCard(
              'Total Farms',
              '${ov['totalFarms'] ?? 0}',
              Icons.agriculture,
              Colors.green.shade800,
            ),
            _statCard(
              'Active Devices',
              '${ov['activeDevices'] ?? 0} / ${ov['totalDevices'] ?? 0}',
              Icons.sensors,
              Colors.teal.shade800,
            ),
            _statCard(
              'High Risk Farms',
              '${riskCounts['high'] ?? 0}',
              Icons.dangerous,
              Colors.red.shade800,
            ),
            _statCard(
              'Medium Risk',
              '${riskCounts['medium'] ?? 0}',
              Icons.warning_amber,
              Colors.amber.shade900,
            ),
            _statCard(
              'Low Risk',
              '${riskCounts['low'] ?? 0}',
              Icons.check_circle,
              Colors.green.shade700,
            ),
          ],
        ),
        const SizedBox(height: 20),
        Text(
          'Farms & Latest Risk Overview',
          style: Theme.of(context).textTheme.titleLarge,
        ),
        const SizedBox(height: 10),
        if (farms.isEmpty)
          const Card(
            child: Padding(
              padding: EdgeInsets.all(16),
              child: Text('No registered farms found.'),
            ),
          )
        else
          ...farms.map(
            (f) => Card(
              margin: const EdgeInsets.only(bottom: 10),
              child: ListTile(
                leading: const Icon(Icons.landscape),
                title: Text(
                  '${f['name']} (${f['crop']} • ${f['district']})',
                  style: const TextStyle(fontWeight: FontWeight.w600),
                ),
                subtitle: Text(
                  'Owner: ${f['ownerUid']}  •  '
                  'Device: ${f['pairedDeviceId'] ?? 'None'}  •  '
                  'Last check: ${formatIstTimestamp(f['lastAssessedAt'])}',
                ),
                trailing: _riskChip(
                  (f['latestHighestLevel'] ?? 'unassessed').toString(),
                ),
              ),
            ),
          ),
      ],
    );
  }

  Widget _statCard(String label, String value, IconData icon, Color color) {
    return SizedBox(
      width: 210,
      child: Card(
        child: Padding(
          padding: const EdgeInsets.all(16),
          child: Row(
            children: [
              Icon(icon, size: 32, color: color),
              const SizedBox(width: 12),
              Expanded(
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    Text(label, style: const TextStyle(fontSize: 12)),
                    Text(
                      value,
                      style: const TextStyle(
                        fontSize: 22,
                        fontWeight: FontWeight.bold,
                      ),
                    ),
                  ],
                ),
              ),
            ],
          ),
        ),
      ),
    );
  }

  Widget _buildDevicesTab(AdminState state) {
    final devices = state.devices;
    return ListView(
      padding: const EdgeInsets.all(20),
      children: [
        Row(
          mainAxisAlignment: MainAxisAlignment.spaceBetween,
          children: [
            Text(
              'ESP32 Device Status',
              style: Theme.of(context).textTheme.titleLarge,
            ),
            FilledButton.icon(
              onPressed:
                  state.isBusy ? null : () => _openProvisionDialog(state),
              icon: const Icon(Icons.add),
              label: const Text('Provision Device'),
            ),
          ],
        ),
        const SizedBox(height: 12),
        if (devices.isEmpty)
          const Card(
            child: Padding(
              padding: EdgeInsets.all(16),
              child: Text('No devices provisioned yet.'),
            ),
          )
        else
          ...devices.map((d) {
            final isActive = d['status'] == 'active';
            return Card(
              margin: const EdgeInsets.only(bottom: 10),
              child: ListTile(
                leading: Icon(
                  isActive ? Icons.sensors : Icons.sensors_off,
                  color: isActive ? Colors.green.shade800 : Colors.red.shade700,
                ),
                title: Text(
                  '${d['deviceId']}',
                  style: const TextStyle(fontWeight: FontWeight.w600),
                ),
                subtitle: Text(
                  'Status: ${d['status']}  •  '
                  'Farm: ${d['farmId'] ?? 'Unpaired'}  •  '
                  'NTP synced: ${d['ntpSyncedLastSeen'] == true ? 'Yes' : 'No'}  •  '
                  'Last seen: ${formatIstTimestamp(d['lastSeenAt'])}',
                ),
                trailing: isActive
                    ? OutlinedButton.icon(
                        onPressed: state.isBusy
                            ? null
                            : () =>
                                state.revokeDevice(d['deviceId'].toString()),
                        icon: const Icon(Icons.block),
                        label: const Text('Revoke'),
                      )
                    : const Chip(label: Text('Revoked')),
              ),
            );
          }),
      ],
    );
  }

  Widget _buildAnalyticsTab(AdminState state) {
    final an = state.analytics;
    final riskByCrop =
        (an['riskByCrop'] as Map<String, dynamic>?) ?? const {};
    final riskByDistrict =
        (an['riskByDistrict'] as Map<String, dynamic>?) ?? const {};
    final byCrop = (an['byCrop'] as Map<String, dynamic>?) ?? const {};
    final byDistrict = (an['byDistrict'] as Map<String, dynamic>?) ?? const {};

    Widget bucketList(
      String title,
      Map<String, dynamic> buckets,
      Map<String, dynamic> countFallback,
    ) {
      final keys = buckets.isNotEmpty
          ? buckets.keys.toList()
          : countFallback.keys.toList();
      return Card(
        child: Padding(
          padding: const EdgeInsets.all(16),
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              Text(title, style: Theme.of(context).textTheme.titleMedium),
              const Divider(),
              if (keys.isEmpty)
                const Text('No data yet.')
              else
                ...keys.map((k) {
                  final b =
                      (buckets[k] as Map<String, dynamic>?) ?? const {};
                  final total = b['total'] ?? countFallback[k] ?? 0;
                  return ListTile(
                    dense: true,
                    title: Text(
                      '$k ($total farms)',
                      style: const TextStyle(fontWeight: FontWeight.w600),
                    ),
                    subtitle: Text(
                      'High: ${b['high'] ?? 0}  •  '
                      'Medium: ${b['medium'] ?? 0}  •  '
                      'Low: ${b['low'] ?? 0}  •  '
                      'Insufficient/Unassessed: ${(b['insufficient_data'] ?? 0) + (b['unassessed'] ?? 0)}',
                    ),
                  );
                }),
            ],
          ),
        ),
      );
    }

    return ListView(
      padding: const EdgeInsets.all(20),
      children: [
        Text(
          'Analytics by Crop & District',
          style: Theme.of(context).textTheme.titleLarge,
        ),
        const SizedBox(height: 12),
        bucketList('By Crop', riskByCrop, byCrop),
        const SizedBox(height: 12),
        bucketList('By District', riskByDistrict, byDistrict),
      ],
    );
  }

  Widget _buildRulesTab(AdminState state) {
    final filtered = _selectedCropFilter == 'all'
        ? state.rules
        : state.rules
            .where((r) => r['crop'] == _selectedCropFilter)
            .toList();

    return ListView(
      padding: const EdgeInsets.all(20),
      children: [
        Row(
          children: [
            Expanded(
              child: Text(
                'Disease Rules Editor',
                style: Theme.of(context).textTheme.titleLarge,
              ),
            ),
            DropdownButton<String>(
              value: _selectedCropFilter,
              items: const [
                DropdownMenuItem(value: 'all', child: Text('All crops')),
                DropdownMenuItem(value: 'cotton', child: Text('Cotton')),
                DropdownMenuItem(value: 'onion', child: Text('Onion')),
                DropdownMenuItem(value: 'turmeric', child: Text('Turmeric')),
                DropdownMenuItem(value: 'groundnut', child: Text('Groundnut')),
              ],
              onChanged: (v) {
                if (v != null) setState(() => _selectedCropFilter = v);
              },
            ),
          ],
        ),
        const SizedBox(height: 12),
        if (filtered.isEmpty)
          const Card(
            child: Padding(
              padding: EdgeInsets.all(16),
              child: Text('No disease rules loaded.'),
            ),
          )
        else
          ...filtered.map((r) {
            final verified = (r['verified'] as bool?) ?? false;
            final source = (r['source'] ?? '').toString();
            final params = (r['parameters'] as List<dynamic>? ?? const []);
            final configuredCount = params.where((item) {
              final m = item as Map<String, dynamic>;
              return m['weight'] != null &&
                  (m['min'] != null ||
                      m['max'] != null ||
                      (m['favourableValues'] as List?)?.isNotEmpty == true);
            }).length;

            return Card(
              margin: const EdgeInsets.only(bottom: 10),
              child: Padding(
                padding: const EdgeInsets.all(14),
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    Row(
                      children: [
                        Expanded(
                          child: Text(
                            '${r['ruleId']}  ($configuredCount/${params.length} parameters configured)',
                            style: const TextStyle(
                              fontWeight: FontWeight.bold,
                              fontSize: 15,
                            ),
                          ),
                        ),
                        Chip(
                          avatar: Icon(
                            verified ? Icons.verified : Icons.info_outline,
                            size: 18,
                            color: verified
                                ? Colors.green.shade800
                                : Colors.amber.shade900,
                          ),
                          label: Text(verified ? 'Verified' : 'Unverified'),
                          backgroundColor: verified
                              ? Colors.green.shade100
                              : Colors.amber.shade100,
                        ),
                        const SizedBox(width: 8),
                        OutlinedButton.icon(
                          onPressed: () => _openRuleEditor(state, r),
                          icon: const Icon(Icons.edit),
                          label: const Text('Edit'),
                        ),
                      ],
                    ),
                    const SizedBox(height: 6),
                    Text(
                      'Source: ${source.isEmpty ? 'None (unverified)' : source}',
                      style: Theme.of(context).textTheme.bodySmall,
                    ),
                  ],
                ),
              ),
            );
          }),
      ],
    );
  }

  @override
  Widget build(BuildContext context) {
    final state = context.watch<AdminState>();
    final tabs = [
      _buildOverviewTab(state),
      _buildDevicesTab(state),
      _buildAnalyticsTab(state),
      _buildRulesTab(state),
    ];

    return Scaffold(
      appBar: AppBar(
        title: const Text('CropGuard Admin Dashboard'),
        actions: [
          if (state.user?.email != null)
            Padding(
              padding: const EdgeInsets.symmetric(horizontal: 8),
              child: Center(child: Text(state.user!.email!)),
            ),
          IconButton(
            tooltip: 'Refresh',
            onPressed: state.isBusy ? null : () => state.refreshDashboard(),
            icon: const Icon(Icons.refresh),
          ),
          IconButton(
            tooltip: 'Sign out',
            onPressed: () => state.signOut(),
            icon: const Icon(Icons.logout),
          ),
        ],
      ),
      body: Column(
        children: [
          if (state.errorMessage != null)
            MaterialBanner(
              content: Text(state.errorMessage!),
              backgroundColor: Colors.red.shade50,
              actions: [
                TextButton(
                  onPressed: () => state.refreshDashboard(),
                  child: const Text('Retry'),
                ),
              ],
            ),
          Expanded(
            child: Row(
              children: [
                NavigationRail(
                  selectedIndex: _tabIndex,
                  onDestinationSelected: (i) => setState(() => _tabIndex = i),
                  labelType: NavigationRailLabelType.all,
                  destinations: const [
                    NavigationRailDestination(
                      icon: Icon(Icons.dashboard_outlined),
                      selectedIcon: Icon(Icons.dashboard),
                      label: Text('Overview'),
                    ),
                    NavigationRailDestination(
                      icon: Icon(Icons.sensors_outlined),
                      selectedIcon: Icon(Icons.sensors),
                      label: Text('Devices'),
                    ),
                    NavigationRailDestination(
                      icon: Icon(Icons.bar_chart_outlined),
                      selectedIcon: Icon(Icons.bar_chart),
                      label: Text('Analytics'),
                    ),
                    NavigationRailDestination(
                      icon: Icon(Icons.rule_outlined),
                      selectedIcon: Icon(Icons.rule),
                      label: Text('Rules'),
                    ),
                  ],
                ),
                const VerticalDivider(width: 1),
                Expanded(child: tabs[_tabIndex]),
              ],
            ),
          ),
        ],
      ),
    );
  }
}
