import 'dart:async';

import 'package:flutter/foundation.dart';
import 'package:flutter/widgets.dart';
import 'package:flutter_localizations/flutter_localizations.dart';
import 'package:intl/intl.dart' as intl;

import 'app_localizations_en.dart';
import 'app_localizations_hi.dart';
import 'app_localizations_mr.dart';

// ignore_for_file: type=lint

/// Callers can lookup localized strings with an instance of AppLocalizations
/// returned by `AppLocalizations.of(context)`.
///
/// Applications need to include `AppLocalizations.delegate()` in their app's
/// `localizationDelegates` list, and the locales they support in the app's
/// `supportedLocales` list. For example:
///
/// ```dart
/// import 'l10n/app_localizations.dart';
///
/// return MaterialApp(
///   localizationsDelegates: AppLocalizations.localizationsDelegates,
///   supportedLocales: AppLocalizations.supportedLocales,
///   home: MyApplicationHome(),
/// );
/// ```
///
/// ## Update pubspec.yaml
///
/// Please make sure to update your pubspec.yaml to include the following
/// packages:
///
/// ```yaml
/// dependencies:
///   # Internationalization support.
///   flutter_localizations:
///     sdk: flutter
///   intl: any # Use the pinned version from flutter_localizations
///
///   # Rest of dependencies
/// ```
///
/// ## iOS Applications
///
/// iOS applications define key application metadata, including supported
/// locales, in an Info.plist file that is built into the application bundle.
/// To configure the locales supported by your app, you’ll need to edit this
/// file.
///
/// First, open your project’s ios/Runner.xcworkspace Xcode workspace file.
/// Then, in the Project Navigator, open the Info.plist file under the Runner
/// project’s Runner folder.
///
/// Next, select the Information Property List item, select Add Item from the
/// Editor menu, then select Localizations from the pop-up menu.
///
/// Select and expand the newly-created Localizations item then, for each
/// locale your application supports, add a new item and select the locale
/// you wish to add from the pop-up menu in the Value field. This list should
/// be consistent with the languages listed in the AppLocalizations.supportedLocales
/// property.
abstract class AppLocalizations {
  AppLocalizations(String locale)
    : localeName = intl.Intl.canonicalizedLocale(locale.toString());

  final String localeName;

  static AppLocalizations? of(BuildContext context) {
    return Localizations.of<AppLocalizations>(context, AppLocalizations);
  }

  static const LocalizationsDelegate<AppLocalizations> delegate =
      _AppLocalizationsDelegate();

  /// A list of this localizations delegate along with the default localizations
  /// delegates.
  ///
  /// Returns a list of localizations delegates containing this delegate along with
  /// GlobalMaterialLocalizations.delegate, GlobalCupertinoLocalizations.delegate,
  /// and GlobalWidgetsLocalizations.delegate.
  ///
  /// Additional delegates can be added by appending to this list in
  /// MaterialApp. This list does not have to be used at all if a custom list
  /// of delegates is preferred or required.
  static const List<LocalizationsDelegate<dynamic>> localizationsDelegates =
      <LocalizationsDelegate<dynamic>>[
        delegate,
        GlobalMaterialLocalizations.delegate,
        GlobalCupertinoLocalizations.delegate,
        GlobalWidgetsLocalizations.delegate,
      ];

  /// A list of this localizations delegate's supported locales.
  static const List<Locale> supportedLocales = <Locale>[
    Locale('en'),
    Locale('hi'),
    Locale('mr'),
  ];

  /// No description provided for @appTitle.
  ///
  /// In en, this message translates to:
  /// **'CropGuard'**
  String get appTitle;

  /// No description provided for @appSubtitle.
  ///
  /// In en, this message translates to:
  /// **'Early Crop Disease Risk Warning'**
  String get appSubtitle;

  /// No description provided for @chooseLanguage.
  ///
  /// In en, this message translates to:
  /// **'Choose Language'**
  String get chooseLanguage;

  /// No description provided for @signInWithGoogle.
  ///
  /// In en, this message translates to:
  /// **'Sign in with Google'**
  String get signInWithGoogle;

  /// No description provided for @signingIn.
  ///
  /// In en, this message translates to:
  /// **'Signing in...'**
  String get signingIn;

  /// No description provided for @backendUrl.
  ///
  /// In en, this message translates to:
  /// **'Backend Server URL'**
  String get backendUrl;

  /// No description provided for @testConnection.
  ///
  /// In en, this message translates to:
  /// **'Test Server'**
  String get testConnection;

  /// No description provided for @serverReachable.
  ///
  /// In en, this message translates to:
  /// **'Server reachable'**
  String get serverReachable;

  /// No description provided for @serverError.
  ///
  /// In en, this message translates to:
  /// **'Server error'**
  String get serverError;

  /// No description provided for @dashboard.
  ///
  /// In en, this message translates to:
  /// **'Dashboard'**
  String get dashboard;

  /// No description provided for @history.
  ///
  /// In en, this message translates to:
  /// **'History'**
  String get history;

  /// No description provided for @alerts.
  ///
  /// In en, this message translates to:
  /// **'Alerts'**
  String get alerts;

