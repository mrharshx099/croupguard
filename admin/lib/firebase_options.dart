// Matches Firebase Web app configuration for project cropguard-6f5d3.
import 'package:firebase_core/firebase_core.dart' show FirebaseOptions;
import 'package:flutter/foundation.dart' show kIsWeb;

class DefaultFirebaseOptions {
  static FirebaseOptions get currentPlatform {
    if (kIsWeb) {
      return web;
    }
    throw UnsupportedError('CropGuard Admin is configured for Web.');
  }

  static const FirebaseOptions web = FirebaseOptions(
    apiKey: 'AIzaSyDHighaHWVMXaGsn71YBQpSVCLD_v59P-A',
    appId: '1:529712426938:web:672978f3c49415f548b783',
    messagingSenderId: '529712426938',
    projectId: 'cropguard-6f5d3',
    authDomain: 'cropguard-6f5d3.firebaseapp.com',
    storageBucket: 'cropguard-6f5d3.firebasestorage.app',
  );
}
