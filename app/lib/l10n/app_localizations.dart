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

  /// No description provided for @soilHealthCard.
  ///
  /// In en, this message translates to:
  /// **'Soil Health Card (Optional N-P-K)'**
  String get soilHealthCard;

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

  /// No description provided for @manualEntryTitle.
  ///
  /// In en, this message translates to:
  /// **'Manual Soil Reading'**
  String get manualEntryTitle;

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
  /// **'No verified preventive actions entered yet.'**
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

  /// No description provided for @leafModelNotReady.
  ///
  /// In en, this message translates to:
  /// **'Leaf image saved on backend. AI leaf model is not trained yet (Phase 6).'**
  String get leafModelNotReady;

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

  /// No description provided for @noAlertsYet.
  ///
  /// In en, this message translates to:
  /// **'No verified High-risk alerts yet.'**
  String get noAlertsYet;

  /// No description provided for @signOut.
  ///
  /// In en, this message translates to:
  /// **'Sign Out'**
  String get signOut;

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

  /// No description provided for @aboutPrivacy.
  ///
  /// In en, this message translates to:
  /// **'Your farm data is private to your account. Location and camera are used only with your consent.'**
  String get aboutPrivacy;

  /// No description provided for @simulatedModeTitle.
  ///
  /// In en, this message translates to:
  /// **'Simulated Soil Sensor Mode'**
  String get simulatedModeTitle;

  /// No description provided for @simulatedModeSubtitle.
  ///
  /// In en, this message translates to:
  /// **'Demo soil moisture & pH without ESP32 hardware'**
  String get simulatedModeSubtitle;

  /// No description provided for @sendSimulatedReading.
  ///
  /// In en, this message translates to:
  /// **'Generate & Send Simulated Soil Reading'**
  String get sendSimulatedReading;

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