  /// No description provided for @settings.
  ///
  /// In en, this message translates to:
  /// **'Settings'**
  String get settings;

  /// No description provided for @refreshLabel.
  ///
  /// In en, this message translates to:
  /// **'Refresh'**
  String get refreshLabel;

  /// No description provided for @setupFarm.
  ///
  /// In en, this message translates to:
  /// **'Farm & Crop Setup'**
  String get setupFarm;

  /// No description provided for @editFarm.
  ///
  /// In en, this message translates to:
  /// **'Edit Farm'**
  String get editFarm;

  /// No description provided for @createFarm.
  ///
  /// In en, this message translates to:
  /// **'Add Farm'**
  String get createFarm;

  /// No description provided for @farmName.
  ///
  /// In en, this message translates to:
  /// **'Farm / Plot Name'**
  String get farmName;

  /// No description provided for @selectCrop.
  ///
  /// In en, this message translates to:
  /// **'Select Crop'**
  String get selectCrop;

  /// No description provided for @sowingDate.
  ///
  /// In en, this message translates to:
  /// **'Sowing Date'**
  String get sowingDate;

  /// No description provided for @location.
  ///
  /// In en, this message translates to:
  /// **'Farm Location'**
  String get location;

  /// No description provided for @useGps.
  ///
  /// In en, this message translates to:
  /// **'Use GPS Location'**
  String get useGps;

  /// No description provided for @selectDistrict.
  ///
  /// In en, this message translates to:
  /// **'Or Select Maharashtra District'**
  String get selectDistrict;

  /// No description provided for @coordinatesLabel.
  ///
  /// In en, this message translates to:
  /// **'Coordinates: {lat}, {lon}'**
  String coordinatesLabel(String lat, String lon);

  /// No description provided for @soilHealthCard.
  ///
  /// In en, this message translates to:
  /// **'Soil Health Card (Optional N-P-K)'**
  String get soilHealthCard;

  /// No description provided for @nitrogenLabel.
  ///
  /// In en, this message translates to:
  /// **'N (kg/ha)'**
  String get nitrogenLabel;

  /// No description provided for @phosphorusLabel.
  ///
  /// In en, this message translates to:
  /// **'P (kg/ha)'**
  String get phosphorusLabel;

  /// No description provided for @potassiumLabel.
  ///
  /// In en, this message translates to:
  /// **'K (kg/ha)'**
  String get potassiumLabel;

  /// No description provided for @saveFarm.
  ///
  /// In en, this message translates to:
  /// **'Save Farm'**
  String get saveFarm;

  /// No description provided for @pairSensor.
  ///
  /// In en, this message translates to:
  /// **'Sensor & Soil Entry'**
  String get pairSensor;

  /// No description provided for @esp32DeviceId.
  ///
  /// In en, this message translates to:
  /// **'ESP32 Device ID'**
  String get esp32DeviceId;

  /// No description provided for @esp32DeviceKey.
  ///
  /// In en, this message translates to:
  /// **'Device Secret Key'**
  String get esp32DeviceKey;

  /// No description provided for @pairDeviceBtn.
  ///
  /// In en, this message translates to:
  /// **'Pair ESP32 Sensor'**
  String get pairDeviceBtn;

  /// No description provided for @devicePairedSuccess.
  ///
  /// In en, this message translates to:
  /// **'ESP32 sensor paired!'**
  String get devicePairedSuccess;

  /// No description provided for @devicePairFailed.
  ///
  /// In en, this message translates to:
  /// **'Failed to pair sensor'**
  String get devicePairFailed;

  /// No description provided for @pairedLabel.
  ///
  /// In en, this message translates to:
  /// **'Paired: {deviceId}'**
  String pairedLabel(String deviceId);

  /// No description provided for @noSensorConnected.
  ///
  /// In en, this message translates to:
  /// **'No sensor connected'**
  String get noSensorConnected;

  /// No description provided for @requiredField.
  ///
  /// In en, this message translates to:
  /// **'Required'**
  String get requiredField;

  /// No description provided for @minEightChars.
  ///
  /// In en, this message translates to:
  /// **'Minimum 8 characters'**
  String get minEightChars;

  /// No description provided for @manualEntryTitle.
  ///
  /// In en, this message translates to:
  /// **'Manual Soil Reading'**
  String get manualEntryTitle;

  /// No description provided for @enterSoilReadingHint.
  ///
  /// In en, this message translates to:
  /// **'Enter soil moisture or soil pH.'**
  String get enterSoilReadingHint;

  /// No description provided for @soilMoisturePct.
  ///
  /// In en, this message translates to:
  /// **'Soil Moisture (%)'**
  String get soilMoisturePct;

  /// No description provided for @soilPh.
  ///
  /// In en, this message translates to:
  /// **'Soil pH (0 - 14)'**
  String get soilPh;

  /// No description provided for @saveReading.
  ///
  /// In en, this message translates to:
  /// **'Save Soil Reading'**
  String get saveReading;

  /// No description provided for @runRiskCheck.
  ///
  /// In en, this message translates to:
  /// **'Check Disease Risk'**
  String get runRiskCheck;

