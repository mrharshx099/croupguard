import 'package:firebase_core/firebase_core.dart';
import 'package:flutter/material.dart';
import 'package:provider/provider.dart';

import 'firebase_options.dart';
import 'screens/admin_login_screen.dart';
import 'screens/admin_shell.dart';
import 'services/admin_api_client.dart';
import 'services/admin_auth_service.dart';
import 'state/admin_state.dart';

Future<void> main() async {
  WidgetsFlutterBinding.ensureInitialized();
  await Firebase.initializeApp(
    options: DefaultFirebaseOptions.currentPlatform,
  );
  const envBackendUrl = String.fromEnvironment(
    'BACKEND_BASE_URL',
    defaultValue: 'http://127.0.0.1:8000/api/v1',
  );
  final state = AdminState(
    authRepo: FirebaseAdminAuthRepository(),
    apiClient: AdminApiClient(),
    initialBackendUrl: envBackendUrl,
  );
  await state.restoreSession();
  runApp(CropGuardAdminApp(adminState: state));
}

class CropGuardAdminApp extends StatelessWidget {
  final AdminState adminState;

  const CropGuardAdminApp({super.key, required this.adminState});

  @override
  Widget build(BuildContext context) {
    return ChangeNotifierProvider<AdminState>.value(
      value: adminState,
      child: MaterialApp(
        title: 'CropGuard Admin',
        debugShowCheckedModeBanner: false,
        theme: ThemeData(
          colorScheme: ColorScheme.fromSeed(
            seedColor: const Color(0xFF1B6B3A),
            brightness: Brightness.light,
          ),
          useMaterial3: true,
        ),
        home: Consumer<AdminState>(
          builder: (context, state, _) {
            final user = state.user;
            if (user == null || !user.isAdmin) {
              return const AdminLoginScreen();
            }
            return const AdminShell();
          },
        ),
      ),
    );
  }
}
