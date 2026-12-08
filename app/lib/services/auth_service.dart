import 'package:firebase_auth/firebase_auth.dart';
import 'package:flutter/foundation.dart';
import 'package:google_sign_in/google_sign_in.dart';

class AuthException implements Exception {
  final String code;

  const AuthException(this.code);

  @override
  String toString() => code;
}

class AuthUser {
  final String uid;
  final String? email;
  final String? displayName;

  const AuthUser({
    required this.uid,
    this.email,
    this.displayName,
  });
}

abstract class AuthRepository {
  AuthUser? get currentUser;
  Stream<AuthUser?> authStateChanges();
  Future<AuthUser> signInWithGoogle();
  Future<String> getIdToken({bool forceRefresh = false});
  Future<void> signOut();
}

class FirebaseGoogleAuthRepository implements AuthRepository {
  bool _googleInitialized = false;

  AuthUser? _mapUser(User? user) {
    if (user == null) return null;
    return AuthUser(
      uid: user.uid,
      email: user.email,
      displayName: user.displayName,
    );
  }

  @override
  AuthUser? get currentUser => _mapUser(FirebaseAuth.instance.currentUser);

  @override
  Stream<AuthUser?> authStateChanges() {
    return FirebaseAuth.instance.authStateChanges().map(_mapUser);
  }

  @override
  Future<AuthUser> signInWithGoogle() async {
    UserCredential credential;
    if (kIsWeb) {
      final provider = GoogleAuthProvider();
      provider.setCustomParameters({'prompt': 'select_account'});
      credential = await FirebaseAuth.instance.signInWithPopup(provider);
    } else {
      if (!_googleInitialized) {
        await GoogleSignIn.instance.initialize();
        _googleInitialized = true;
      }
      final account = await GoogleSignIn.instance.authenticate();
      final tokens = account.authentication;
      if (tokens.idToken == null || tokens.idToken!.isEmpty) {
        throw const AuthException('sign_in_failed');
      }
      final oauthCred = GoogleAuthProvider.credential(idToken: tokens.idToken);
      credential = await FirebaseAuth.instance.signInWithCredential(oauthCred);
    }

    final user = credential.user;
    if (user == null) {
      throw const AuthException('sign_in_failed');
    }
    return _mapUser(user)!;
  }

  @override
  Future<String> getIdToken({bool forceRefresh = false}) async {
    final user = FirebaseAuth.instance.currentUser;
    if (user == null) {
      throw const AuthException('not_signed_in');
    }
    final token = await user.getIdToken(forceRefresh);
    if (token == null || token.isEmpty) {
      throw const AuthException('token_unavailable');
    }
    return token;
  }

  @override
  Future<void> signOut() async {
    await FirebaseAuth.instance.signOut();
    if (!kIsWeb && _googleInitialized) {
      await GoogleSignIn.instance.signOut();
    }
  }
}