  /// No description provided for @checkingRisk.
  ///
  /// In en, this message translates to:
  /// **'Checking risk...'**
  String get checkingRisk;

  /// No description provided for @insectActivity.
  ///
  /// In en, this message translates to:
  /// **'Insect Activity on Farm'**
  String get insectActivity;

  /// No description provided for @pestNone.
  ///
  /// In en, this message translates to:
  /// **'None'**
  String get pestNone;

  /// No description provided for @pestLow.
  ///
  /// In en, this message translates to:
  /// **'Low'**
  String get pestLow;

  /// No description provided for @pestHigh.
  ///
  /// In en, this message translates to:
  /// **'High'**
  String get pestHigh;

  /// No description provided for @whyThisRisk.
  ///
  /// In en, this message translates to:
  /// **'Why this risk?'**
  String get whyThisRisk;

  /// No description provided for @readAloud.
  ///
  /// In en, this message translates to:
  /// **'Read Aloud'**
  String get readAloud;

  /// No description provided for @stopReading.
  ///
  /// In en, this message translates to:
  /// **'Stop'**
  String get stopReading;

  /// No description provided for @ttsVoiceUnavailable.
  ///
  /// In en, this message translates to:
  /// **'Voice not available for this language on this device'**
  String get ttsVoiceUnavailable;

  /// No description provided for @readInEnglishInstead.
  ///
  /// In en, this message translates to:
  /// **'Read in English'**
  String get readInEnglishInstead;

  /// No description provided for @readWithHindiVoiceApprox.
  ///
  /// In en, this message translates to:
  /// **'Read with Hindi voice (approximate)'**
  String get readWithHindiVoiceApprox;

  /// No description provided for @hindiVoiceInaccurateNote.
  ///
  /// In en, this message translates to:
  /// **'Note: Pronunciation may be inaccurate when using the Hindi voice for Marathi.'**
  String get hindiVoiceInaccurateNote;

  /// No description provided for @riskLow.
  ///
  /// In en, this message translates to:
  /// **'LOW RISK'**
  String get riskLow;

  /// No description provided for @riskMedium.
  ///
  /// In en, this message translates to:
  /// **'MEDIUM RISK'**
  String get riskMedium;

  /// No description provided for @riskHigh.
  ///
  /// In en, this message translates to:
  /// **'HIGH RISK'**
  String get riskHigh;

  /// No description provided for @riskInsufficient.
  ///
  /// In en, this message translates to:
  /// **'NOT ENOUGH DATA'**
  String get riskInsufficient;

  /// No description provided for @notConfiguredBadge.
  ///
  /// In en, this message translates to:
  /// **'Rules not configured yet'**
  String get notConfiguredBadge;

  /// No description provided for @unverifiedWarning.
  ///
  /// In en, this message translates to:
  /// **'Demo data, not farming advice'**
  String get unverifiedWarning;

  /// No description provided for @notEnoughDataExplain.
  ///
  /// In en, this message translates to:
  /// **'Not enough configured or available readings yet. Missing inputs are never treated as safe.'**
  String get notEnoughDataExplain;

  /// No description provided for @matchedFactors.
  ///
  /// In en, this message translates to:
  /// **'Matched Risk Factors'**
  String get matchedFactors;

  /// No description provided for @unmatchedFactors.
  ///
  /// In en, this message translates to:
  /// **'Unmatched Factors'**
  String get unmatchedFactors;

  /// No description provided for @missingFactors.
  ///
  /// In en, this message translates to:
  /// **'Missing Inputs (Excluded)'**
  String get missingFactors;

  /// No description provided for @notConfiguredFactors.
  ///
  /// In en, this message translates to:
  /// **'Not Configured Parameters'**
  String get notConfiguredFactors;

  /// No description provided for @preventiveActions.
  ///
  /// In en, this message translates to:
  /// **'Preventive Actions'**
  String get preventiveActions;

  /// No description provided for @noPreventiveActions.
  ///
  /// In en, this message translates to:
  /// **'No preventive actions entered yet.'**
  String get noPreventiveActions;

  /// No description provided for @dataCompleteness.
  ///
  /// In en, this message translates to:
  /// **'Data completeness'**
  String get dataCompleteness;

  /// No description provided for @leafPhotoTitle.
  ///
  /// In en, this message translates to:
  /// **'Leaf Photo'**
  String get leafPhotoTitle;

  /// No description provided for @takePhoto.
  ///
  /// In en, this message translates to:
  /// **'Take Leaf Photo'**
  String get takePhoto;

  /// No description provided for @chooseFromGallery.
  ///
  /// In en, this message translates to:
  /// **'Choose from Gallery'**
  String get chooseFromGallery;

  /// No description provided for @comingSoonLabel.
  ///
  /// In en, this message translates to:
  /// **'Coming soon'**
  String get comingSoonLabel;

  /// No description provided for @leafModelComingSoon.
  ///
  /// In en, this message translates to:
  /// **'Leaf image saved with your check. AI leaf analysis: Coming soon.'**
  String get leafModelComingSoon;

  /// No description provided for @leafImageSavedId.
  ///
  /// In en, this message translates to:
  /// **'Saved image ID: {imageId}'**
  String leafImageSavedId(String imageId);

