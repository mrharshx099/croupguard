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
  String get refreshLabel => 'Refresh';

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
  String coordinatesLabel(String lat, String lon) {
    return 'Coordinates: $lat, $lon';
  }

  @override
  String get soilHealthCard => 'Soil Health Card (Optional N-P-K)';

  @override
  String get nitrogenLabel => 'N (kg/ha)';

  @override
  String get phosphorusLabel => 'P (kg/ha)';

  @override
  String get potassiumLabel => 'K (kg/ha)';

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
  String get devicePairedSuccess => 'ESP32 sensor paired!';

  @override
  String get devicePairFailed => 'Failed to pair sensor';

  @override
  String pairedLabel(String deviceId) {
    return 'Paired: $deviceId';
  }

  @override
  String get noSensorConnected => 'No sensor connected';

  @override
  String get requiredField => 'Required';

  @override
  String get minEightChars => 'Minimum 8 characters';

  @override
  String get manualEntryTitle => 'Manual Soil Reading';

  @override
  String get enterSoilReadingHint => 'Enter soil moisture or soil pH.';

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
  String get ttsVoiceUnavailable =>
      'Voice not available for this language on this device';

  @override
  String get readInEnglishInstead => 'Read in English';

  @override
  String get readWithHindiVoiceApprox => 'Read with Hindi voice (approximate)';

  @override
  String get hindiVoiceInaccurateNote =>
      'Note: Pronunciation may be inaccurate when using the Hindi voice for Marathi.';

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
  String get noPreventiveActions => 'No preventive actions entered yet.';

  @override
  String get dataCompleteness => 'Data completeness';

  @override
  String get leafPhotoTitle => 'Leaf Photo';

  @override
  String get takePhoto => 'Take Leaf Photo';

  @override
  String get chooseFromGallery => 'Choose from Gallery';

  @override
  String get comingSoonLabel => 'Coming soon';

  @override
  String get leafModelComingSoon =>
      'Leaf image saved with your check. AI leaf analysis: Coming soon.';

  @override
  String leafImageSavedId(String imageId) {
    return 'Saved image ID: $imageId';
  }

  @override
  String get leafPhotoAttached => 'Leaf photo attached (AI: Coming soon)';

  @override
  String get leafPhotoSavedBadge => 'Leaf photo saved';

  @override
  String get leafAnalysisSuggestionTitle => 'Leaf Screening Result';

  @override
  String get leafHealthyLabel => 'Healthy Leaf';

  @override
  String leafPredictedCrop(String crop) {
    return 'Detected crop: $crop';
  }

  @override
  String leafConfidencePct(int pct) {
    return 'Confidence: $pct%';
  }

  @override
  String get leafSuggestionNote =>
      'Experimental, not a confirmed diagnosis. Automated visual suggestion only — check the full risk score and consult an agriculture officer before spraying.';

  @override
  String get leafRejectedLowConfidenceTitle =>
      'Photo unclear — could not classify';

  @override
  String leafRejectedLowConfidenceBody(int pct) {
    return 'Confidence was only $pct%. The photo was saved without guessing a disease. Please retake a sharp, well-lit close-up of a single leaf.';
  }

  @override
  String get leafRejectedWrongCropTitle => 'Wrong crop detected';

  @override
  String leafRejectedWrongCropBody(String detectedCrop, String farmCrop) {
    return 'This leaf looks like $detectedCrop, not $farmCrop. The photo was saved without a prediction. Please capture a leaf from your $farmCrop farm.';
  }

  @override
  String get leafUnsupportedDiseasesTitle =>
      'Diseases Not Supported by Leaf AI';

  @override
  String get leafExperimentalBadge => 'Experimental';

  @override
  String get leafUnsureBadge => 'Unsure';

  @override
  String get leafUnsureUnsupportedTitle => 'Unsure — unsupported crop diseases';

  @override
  String get leafUnsureUnsupportedBody =>
      'Unsure: leaf photo AI cannot screen diseases for this crop yet. Please rely on the weather and soil risk check.';

  @override
  String get leafUnsupportedOnionNote =>
      'Purple Blotch and Stemphylium Blight are currently not supported for leaf photo AI detection (please rely on weather/soil risk checks).';

  @override
  String get leafUnsupportedTurmericNote =>
      'Rhizome Rot is not supported by leaf photo AI (root/rhizome disease; checked via farm rules). Leaf Blotch is supported.';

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
  String get noChartScoresYet =>
      'No numeric risk scores recorded yet (rules unconfigured or insufficient data).';

  @override
  String get noAlertsYet => 'No verified High-risk alerts yet.';

  @override
  String get markRead => 'Mark read';

  @override
  String sentLabel(String time) {
    return 'Sent: $time';
  }

  @override
  String get signOut => 'Sign Out';

  @override
  String get farmerFallbackName => 'Farmer';

  @override
  String get cropCotton => 'Cotton';

  @override
  String get cropOnion => 'Onion';

  @override
  String get cropTurmeric => 'Turmeric';

  @override
  String get cropGroundnut => 'Groundnut';

  @override
  String get simulatedModeTitle => 'Simulated Soil Sensor Mode';

  @override
  String get simulatedModeSubtitle =>
      'Demo soil moisture (%) without ESP32 hardware (pH is entered manually)';

  @override
  String get sendSimulatedReading =>
      'Generate & Send Simulated Moisture Reading';

  @override
  String simulatedReadingSaved(String moisture) {
    return 'Simulated moisture reading saved: $moisture%';
  }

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
  String get metricUnavailable => 'unavailable';

  @override
  String get weatherExpired =>
      'Cached weather is older than 24 hours and live Weather API failed — temperature, humidity & rainfall marked as missing.';

  @override
  String get lastUpdated => 'Last updated';

  @override
  String get soilSourceLabel => 'Source';

  @override
  String get sourceSoilSensor => 'Sensor';

  @override
  String get sourceManual => 'Manual';

  @override
  String get sourceSimulated => 'Simulated';

  @override
  String weatherMetricsLine(String temp, String humidity, String rain) {
    return 'Temp: $temp °C • Humidity: $humidity% • Rain: $rain';
  }

  @override
  String forecastRainAddon(String rain) {
    return ' (48h: $rain mm)';
  }

  @override
  String soilMetricsLine(String moisture, String ph) {
    return 'Moisture: $moisture% • pH: $ph';
  }

  @override
  String get stageLabel => 'Stage';

  @override
  String sourceLabel(String source) {
    return 'Source: $source';
  }

  @override
  String get aboutPrivacyTitle => 'About & Privacy';

  @override
  String get aboutPrivacySubtitle =>
      'Project details, data ownership & disclaimers';

  @override
  String get aboutPrivacy =>
      'Your farm data is private to your account. Location and camera are used only with your consent.';

  @override
  String get aboutProjectDescription =>
      'CropGuard is an explainable early-warning system predicting crop disease risk using Weather API, soil readings, crop stage, and insect activity for farmers in Maharashtra.';

  @override
  String get aboutPrivacyDetails =>
      '1. Only you can view or edit your farms, sensor readings, history, and leaf photos.\n2. Location is requested only with your consent to fetch OpenWeatherMap forecasts.\n3. Camera or gallery access is requested only with your consent when attaching a leaf photo.\n4. Unverified rules show \'Demo data, not farming advice\' until replaced with cited university advisories.';

  @override
  String get diseaseBacterialBlight => 'Bacterial Blight';

  @override
  String get diseaseAlternariaLeafSpot => 'Alternaria Leaf Spot';

  @override
  String get diseasePurpleBlotch => 'Purple Blotch';

  @override
  String get diseaseStemphyliumBlight => 'Stemphylium Blight';

  @override
  String get diseaseLeafBlotch => 'Leaf Blotch';

  @override
  String get diseaseRhizomeRot => 'Rhizome Rot';

  @override
  String get diseaseEarlyLeafSpot => 'Early Leaf Spot (Tikka)';

  @override
  String get diseaseLateLeafSpot => 'Late Leaf Spot (Tikka)';

  @override
  String get diseaseRust => 'Rust';

  @override
  String get paramAirTemp => 'Air Temperature';

  @override
  String get paramAirHumidity => 'Air Relative Humidity';

  @override
  String get paramRain24h => '24h Rainfall';

  @override
  String get paramForecastHumidity => '48h Forecast Max Humidity';

  @override
  String get paramForecastRain => '48h Forecast Rainfall';

  @override
  String get paramSoilMoisture => 'Soil Moisture';

  @override
  String get paramSoilPh => 'Soil pH';

  @override
  String get paramSoilN => 'Soil Nitrogen (N)';

  @override
  String get paramSoilP => 'Soil Phosphorus (P)';

  @override
  String get paramSoilK => 'Soil Potassium (K)';

  @override
  String get paramCropStage => 'Crop Growth Stage';

  @override
  String get paramLeafMatch => 'Leaf Photo CNN Match';

  @override
  String get pestWhitefly => 'Whitefly Activity';

  @override
  String get pestBollworm => 'Bollworm Activity';

  @override
  String get pestJassid => 'Jassid Activity';

  @override
  String get pestThrips => 'Thrips Activity';

  @override
  String get pestCaterpillar => 'Caterpillar Activity';

  @override
  String get pestRhizomeFly => 'Rhizome Fly Activity';

  @override
  String get pestShootBorer => 'Shoot Borer Activity';

  @override
  String get pestAphid => 'Aphid Activity';

  @override
  String get pestLeafMiner => 'Leaf Miner Activity';

  @override
  String get stagePreSowing => 'Pre-sowing';

  @override
  String get stageEstablishment => 'Establishment';

  @override
  String get stageVegetative => 'Vegetative';

  @override
  String get stageReproductive => 'Reproductive';

  @override
  String get stageMaturity => 'Maturity';

  @override
  String riskSummaryText(
    String disease,
    String level,
    String score,
    int matchedCount,
    int unmatchedCount,
    String completeness,
  ) {
    return '$disease: $level ($score/100) — $matchedCount matched, $unmatchedCount unmatched ($completeness% data)';
  }

  @override
  String insufficientSummaryText(String disease, String completeness) {
    return 'Not enough data for $disease: $completeness% of rule weight available (minimum 50% required).';
  }

  @override
  String noRulesConfiguredSummaryText(String disease) {
    return 'No configured rules exist for $disease yet.';
  }

  @override
  String paramMatchedReason(String label, String actual, String expected) {
    return '$label is $actual, within favourable range ($expected).';
  }

  @override
  String paramUnmatchedReason(String label, String actual, String expected) {
    return '$label is $actual, outside favourable range ($expected).';
  }

  @override
  String paramMissingReason(String label) {
    return '$label is missing, so it was excluded rather than treated as safe.';
  }

  @override
  String paramNotConfiguredReason(String label) {
    return '$label rule is not configured yet.';
  }

  @override
  String get soilExpired =>
      'Soil reading is older than 24 hours — soil moisture & pH marked as missing.';

  @override
  String get errorUnsupportedImageType => 'Please choose a JPEG or PNG photo';

  @override
  String get errorImageTooLarge => 'Photo is too large (maximum 5 MB).';

  @override
  String get errorNetwork =>
      'Cannot reach server. Check your internet connection.';

  @override
  String get errorUnauthorized =>
      'Sign-in expired or access denied. Please sign in again.';

  @override
  String get errorInvalidDeviceKey => 'Invalid ESP32 device ID or secret key.';

  @override
  String get errorServiceUnavailable =>
      'Server service is temporarily unavailable.';

  @override
  String get errorInvalidInput =>
      'Please check the entered values and try again.';

  @override
  String get errorSignInFailed =>
      'Google Sign-In could not be completed. Please try again.';

  @override
  String get errorUnexpected => 'Something went wrong. Please try again.';

  @override
  String invalidNumberError(String label) {
    return '$label must be a valid number.';
  }

  @override
  String rangeValidationError(String label, String min, String max) {
    return '$label must be between $min and $max.';
  }

  @override
  String serverHealthDetails(String status, String firebase, String weather) {
    return '$status (Firebase: $firebase, Weather: $weather)';
  }

  @override
  String get statusReady => 'Ready';

  @override
  String get statusNotReady => 'Not configured';

  @override
  String get soilCardTitle => 'Soil Readings';

  @override
  String soilMoistureLine(String moisture) {
    return 'Moisture: $moisture%';
  }

  @override
  String soilPhLine(String ph) {
    return 'pH: $ph';
  }

  @override
  String get soilValueMissing => 'Missing';

  @override
  String get moistureExpiredLabel => 'Moisture expired (>24h)';

  @override
  String get phExpiredLabel => 'pH expired (>30d)';

  @override
  String get soilPhCardTitle => 'Soil pH (Farmer Entry)';

  @override
  String get soilPhHealthCardHint =>
      'Enter pH from your Soil Health Card (0-14). Saved separately and stays valid for 30 days.';

  @override
  String get saveSoilPh => 'Save Soil pH';

  @override
  String get soilPhSaved => 'Soil pH saved';

  @override
  String get manualMoistureHint =>
      'Optional manual soil moisture (%) when ESP32 is offline.';

  @override
  String get esp32MoistureNote =>
      'ESP32 measures soil moisture only (0-100%). Enter pH manually above.';
}
