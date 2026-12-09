import 'package:firebase_auth/firebase_auth.dart';
import 'package:flutter/foundation.dart';

class AdminAuthException implements Exception {
  final String code;
  final String message;

  const AdminAuthException(this.code, this.message);

  @override
  String toString() => message;
}

class AdminUser {
  final String uid;
  final String? email;
  final String? displayName;
  final bool isAdmin;

  const AdminUser({
    required this.uid,
    this.email,
    this.displayName,
    required this.isAdmin,
  });
}

abstract class AdminAuthRepository {
  Future<AdminUser?> currentAdminUser();
  Future<AdminUser> signInWithGoogleAsAdmin();
  Future<String> getIdToken({bool forceRefresh = false});
  Future<void> signOut();
}

class FirebaseAdminAuthRepository implements AdminAuthRepository {
  Future<AdminUser?> _verifyAdminClaim(User? user) async {
    if (user == null) return null;
    final tokenResult = await user.getIdTokenResult(true);
    final isAdmin = tokenResult.claims?['admin'] == true;
    return AdminUser(
      uid: user.uid,
      email: user.email,
      displayName: user.displayName,
      isAdmin: isAdmin,
    );
  }

  @override
  Future<AdminUser?> currentAdminUser() async {
    final user = FirebaseAuth.instance.currentUser;
    if (user == null) return null;
    final mapped = await _verifyAdminClaim(user);
    if (mapped != null && !mapped.isAdmin) {
      await FirebaseAuth.instance.signOut();
      return null;
    }
    return mapped;
  }

  @override
  Future<AdminUser> signInWithGoogleAsAdmin() async {
    if (!kIsWeb) {
      throw const AdminAuthException(
        'unsupported_platform',
        'CropGuard Admin runs on Flutter Web.',
      );
    }
    final provider = GoogleAuthProvider();
    provider.setCustomParameters({'prompt': 'select_account'});
    final credential = await FirebaseAuth.instance.signInWithPopup(provider);
    final mapped = await _verifyAdminClaim(credential.user);
    if (mapped == null) {
      throw const AdminAuthException(
        'sign_in_failed',
        'Google Sign-In did not return a user.',
      );
    }
    if (!mapped.isAdmin) {
      await FirebaseAuth.instance.signOut();
      throw const AdminAuthException(
        'admin_claim_required',
        'Access denied: this Google account does not have the admin custom claim.',
      );
    }
    return mapped;
  }

  @override
  Future<String> getIdToken({bool forceRefresh = false}) async {
    final user = FirebaseAuth.instance.currentUser;
    if (user == null) {
      throw const AdminAuthException('not_signed_in', 'Sign in first.');
    }
    final token = await user.getIdToken(forceRefresh);
    if (token == null || token.isEmpty) {
      throw const AdminAuthException('token_unavailable', 'ID token missing.');
    }
    return token;
  }

  @override
  Future<void> signOut() async {
    await FirebaseAuth.instance.signOut();
  }
}