  /// No description provided for @leafPhotoAttached.
  ///
  /// In en, this message translates to:
  /// **'Leaf photo attached (AI: Coming soon)'**
  String get leafPhotoAttached;

  /// No description provided for @leafPhotoSavedBadge.
  ///
  /// In en, this message translates to:
  /// **'Leaf photo saved'**
  String get leafPhotoSavedBadge;

  /// No description provided for @leafAnalysisSuggestionTitle.
  ///
  /// In en, this message translates to:
  /// **'Leaf Screening Result'**
  String get leafAnalysisSuggestionTitle;

  /// No description provided for @leafHealthyLabel.
  ///
  /// In en, this message translates to:
  /// **'Healthy Leaf'**
  String get leafHealthyLabel;

  /// No description provided for @leafPredictedCrop.
  ///
  /// In en, this message translates to:
  /// **'Detected crop: {crop}'**
  String leafPredictedCrop(String crop);

  /// No description provided for @leafConfidencePct.
  ///
  /// In en, this message translates to:
  /// **'Confidence: {pct}%'**
  String leafConfidencePct(int pct);

  /// No description provided for @leafSuggestionNote.
  ///
  /// In en, this message translates to:
  /// **'Experimental, not a confirmed diagnosis. Automated visual suggestion only — check the full risk score and consult an agriculture officer before spraying.'**
  String get leafSuggestionNote;

  /// No description provided for @leafRejectedLowConfidenceTitle.
  ///
  /// In en, this message translates to:
  /// **'Photo unclear — could not classify'**
  String get leafRejectedLowConfidenceTitle;

  /// No description provided for @leafRejectedLowConfidenceBody.
  ///
  /// In en, this message translates to:
  /// **'Confidence was only {pct}%. The photo was saved without guessing a disease. Please retake a sharp, well-lit close-up of a single leaf.'**
  String leafRejectedLowConfidenceBody(int pct);

  /// No description provided for @leafRejectedWrongCropTitle.
  ///
  /// In en, this message translates to:
  /// **'Wrong crop detected'**
  String get leafRejectedWrongCropTitle;

  /// No description provided for @leafRejectedWrongCropBody.
  ///
  /// In en, this message translates to:
  /// **'This leaf looks like {detectedCrop}, not {farmCrop}. The photo was saved without a prediction. Please capture a leaf from your {farmCrop} farm.'**
  String leafRejectedWrongCropBody(String detectedCrop, String farmCrop);

  /// No description provided for @leafUnsupportedDiseasesTitle.
  ///
  /// In en, this message translates to:
  /// **'Diseases Not Supported by Leaf AI'**
  String get leafUnsupportedDiseasesTitle;

  /// No description provided for @leafExperimentalBadge.
  ///
  /// In en, this message translates to:
  /// **'Experimental'**
  String get leafExperimentalBadge;

  /// No description provided for @leafUnsureBadge.
  ///
  /// In en, this message translates to:
  /// **'Unsure'**
  String get leafUnsureBadge;

  /// No description provided for @leafUnsureUnsupportedTitle.
  ///
  /// In en, this message translates to:
  /// **'Unsure — unsupported crop diseases'**
  String get leafUnsureUnsupportedTitle;

  /// No description provided for @leafUnsureUnsupportedBody.
  ///
  /// In en, this message translates to:
  /// **'Unsure: leaf photo AI cannot screen diseases for this crop yet. Please rely on the weather and soil risk check.'**
  String get leafUnsureUnsupportedBody;

  /// No description provided for @leafUnsupportedOnionNote.
  ///
  /// In en, this message translates to:
  /// **'Purple Blotch and Stemphylium Blight are currently not supported for leaf photo AI detection (please rely on weather/soil risk checks).'**
  String get leafUnsupportedOnionNote;

  /// No description provided for @leafUnsupportedTurmericNote.
  ///
  /// In en, this message translates to:
  /// **'Rhizome Rot is not supported by leaf photo AI (root/rhizome disease; checked via farm rules). Leaf Blotch is supported.'**
  String get leafUnsupportedTurmericNote;

  /// No description provided for @consentLocationTitle.
  ///
  /// In en, this message translates to:
  /// **'Location Permission'**
  String get consentLocationTitle;

  /// No description provided for @consentLocationBody.
  ///
  /// In en, this message translates to:
  /// **'CropGuard uses your farm location only to fetch local weather forecasts from OpenWeatherMap. You can choose a Maharashtra district manually instead.'**
  String get consentLocationBody;

  /// No description provided for @consentCameraTitle.
  ///
  /// In en, this message translates to:
  /// **'Camera & Photo Permission'**
  String get consentCameraTitle;

  /// No description provided for @consentCameraBody.
  ///
  /// In en, this message translates to:
  /// **'CropGuard accesses your camera or gallery only when you attach a leaf photo for your farm check.'**
  String get consentCameraBody;

  /// No description provided for @allow.
  ///
  /// In en, this message translates to:
  /// **'Allow'**
  String get allow;

  /// No description provided for @cancel.
  ///
  /// In en, this message translates to:
  /// **'Cancel'**
  String get cancel;

