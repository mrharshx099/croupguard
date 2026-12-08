import 'package:flutter/material.dart';
import 'package:provider/provider.dart';

import '../l10n/app_localizations.dart';
import '../state/app_state.dart';
import '../widgets/language_picker.dart';

class LoginScreen extends StatefulWidget {
  const LoginScreen({super.key});

  @override
  State<LoginScreen> createState() => _LoginScreenState();
}

class _LoginScreenState extends State<LoginScreen> {
  late final TextEditingController _urlController;
  String? _healthStatusText;
  bool _healthOk = false;

  @override
  void initState() {
    super.initState();
    _urlController = TextEditingController(
      text: context.read<AppState>().backendUrl,
    );
  }

  @override
  void dispose() {
    _urlController.dispose();
    super.dispose();
  }

  Future<void> _testServer() async {
    final state = context.read<AppState>();
    final l10n = AppLocalizations.of(context)!;
    await state.setBackendUrl(_urlController.text);
    try {
      final status = await state.testBackendConnection();
      if (!mounted) return;
      setState(() {
        _healthOk = true;
        _healthStatusText =
            '${l10n.serverReachable} (Firebase: ${status.firebaseConfigured}, Weather: ${status.openweatherConfigured})';
      });
    } catch (e) {
      if (!mounted) return;
      setState(() {
        _healthOk = false;
        _healthStatusText = '${l10n.serverError}: $e';
      });
    }
  }

  @override
  Widget build(BuildContext context) {
    final l10n = AppLocalizations.of(context)!;
    final state = context.watch<AppState>();

    return Scaffold(
      body: SafeArea(
        child: Center(
          child: SingleChildScrollView(
            padding: const EdgeInsets.all(24),
            child: ConstrainedBox(
              constraints: const BoxConstraints(maxWidth: 460),
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.stretch,
                children: [
                  const Icon(
                    Icons.eco_rounded,
                    size: 76,
                    color: Color(0xFF1B6B3A),
                  ),
                  const SizedBox(height: 12),
                  Text(
                    l10n.appTitle,
                    textAlign: TextAlign.center,
                    style: Theme.of(context).textTheme.headlineMedium?.copyWith(
                          fontWeight: FontWeight.bold,
                          color: const Color(0xFF1B6B3A),
                        ),
                  ),
                  const SizedBox(height: 6),
                  Text(
                    l10n.appSubtitle,
                    textAlign: TextAlign.center,
                    style: Theme.of(context).textTheme.bodyLarge,
                  ),
                  const SizedBox(height: 24),
                  Text(
                    l10n.chooseLanguage,
                    style: Theme.of(context).textTheme.titleMedium,
                  ),
                  const SizedBox(height: 8),
                  LanguagePicker(
                    selectedCode: state.languageCode,
                    onChanged: state.setLanguage,
                  ),
                  const SizedBox(height: 24),
                  if (state.errorMessage != null) ...[
                    Container(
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
                    const SizedBox(height: 16),
                  ],
                  FilledButton.icon(
                    onPressed: state.isBusy
                        ? null
                        : () async {
                            await state.setBackendUrl(_urlController.text);
                            await state.signInWithGoogle();
                          },
                    icon: const Icon(Icons.login),
                    label: Text(
                      state.isBusy ? l10n.signingIn : l10n.signInWithGoogle,
                    ),
                  ),
                  const SizedBox(height: 24),
                  ExpansionTile(
                    leading: const Icon(Icons.dns_outlined),
                    title: Text(l10n.backendUrl),
                    subtitle: Text(
                      state.backendUrl,
                      maxLines: 1,
                      overflow: TextOverflow.ellipsis,
                    ),
                    children: [
                      Padding(
                        padding: const EdgeInsets.all(12),
                        child: Column(
                          children: [
                            TextField(
                              controller: _urlController,
                              decoration: InputDecoration(
                                labelText: l10n.backendUrl,
                                hintText: 'http://127.0.0.1:8000/api/v1',
                              ),
                              keyboardType: TextInputType.url,
                            ),
                            const SizedBox(height: 10),
                            OutlinedButton.icon(
                              onPressed: _testServer,
                              icon: const Icon(Icons.wifi_find),
                              label: Text(l10n.testConnection),
                            ),
                            if (_healthStatusText != null) ...[
                              const SizedBox(height: 8),
                              Text(
                                _healthStatusText!,
                                style: TextStyle(
                                  color: _healthOk
                                      ? Colors.green.shade800
                                      : Colors.red.shade800,
                                ),
                              ),
                            ],
                          ],
                        ),
                      ),
                    ],
                  ),
                ],
              ),
            ),
          ),
        ),
      ),
    );
  }
}
