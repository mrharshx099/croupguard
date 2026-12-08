// ignore: unused_import
import 'package:intl/intl.dart' as intl;

import 'app_localizations.dart';

// ignore_for_file: type=lint

/// The translations for English (`en`).
class AppLocalizationsEn extends AppLocalizations {
  AppLocalizationsEn([String locale = 'en']) : super(locale);

  @override
  String get appTitle => 'CropGuard';

  @override
  String get appSubtitle => 'Early Crop Disease Risk Warning';

  @override
  String get chooseLanguage => 'Choose Language';

  @override
  String get signInWithGoogle => 'Sign in with Google';

  @override
  String get signingIn => 'Signing in...';

  @override
  String get backendUrl => 'Backend Server URL';

  @override
  String get testConnection => 'Test Server';

  @override
  String get serverReachable => 'Server reachable';

  @override
  String get serverError => 'Server error';

  @override
  String get dashboard => 'Dashboard';

  @override
  String get history => 'History';

  @override
  String get alerts => 'Alerts';

  @override
  String get settings => 'Settings';

  @override
  String get setupFarm => 'Farm & Crop Setup';

  @override
  String get editFarm => 'Edit Farm';

  @override
  String get createFarm => 'Add Farm';

  @override
  String get farmName => 'Farm / Plot Name';

  @override
  String get selectCrop => 'Select Crop';

  @override
  String get sowingDate => 'Sowing Date';

  @override
  String get location => 'Farm Location';

  @override
  String get useGps => 'Use GPS Location';

  @override
  String get selectDistrict => 'Or Select Maharashtra District';

  @override
  String get soilHealthCard => 'Soil Health Card (Optional N-P-K)';

  @override
  String get saveFarm => 'Save Farm';

  @override
  String get pairSensor => 'Sensor & Soil Entry';

  @override
  String get esp32DeviceId => 'ESP32 Device ID';

  @override
  String get esp32DeviceKey => 'Device Secret Key';

  @override
  String get pairDeviceBtn => 'Pair ESP32 Sensor';

  @override
  String get manualEntryTitle => 'Manual Soil Reading';

  @override
  String get soilMoisturePct => 'Soil Moisture (%)';

  @override
  String get soilPh => 'Soil pH (0 - 14)';

  @override
  String get saveReading => 'Save Soil Reading';

  @override
  String get runRiskCheck => 'Check Disease Risk';

  @override
  String get checkingRisk => 'Checking risk...';

  @override
  String get insectActivity => 'Insect Activity on Farm';

  @override
  String get pestNone => 'None';

  @override
  String get pestLow => 'Low';

  @override
  String get pestHigh => 'High';

  @override
  String get whyThisRisk => 'Why this risk?';

  @override
  String get readAloud => 'Read Aloud';

  @override
  String get stopReading => 'Stop';

  @override
  String get riskLow => 'LOW RISK';

  @override
  String get riskMedium => 'MEDIUM RISK';

  @override
  String get riskHigh => 'HIGH RISK';

  @override
  String get riskInsufficient => 'NOT ENOUGH DATA';

  @override
  String get notConfiguredBadge => 'Rules not configured yet';

  @override
  String get unverifiedWarning => 'Demo data, not farming advice';

  @override
  String get notEnoughDataExplain =>
      'Not enough configured or available readings yet. Missing inputs are never treated as safe.';

  @override
  String get matchedFactors => 'Matched Risk Factors';

  @override
  String get unmatchedFactors => 'Unmatched Factors';

  @override
  String get missingFactors => 'Missing Inputs (Excluded)';

  @override
  String get notConfiguredFactors => 'Not Configured Parameters';

  @override
  String get preventiveActions => 'Preventive Actions';

  @override
  String get noPreventiveActions =>
      'No verified preventive actions entered yet.';

  @override
  String get dataCompleteness => 'Data completeness';

  @override
  String get leafPhotoTitle => 'Leaf Photo';

  @override
  String get takePhoto => 'Take Leaf Photo';

  @override
  String get chooseFromGallery => 'Choose from Gallery';

  @override
  String get leafModelNotReady =>
      'Leaf image saved on backend. AI leaf model is not trained yet (Phase 6).';

  @override
  String get consentLocationTitle => 'Location Permission';

  @override
  String get consentLocationBody =>
      'CropGuard uses your farm location only to fetch local weather forecasts from OpenWeatherMap. You can choose a Maharashtra district manually instead.';

  @override
  String get consentCameraTitle => 'Camera & Photo Permission';

  @override
  String get consentCameraBody =>
      'CropGuard accesses your camera or gallery only when you attach a leaf photo for your farm check.';

  @override
  String get allow => 'Allow';

  @override
  String get cancel => 'Cancel';

  @override
  String get offlineCachedBanner =>
      'Showing last cached result (offline or server unreachable).';

  @override
  String get noFarmsYet =>
      'No farms added yet. Tap \'Add Farm\' to get started.';

  @override
  String get noAssessmentsYet => 'No risk checks recorded yet.';

  @override
  String get noAlertsYet => 'No verified High-risk alerts yet.';

  @override
  String get signOut => 'Sign Out';

  @override
  String get cropCotton => 'Cotton';

  @override
  String get cropOnion => 'Onion';

  @override
  String get cropTurmeric => 'Turmeric';

  @override
  String get cropGroundnut => 'Groundnut';

  @override
  String get aboutPrivacy =>
      'Your farm data is private to your account. Location and camera are used only with your consent.';

  @override
  String get simulatedModeTitle => 'Simulated Soil Sensor Mode';

  @override
  String get simulatedModeSubtitle =>
      'Demo soil moisture & pH without ESP32 hardware';

  @override
  String get sendSimulatedReading => 'Generate & Send Simulated Soil Reading';

  @override
  String get weatherTitle => 'Local Weather';

  @override
  String get weatherSource => 'Source: Weather API';

  @override
  String get weatherCachedLabel => 'Cached';

  @override
  String get weatherStaleLabel => 'Cached (Stale)';

  @override
  String get weatherUnavailable =>
      'Weather API unavailable — temperature, humidity & rainfall marked as missing.';

  @override
  String get weatherExpired =>
      'Cached weather is older than 24 hours and live Weather API failed — temperature, humidity & rainfall marked as missing.';

  @override
  String get lastUpdated => 'Last updated';

  @override
  String get soilSourceLabel => 'Source';
}
