import 'dart:async';

import 'package:firebase_core/firebase_core.dart';
import 'package:firebase_messaging/firebase_messaging.dart';
import 'package:flutter/foundation.dart';

abstract class FcmTokenRepository {
  Future<String?> requestPermissionAndGetToken();
  Stream<String> onTokenRefresh();
}

class FirebaseFcmTokenRepository implements FcmTokenRepository {
  @override
  Future<String?> requestPermissionAndGetToken() async {
    if (kIsWeb || Firebase.apps.isEmpty) {
      // Web push requires a VAPID key; Android handles direct FCM registration.
      return null;
    }
    try {
      final messaging = FirebaseMessaging.instance;
      final settings = await messaging.requestPermission(
        alert: true,
        badge: true,
        sound: true,
      );
      if (settings.authorizationStatus == AuthorizationStatus.denied) {
        return null;
      }
      await messaging.register();
      final token = await messaging.onRegistered.first.timeout(
        const Duration(seconds: 5),
      );
      if (token.trim().isEmpty) return null;
      return token.trim();
    } catch (_) {
      return null;
    }
  }

  @override
  Stream<String> onTokenRefresh() {
    if (kIsWeb || Firebase.apps.isEmpty) {
      return const Stream.empty();
    }
    try {
      return FirebaseMessaging.instance.onRegistered;
    } catch (_) {
      return const Stream.empty();
    }
  }
}
