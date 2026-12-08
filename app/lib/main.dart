import 'package:firebase_core/firebase_core.dart';
import 'package:flutter/material.dart';
import 'package:flutter_localizations/flutter_localizations.dart';
import 'package:provider/provider.dart';

import 'core/theme/app_theme.dart';
import 'firebase_options.dart';
import 'l10n/app_localizations.dart';
import 'screens/home_shell.dart';
import 'screens/login_screen.dart';
import 'services/api_client.dart';
import 'services/auth_service.dart';
import 'services/cache_service.dart';
import 'services/tts_service.dart';
import 'state/app_state.dart';

Future<void> main() async {
  WidgetsFlutterBinding.ensureInitialized();
  await Firebase.initializeApp(
    options: DefaultFirebaseOptions.currentPlatform,
  );

  final appState = AppState(
    authRepo: FirebaseGoogleAuthRepository(),
    apiClient: CropGuardApiClient(),
    cacheService: CacheService(),
    ttsService: TtsService(),
  );
  await appState.initPreferences();

  runApp(CropGuardApp(appState: appState));
}

class CropGuardApp extends StatelessWidget {
  final AppState appState;

  const CropGuardApp({super.key, required this.appState});

  @override
  Widget build(BuildContext context) {
    return ChangeNotifierProvider<AppState>.value(
      value: appState,
      child: Consumer<AppState>(
        builder: (context, state, _) {
          return MaterialApp(
            title: 'CropGuard',
            debugShowCheckedModeBanner: false,
            theme: AppTheme.build(),
            locale: state.locale,
            supportedLocales: const [
              Locale('en'),
              Locale('mr'),
              Locale('hi'),
            ],
            localizationsDelegates: const [
              AppLocalizations.delegate,
              GlobalMaterialLocalizations.delegate,
              GlobalWidgetsLocalizations.delegate,
              GlobalCupertinoLocalizations.delegate,
            ],
            home: state.user == null ? const LoginScreen() : const HomeShell(),
          );
        },
      ),
    );
  }
}
