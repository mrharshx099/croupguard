// ignore: unused_import
import 'package:intl/intl.dart' as intl;

import 'app_localizations.dart';

// ignore_for_file: type=lint

/// The translations for Hindi (`hi`).
class AppLocalizationsHi extends AppLocalizations {
  AppLocalizationsHi([String locale = 'hi']) : super(locale);

  @override
  String get appTitle => 'क्रॉपगार्ड';

  @override
  String get appSubtitle => 'फसल रोग जोखिम की पूर्व चेतावनी';

  @override
  String get chooseLanguage => 'भाषा चुनें';

  @override
  String get signInWithGoogle => 'Google से साइन इन करें';

  @override
  String get signingIn => 'साइन इन हो रहा है...';

  @override
  String get backendUrl => 'सर्वर URL';

  @override
  String get testConnection => 'सर्वर जांचें';

  @override
  String get serverReachable => 'सर्वर जुड़ा है';

  @override
  String get serverError => 'सर्वर त्रुटि';

  @override
  String get dashboard => 'डैशबोर्ड';

  @override
  String get history => 'इतिहास';

  @override
  String get alerts => 'अलर्ट';

  @override
  String get settings => 'सेटिंग्स';

  @override
  String get setupFarm => 'खेत और फसल सेटअप';

  @override
  String get editFarm => 'खेत संपादित करें';

  @override
  String get createFarm => 'खेत जोड़ें';

  @override
  String get farmName => 'खेत का नाम';

  @override
  String get selectCrop => 'फसल चुनें';

  @override
  String get sowingDate => 'बुवाई की तारीख';

  @override
  String get location => 'खेत का स्थान';

  @override
  String get useGps => 'GPS स्थान उपयोग करें';

  @override
  String get selectDistrict => 'या महाराष्ट्र का जिला चुनें';

  @override
  String get soilHealthCard => 'मृदा स्वास्थ्य कार्ड (N-P-K वैकल्पिक)';

  @override
  String get saveFarm => 'खेत सहेजें';

  @override
  String get pairSensor => 'सेंसर और मिट्टी डेटा';

  @override
  String get esp32DeviceId => 'ESP32 डिवाइस ID';

  @override
  String get esp32DeviceKey => 'डिवाइस कुंजी';

  @override
  String get pairDeviceBtn => 'ESP32 सेंसर जोड़ें';

  @override
  String get manualEntryTitle => 'मैनुअल मिट्टी रीडिंग';

  @override
  String get soilMoisturePct => 'मिट्टी की नमी (%)';

  @override
  String get soilPh => 'मिट्टी का pH (0 - 14)';

  @override
  String get saveReading => 'रीडिंग सहेजें';

  @override
  String get runRiskCheck => 'रोग जोखिम जांचें';

  @override
  String get checkingRisk => 'जांच जारी है...';

  @override
  String get insectActivity => 'खेत में कीट गतिविधि';

  @override
  String get pestNone => 'नहीं';

  @override
  String get pestLow => 'कम';

  @override
  String get pestHigh => 'अधिक';

  @override
  String get whyThisRisk => 'यह जोखिम क्यों है?';

  @override
  String get readAloud => 'सुनें';

  @override
  String get stopReading => 'रोकें';

  @override
  String get riskLow => 'कम जोखिम';

  @override
  String get riskMedium => 'मध्यम जोखिम';

  @override
  String get riskHigh => 'उच्च जोखिम';

  @override
  String get riskInsufficient => 'पर्याप्त डेटा नहीं';

  @override
  String get notConfiguredBadge => 'नियम अभी सेट नहीं हैं';

  @override
  String get unverifiedWarning => 'डेमो डेटा, कृषि सलाह नहीं';

  @override
  String get notEnoughDataExplain =>
      'पर्याप्त डेटा या नियम उपलब्ध नहीं हैं। छूटे हुए मान सुरक्षित नहीं माने जाते।';

