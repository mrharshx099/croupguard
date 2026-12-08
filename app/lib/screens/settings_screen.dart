import 'package:flutter/material.dart';
import 'package:provider/provider.dart';

import '../l10n/app_localizations.dart';
import '../l10n/localized_risk_text.dart';
import '../services/api_client.dart';
import '../state/app_state.dart';
import '../widgets/language_picker.dart';
import 'about_privacy_screen.dart';

class SettingsScreen extends StatefulWidget {
  const SettingsScreen({super.key});

  @override
  State<SettingsScreen> createState() => _SettingsScreenState();
}

class _SettingsScreenState extends State<SettingsScreen> {
  late final TextEditingController _urlCtrl;
  HealthStatus? _healthStatus;
  Object? _healthError;

  @override
  void initState() {
    super.initState();
    _urlCtrl = TextEditingController(
      text: context.read<AppState>().backendUrl,
    );
  }

  @override
  void dispose() {
    _urlCtrl.dispose();
    super.dispose();
  }

  Future<void> _saveAndTestUrl() async {
    final state = context.read<AppState>();
    await state.setBackendUrl(_urlCtrl.text);
    try {
      final health = await state.testBackendConnection();
      if (!mounted) return;
      setState(() {
        _healthStatus = health;
        _healthError = null;
      });
    } catch (e) {
      if (!mounted) return;
      setState(() {
        _healthStatus = null;
        _healthError = e;
      });
    }
  }

  @override
  Widget build(BuildContext context) {
    final l10n = AppLocalizations.of(context)!;
    final state = context.watch<AppState>();

    String? statusMsg;
    if (_healthStatus != null) {
      statusMsg = l10n.serverHealthDetails(
        l10n.serverReachable,
        _healthStatus!.firebaseConfigured
            ? l10n.statusReady
            : l10n.statusNotReady,
        _healthStatus!.openweatherConfigured
            ? l10n.statusReady
            : l10n.statusNotReady,
      );
    } else if (_healthError != null) {
      statusMsg =
          '${l10n.serverError}: ${LocalizedErrorText.format(l10n, _healthError)}';
    }

    return ListView(
      padding: const EdgeInsets.all(16),
      children: [
        if (state.user != null)
          Card(
            child: ListTile(
              leading: const CircleAvatar(child: Icon(Icons.person)),
              title: Text(state.user!.displayName ?? l10n.farmerFallbackName),
              subtitle: Text(state.user!.email ?? state.user!.uid),
            ),
          ),
        const SizedBox(height: 12),
        Card(
          child: Padding(
            padding: const EdgeInsets.all(16),
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Text(
                  l10n.chooseLanguage,
                  style: Theme.of(context).textTheme.titleMedium,
                ),
                const SizedBox(height: 10),
                LanguagePicker(
                  selectedCode: state.languageCode,
                  onChanged: state.setLanguage,
                ),
              ],
            ),
          ),
        ),
        const SizedBox(height: 12),
        Card(
          child: Padding(
            padding: const EdgeInsets.all(16),
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Text(
                  l10n.backendUrl,
                  style: Theme.of(context).textTheme.titleMedium,
                ),
                const SizedBox(height: 8),
                TextField(
                  controller: _urlCtrl,
                  decoration: InputDecoration(labelText: l10n.backendUrl),
                ),
                const SizedBox(height: 10),
                OutlinedButton.icon(
                  onPressed: _saveAndTestUrl,
                  icon: const Icon(Icons.wifi_find),
                  label: Text(l10n.testConnection),
                ),
                if (statusMsg != null) ...[
                  const SizedBox(height: 8),
                  Text(statusMsg),
                ],
              ],
            ),
          ),
        ),
        const SizedBox(height: 12),
        Card(
          child: ListTile(
            leading: const Icon(Icons.privacy_tip_outlined),
            title: Text(l10n.aboutPrivacyTitle),
            subtitle: Text(l10n.aboutPrivacySubtitle),
            trailing: const Icon(Icons.chevron_right),
            onTap: () => Navigator.of(context).push(
              MaterialPageRoute(builder: (_) => const AboutPrivacyScreen()),
            ),
          ),
        ),
        const SizedBox(height: 20),
        FilledButton.tonalIcon(
          onPressed: state.signOut,
          icon: const Icon(Icons.logout),
          label: Text(l10n.signOut),
        ),
      ],
    );
  }
}