  /// No description provided for @offlineCachedBanner.
  ///
  /// In en, this message translates to:
  /// **'Showing last cached result (offline or server unreachable).'**
  String get offlineCachedBanner;

  /// No description provided for @noFarmsYet.
  ///
  /// In en, this message translates to:
  /// **'No farms added yet. Tap \'Add Farm\' to get started.'**
  String get noFarmsYet;

  /// No description provided for @noAssessmentsYet.
  ///
  /// In en, this message translates to:
  /// **'No risk checks recorded yet.'**
  String get noAssessmentsYet;

  /// No description provided for @noChartScoresYet.
  ///
  /// In en, this message translates to:
  /// **'No numeric risk scores recorded yet (rules unconfigured or insufficient data).'**
  String get noChartScoresYet;

  /// No description provided for @noAlertsYet.
  ///
  /// In en, this message translates to:
  /// **'No verified High-risk alerts yet.'**
  String get noAlertsYet;

  /// No description provided for @markRead.
  ///
  /// In en, this message translates to:
  /// **'Mark read'**
  String get markRead;

  /// No description provided for @sentLabel.
  ///
  /// In en, this message translates to:
  /// **'Sent: {time}'**
  String sentLabel(String time);

  /// No description provided for @signOut.
  ///
  /// In en, this message translates to:
  /// **'Sign Out'**
  String get signOut;

  /// No description provided for @farmerFallbackName.
  ///
  /// In en, this message translates to:
  /// **'Farmer'**
  String get farmerFallbackName;

  /// No description provided for @cropCotton.
  ///
  /// In en, this message translates to:
  /// **'Cotton'**
  String get cropCotton;

  /// No description provided for @cropOnion.
  ///
  /// In en, this message translates to:
  /// **'Onion'**
  String get cropOnion;

  /// No description provided for @cropTurmeric.
  ///
  /// In en, this message translates to:
  /// **'Turmeric'**
  String get cropTurmeric;

  /// No description provided for @cropGroundnut.
  ///
  /// In en, this message translates to:
  /// **'Groundnut'**
  String get cropGroundnut;

  /// No description provided for @simulatedModeTitle.
  ///
  /// In en, this message translates to:
  /// **'Simulated Soil Sensor Mode'**
  String get simulatedModeTitle;

  /// No description provided for @simulatedModeSubtitle.
  ///
  /// In en, this message translates to:
  /// **'Demo soil moisture (%) without ESP32 hardware (pH is entered manually)'**
  String get simulatedModeSubtitle;

  /// No description provided for @sendSimulatedReading.
  ///
  /// In en, this message translates to:
  /// **'Generate & Send Simulated Moisture Reading'**
  String get sendSimulatedReading;

  /// No description provided for @simulatedReadingSaved.
  ///
  /// In en, this message translates to:
  /// **'Simulated moisture reading saved: {moisture}%'**
  String simulatedReadingSaved(String moisture);

  /// No description provided for @weatherTitle.
  ///
  /// In en, this message translates to:
  /// **'Local Weather'**
  String get weatherTitle;

  /// No description provided for @weatherSource.
  ///
  /// In en, this message translates to:
  /// **'Source: Weather API'**
  String get weatherSource;

  /// No description provided for @weatherCachedLabel.
  ///
  /// In en, this message translates to:
  /// **'Cached'**
  String get weatherCachedLabel;

  /// No description provided for @weatherStaleLabel.
  ///
  /// In en, this message translates to:
  /// **'Cached (Stale)'**
  String get weatherStaleLabel;

  /// No description provided for @weatherUnavailable.
  ///
  /// In en, this message translates to:
  /// **'Weather API unavailable — temperature, humidity & rainfall marked as missing.'**
  String get weatherUnavailable;

  /// No description provided for @metricUnavailable.
  ///
  /// In en, this message translates to:
  /// **'unavailable'**
  String get metricUnavailable;

  /// No description provided for @weatherExpired.
  ///
  /// In en, this message translates to:
  /// **'Cached weather is older than 24 hours and live Weather API failed — temperature, humidity & rainfall marked as missing.'**
  String get weatherExpired;

  /// No description provided for @lastUpdated.
  ///
  /// In en, this message translates to:
  /// **'Last updated'**
  String get lastUpdated;

  /// No description provided for @soilSourceLabel.
  ///
  /// In en, this message translates to:
  /// **'Source'**
  String get soilSourceLabel;

  /// No description provided for @sourceSoilSensor.
  ///
  /// In en, this message translates to:
  /// **'Sensor'**
  String get sourceSoilSensor;

  /// No description provided for @sourceManual.
  ///
  /// In en, this message translates to:
  /// **'Manual'**
  String get sourceManual;

  /// No description provided for @sourceSimulated.
  ///
  /// In en, this message translates to:
  /// **'Simulated'**
  String get sourceSimulated;

  /// No description provided for @weatherMetricsLine.
  ///
  /// In en, this message translates to:
  /// **'Temp: {temp} °C • Humidity: {humidity}% • Rain: {rain}'**
  String weatherMetricsLine(String temp, String humidity, String rain);