  @override
  String get matchedFactors => 'मिलते हुए जोखिम कारक';

  @override
  String get unmatchedFactors => 'नहीं मिलने वाले कारक';

  @override
  String get missingFactors => 'उपलब्ध नहीं (छोड़े गए)';

  @override
  String get notConfiguredFactors => 'सेट न किए गए पैरामीटर';

  @override
  String get preventiveActions => 'रोकथाम के उपाय';

  @override
  String get noPreventiveActions =>
      'अभी तक प्रमाणित उपाय दर्ज नहीं किए गए हैं।';

  @override
  String get dataCompleteness => 'डेटा पूर्णता';

  @override
  String get leafPhotoTitle => 'पत्ती की फोटो';

  @override
  String get takePhoto => 'पत्ती की फोटो लें';

  @override
  String get chooseFromGallery => 'गैलरी से चुनें';

  @override
  String get leafModelNotReady =>
      'पत्ती की फोटो सहेज ली गई है। AI मॉडल चरण 6 में जोड़ा जाएगा।';

  @override
  String get consentLocationTitle => 'स्थान अनुमति';

  @override
  String get consentLocationBody =>
      'क्रॉपगार्ड केवल स्थानीय मौसम जानकारी के लिए आपका स्थान उपयोग करता है। आप जिला भी चुन सकते हैं।';

  @override
  String get consentCameraTitle => 'कैमरा अनुमति';

  @override
  String get consentCameraBody =>
      'पत्ती की फोटो जोड़ने के लिए ही कैमरा या गैलरी का उपयोग किया जाएगा।';

  @override
  String get allow => 'अनुमति दें';

  @override
  String get cancel => 'रद्द करें';

  @override
  String get offlineCachedBanner =>
      'अंतिम सहेजा गया परिणाम दिखाया जा रहा है (ऑफलाइन)।';

  @override
  String get noFarmsYet =>
      'अभी कोई खेत नहीं जोड़ा गया है। \'खेत जोड़ें\' दबाएं।';

  @override
  String get noAssessmentsYet => 'अभी तक कोई जोखिम जांच नहीं हुई है।';

  @override
  String get noAlertsYet => 'अभी कोई उच्च-जोखिम अलर्ट नहीं है।';

  @override
  String get signOut => 'साइन आउट';

  @override
  String get cropCotton => 'कपास';

  @override
  String get cropOnion => 'प्याज';

  @override
  String get cropTurmeric => 'हल्दी';

  @override
  String get cropGroundnut => 'मूंगफली';

  @override
  String get aboutPrivacy =>
      'आपका खेत डेटा निजी है। स्थान और कैमरा केवल आपकी सहमति से उपयोग होते हैं।';

  @override
  String get simulatedModeTitle => 'सिमुलेटेड मिट्टी सेंसर मोड';

  @override
  String get simulatedModeSubtitle =>
      'ESP32 हार्डवेयर के बिना मिट्टी नमी व pH डेमो';

  @override
  String get sendSimulatedReading => 'सिमुलेटेड मिट्टी रीडिंग भेजें';

  @override
  String get weatherTitle => 'स्थानीय मौसम';

  @override
  String get weatherSource => 'स्रोत: Weather API';

  @override
  String get weatherCachedLabel => 'कैश्ड';

  @override
  String get weatherStaleLabel => 'कैश्ड (पुराना)';

  @override
  String get weatherUnavailable =>
      'Weather API उपलब्ध नहीं — तापमान, नमी और वर्षा छूटी हुई मानी गई हैं।';

  @override
  String get weatherExpired =>
      'कैश्ड मौसम 24 घंटे से अधिक पुराना है और लाइव Weather API विफल रहा — तापमान, नमी व वर्षा छूटी हुई मानी गई हैं।';

  @override
  String get lastUpdated => 'अंतिम अपडेट';

  @override
  String get soilSourceLabel => 'स्रोत';
}