  /// No description provided for @forecastRainAddon.
  ///
  /// In en, this message translates to:
  /// **' (48h: {rain} mm)'**
  String forecastRainAddon(String rain);

  /// No description provided for @soilMetricsLine.
  ///
  /// In en, this message translates to:
  /// **'Moisture: {moisture}% • pH: {ph}'**
  String soilMetricsLine(String moisture, String ph);

  /// No description provided for @stageLabel.
  ///
  /// In en, this message translates to:
  /// **'Stage'**
  String get stageLabel;

  /// No description provided for @sourceLabel.
  ///
  /// In en, this message translates to:
  /// **'Source: {source}'**
  String sourceLabel(String source);

  /// No description provided for @aboutPrivacyTitle.
  ///
  /// In en, this message translates to:
  /// **'About & Privacy'**
  String get aboutPrivacyTitle;

  /// No description provided for @aboutPrivacySubtitle.
  ///
  /// In en, this message translates to:
  /// **'Project details, data ownership & disclaimers'**
  String get aboutPrivacySubtitle;

  /// No description provided for @aboutPrivacy.
  ///
  /// In en, this message translates to:
  /// **'Your farm data is private to your account. Location and camera are used only with your consent.'**
  String get aboutPrivacy;

  /// No description provided for @aboutProjectDescription.
  ///
  /// In en, this message translates to:
  /// **'CropGuard is an explainable early-warning system predicting crop disease risk using Weather API, soil readings, crop stage, and insect activity for farmers in Maharashtra.'**
  String get aboutProjectDescription;

  /// No description provided for @aboutPrivacyDetails.
  ///
  /// In en, this message translates to:
  /// **'1. Only you can view or edit your farms, sensor readings, history, and leaf photos.\n2. Location is requested only with your consent to fetch OpenWeatherMap forecasts.\n3. Camera or gallery access is requested only with your consent when attaching a leaf photo.\n4. Unverified rules show \'Demo data, not farming advice\' until replaced with cited university advisories.'**
  String get aboutPrivacyDetails;

  /// No description provided for @diseaseBacterialBlight.
  ///
  /// In en, this message translates to:
  /// **'Bacterial Blight'**
  String get diseaseBacterialBlight;

  /// No description provided for @diseaseAlternariaLeafSpot.
  ///
  /// In en, this message translates to:
  /// **'Alternaria Leaf Spot'**
  String get diseaseAlternariaLeafSpot;

  /// No description provided for @diseasePurpleBlotch.
  ///
  /// In en, this message translates to:
  /// **'Purple Blotch'**
  String get diseasePurpleBlotch;

  /// No description provided for @diseaseStemphyliumBlight.
  ///
  /// In en, this message translates to:
  /// **'Stemphylium Blight'**
  String get diseaseStemphyliumBlight;

  /// No description provided for @diseaseLeafBlotch.
  ///
  /// In en, this message translates to:
  /// **'Leaf Blotch'**
  String get diseaseLeafBlotch;

  /// No description provided for @diseaseRhizomeRot.
  ///
  /// In en, this message translates to:
  /// **'Rhizome Rot'**
  String get diseaseRhizomeRot;

  /// No description provided for @diseaseEarlyLeafSpot.
  ///
  /// In en, this message translates to:
  /// **'Early Leaf Spot (Tikka)'**
  String get diseaseEarlyLeafSpot;

  /// No description provided for @diseaseLateLeafSpot.
  ///
  /// In en, this message translates to:
  /// **'Late Leaf Spot (Tikka)'**
  String get diseaseLateLeafSpot;

  /// No description provided for @diseaseRust.
  ///
  /// In en, this message translates to:
  /// **'Rust'**
  String get diseaseRust;

  /// No description provided for @paramAirTemp.
  ///
  /// In en, this message translates to:
  /// **'Air Temperature'**
  String get paramAirTemp;

  /// No description provided for @paramAirHumidity.
  ///
  /// In en, this message translates to:
  /// **'Air Relative Humidity'**
  String get paramAirHumidity;

  /// No description provided for @paramRain24h.
  ///
  /// In en, this message translates to:
  /// **'24h Rainfall'**
  String get paramRain24h;

  /// No description provided for @paramForecastHumidity.
  ///
  /// In en, this message translates to:
  /// **'48h Forecast Max Humidity'**
  String get paramForecastHumidity;

  /// No description provided for @paramForecastRain.
  ///
  /// In en, this message translates to:
  /// **'48h Forecast Rainfall'**
  String get paramForecastRain;

  /// No description provided for @paramSoilMoisture.
  ///
  /// In en, this message translates to:
  /// **'Soil Moisture'**
  String get paramSoilMoisture;

  /// No description provided for @paramSoilPh.
  ///
  /// In en, this message translates to:
  /// **'Soil pH'**
  String get paramSoilPh;

  /// No description provided for @paramSoilN.
  ///
  /// In en, this message translates to:
  /// **'Soil Nitrogen (N)'**
  String get paramSoilN;

  /// No description provided for @paramSoilP.
  ///
  /// In en, this message translates to:
  /// **'Soil Phosphorus (P)'**
  String get paramSoilP;

  /// No description provided for @paramSoilK.
  ///
  /// In en, this message translates to:
  /// **'Soil Potassium (K)'**
  String get paramSoilK;

  /// No description provided for @paramCropStage.
  ///
  /// In en, this message translates to:
  /// **'Crop Growth Stage'**
  String get paramCropStage;

  /// No description provided for @paramLeafMatch.
  ///
  /// In en, this message translates to:
  /// **'Leaf Photo CNN Match'**
  String get paramLeafMatch;

  /// No description provided for @pestWhitefly.
  ///
  /// In en, this message translates to:
  /// **'Whitefly Activity'**
  String get pestWhitefly;

  /// No description provided for @pestBollworm.
  ///
  /// In en, this message translates to:
  /// **'Bollworm Activity'**
  String get pestBollworm;

  /// No description provided for @pestJassid.
  ///
  /// In en, this message translates to:
  /// **'Jassid Activity'**
  String get pestJassid;

  /// No description provided for @pestThrips.
  ///
  /// In en, this message translates to:
  /// **'Thrips Activity'**
  String get pestThrips;

  /// No description provided for @pestCaterpillar.
  ///
  /// In en, this message translates to:
  /// **'Caterpillar Activity'**
  String get pestCaterpillar;

  /// No description provided for @pestRhizomeFly.
  ///
  /// In en, this message translates to:
  /// **'Rhizome Fly Activity'**
  String get pestRhizomeFly;

  /// No description provided for @pestShootBorer.
  ///
  /// In en, this message translates to:
  /// **'Shoot Borer Activity'**
  String get pestShootBorer;

  /// No description provided for @pestAphid.
  ///
  /// In en, this message translates to:
  /// **'Aphid Activity'**
  String get pestAphid;

  /// No description provided for @pestLeafMiner.
  ///
  /// In en, this message translates to:
  /// **'Leaf Miner Activity'**
  String get pestLeafMiner;

  /// No description provided for @stagePreSowing.
  ///
  /// In en, this message translates to:
  /// **'Pre-sowing'**
  String get stagePreSowing;

  /// No description provided for @stageEstablishment.
  ///
  /// In en, this message translates to:
  /// **'Establishment'**
  String get stageEstablishment;

  /// No description provided for @stageVegetative.
  ///
  /// In en, this message translates to:
  /// **'Vegetative'**
  String get stageVegetative;

  /// No description provided for @stageReproductive.
  ///
  /// In en, this message translates to:
  /// **'Reproductive'**
  String get stageReproductive;

  /// No description provided for @stageMaturity.
  ///
  /// In en, this message translates to:
  /// **'Maturity'**
  String get stageMaturity;

  /// No description provided for @riskSummaryText.
  ///
  /// In en, this message translates to:
  /// **'{disease}: {level} ({score}/100) — {matchedCount} matched, {unmatchedCount} unmatched ({completeness}% data)'**
  String riskSummaryText(
    String disease,
    String level,
    String score,
    int matchedCount,
    int unmatchedCount,
    String completeness,
  );

  /// No description provided for @insufficientSummaryText.
  ///
  /// In en, this message translates to:
  /// **'Not enough data for {disease}: {completeness}% of rule weight available (minimum 50% required).'**
  String insufficientSummaryText(String disease, String completeness);

  /// No description provided for @noRulesConfiguredSummaryText.
  ///
  /// In en, this message translates to:
  /// **'No configured rules exist for {disease} yet.'**
  String noRulesConfiguredSummaryText(String disease);

  /// No description provided for @paramMatchedReason.
  ///
  /// In en, this message translates to:
  /// **'{label} is {actual}, within favourable range ({expected}).'**
  String paramMatchedReason(String label, String actual, String expected);

  /// No description provided for @paramUnmatchedReason.
  ///
  /// In en, this message translates to:
  /// **'{label} is {actual}, outside favourable range ({expected}).'**
  String paramUnmatchedReason(String label, String actual, String expected);

  /// No description provided for @paramMissingReason.
  ///
  /// In en, this message translates to:
  /// **'{label} is missing, so it was excluded rather than treated as safe.'**
  String paramMissingReason(String label);

  /// No description provided for @paramNotConfiguredReason.
  ///
  /// In en, this message translates to:
  /// **'{label} rule is not configured yet.'**
  String paramNotConfiguredReason(String label);

  /// No description provided for @soilExpired.
  ///
  /// In en, this message translates to:
  /// **'Soil reading is older than 24 hours — soil moisture & pH marked as missing.'**
  String get soilExpired;

  /// No description provided for @errorUnsupportedImageType.
  ///
  /// In en, this message translates to:
  /// **'Please choose a JPEG or PNG photo'**
  String get errorUnsupportedImageType;

  /// No description provided for @errorImageTooLarge.
  ///
  /// In en, this message translates to:
  /// **'Photo is too large (maximum 5 MB).'**
  String get errorImageTooLarge;

  /// No description provided for @errorNetwork.
  ///
  /// In en, this message translates to:
  /// **'Cannot reach server. Check your internet connection.'**
  String get errorNetwork;

  /// No description provided for @errorUnauthorized.
  ///
  /// In en, this message translates to:
  /// **'Sign-in expired or access denied. Please sign in again.'**
  String get errorUnauthorized;

  /// No description provided for @errorInvalidDeviceKey.
  ///
  /// In en, this message translates to:
  /// **'Invalid ESP32 device ID or secret key.'**
  String get errorInvalidDeviceKey;

  /// No description provided for @errorServiceUnavailable.
  ///
  /// In en, this message translates to:
  /// **'Server service is temporarily unavailable.'**
  String get errorServiceUnavailable;

  /// No description provided for @errorInvalidInput.
  ///
  /// In en, this message translates to:
  /// **'Please check the entered values and try again.'**
  String get errorInvalidInput;

  /// No description provided for @errorSignInFailed.
  ///
  /// In en, this message translates to:
  /// **'Google Sign-In could not be completed. Please try again.'**
  String get errorSignInFailed;

  /// No description provided for @errorUnexpected.
  ///
  /// In en, this message translates to:
  /// **'Something went wrong. Please try again.'**
  String get errorUnexpected;

  /// No description provided for @invalidNumberError.
  ///
  /// In en, this message translates to:
  /// **'{label} must be a valid number.'**
  String invalidNumberError(String label);

  /// No description provided for @rangeValidationError.
  ///
  /// In en, this message translates to:
  /// **'{label} must be between {min} and {max}.'**
  String rangeValidationError(String label, String min, String max);

  /// No description provided for @serverHealthDetails.
  ///
  /// In en, this message translates to:
  /// **'{status} (Firebase: {firebase}, Weather: {weather})'**
  String serverHealthDetails(String status, String firebase, String weather);

  /// No description provided for @statusReady.
  ///
  /// In en, this message translates to:
  /// **'Ready'**
  String get statusReady;

  /// No description provided for @statusNotReady.
  ///
  /// In en, this message translates to:
  /// **'Not configured'**
  String get statusNotReady;

  /// No description provided for @soilCardTitle.
  ///
  /// In en, this message translates to:
  /// **'Soil Readings'**
  String get soilCardTitle;

  /// No description provided for @soilMoistureLine.
  ///
  /// In en, this message translates to:
  /// **'Moisture: {moisture}%'**
  String soilMoistureLine(String moisture);

  /// No description provided for @soilPhLine.
  ///
  /// In en, this message translates to:
  /// **'pH: {ph}'**
  String soilPhLine(String ph);

  /// No description provided for @soilValueMissing.
  ///
  /// In en, this message translates to:
  /// **'Missing'**
  String get soilValueMissing;

  /// No description provided for @moistureExpiredLabel.
  ///
  /// In en, this message translates to:
  /// **'Moisture expired (>24h)'**
  String get moistureExpiredLabel;

  /// No description provided for @phExpiredLabel.
  ///
  /// In en, this message translates to:
  /// **'pH expired (>30d)'**
  String get phExpiredLabel;

  /// No description provided for @soilPhCardTitle.
  ///
  /// In en, this message translates to:
  /// **'Soil pH (Farmer Entry)'**
  String get soilPhCardTitle;

  /// No description provided for @soilPhHealthCardHint.
  ///
  /// In en, this message translates to:
  /// **'Enter pH from your Soil Health Card (0-14). Saved separately and stays valid for 30 days.'**
  String get soilPhHealthCardHint;

  /// No description provided for @saveSoilPh.
  ///
  /// In en, this message translates to:
  /// **'Save Soil pH'**
  String get saveSoilPh;

  /// No description provided for @soilPhSaved.
  ///
  /// In en, this message translates to:
  /// **'Soil pH saved'**
  String get soilPhSaved;

  /// No description provided for @manualMoistureHint.
  ///
  /// In en, this message translates to:
  /// **'Optional manual soil moisture (%) when ESP32 is offline.'**
  String get manualMoistureHint;

  /// No description provided for @esp32MoistureNote.
  ///
  /// In en, this message translates to:
  /// **'ESP32 measures soil moisture only (0-100%). Enter pH manually above.'**
  String get esp32MoistureNote;
}

class _AppLocalizationsDelegate
    extends LocalizationsDelegate<AppLocalizations> {
  const _AppLocalizationsDelegate();

  @override
  Future<AppLocalizations> load(Locale locale) {
    return SynchronousFuture<AppLocalizations>(lookupAppLocalizations(locale));
  }

  @override
  bool isSupported(Locale locale) =>
      <String>['en', 'hi', 'mr'].contains(locale.languageCode);

  @override
  bool shouldReload(_AppLocalizationsDelegate old) => false;
}

AppLocalizations lookupAppLocalizations(Locale locale) {
  // Lookup logic when only language code is specified.
  switch (locale.languageCode) {
    case 'en':
      return AppLocalizationsEn();
    case 'hi':
      return AppLocalizationsHi();
    case 'mr':
      return AppLocalizationsMr();
  }

  throw FlutterError(
    'AppLocalizations.delegate failed to load unsupported locale "$locale". This is likely '
    'an issue with the localizations generation tool. Please file an issue '
    'on GitHub with a reproducible sample app and the gen-l10n configuration '
    'that was used.',
  );
}
