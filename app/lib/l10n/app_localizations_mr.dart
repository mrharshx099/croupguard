// ignore: unused_import
import 'package:intl/intl.dart' as intl;

import 'app_localizations.dart';

// ignore_for_file: type=lint

/// The translations for Marathi (`mr`).
class AppLocalizationsMr extends AppLocalizations {
  AppLocalizationsMr([String locale = 'mr']) : super(locale);

  @override
  String get appTitle => 'क्रॉपगार्ड';

  @override
  String get appSubtitle => 'पिकांवरील रोग धोक्याचा पूर्वइशारा';

  @override
  String get chooseLanguage => 'भाषा निवडा';

  @override
  String get signInWithGoogle => 'Google द्वारे साइन इन करा';

  @override
  String get signingIn => 'साइन इन होत आहे...';

  @override
  String get backendUrl => 'सर्व्हर URL';

  @override
  String get testConnection => 'सर्व्हर तपासा';

  @override
  String get serverReachable => 'सर्व्हर जोडलेला आहे';

  @override
  String get serverError => 'सर्व्हर त्रुटी';

  @override
  String get dashboard => 'डॅशबोर्ड';

  @override
  String get history => 'इतिहास';

  @override
  String get alerts => 'सूचना';

  @override
  String get settings => 'सेटिंग्ज';

  @override
  String get setupFarm => 'शेत आणि पीक माहिती';

  @override
  String get editFarm => 'शेत बदला';

  @override
  String get createFarm => 'शेत जोडा';

  @override
  String get farmName => 'शेताचे नाव';

  @override
  String get selectCrop => 'पीक निवडा';

  @override
  String get sowingDate => 'पेरणीची तारीख';

  @override
  String get location => 'शेताचे ठिकाण';

  @override
  String get useGps => 'GPS ठिकाण वापरा';

  @override
  String get selectDistrict => 'किंवा महाराष्ट्रातील जिल्हा निवडा';

  @override
  String get soilHealthCard => 'मृदा आरोग्य पत्रिका (N-P-K ऐच्छिक)';

  @override
  String get saveFarm => 'शेत जतन करा';

  @override
  String get pairSensor => 'सेन्सर आणि माती नोंदी';

  @override
  String get esp32DeviceId => 'ESP32 डिव्हाइस ID';

  @override
  String get esp32DeviceKey => 'डिव्हाइस की';

  @override
  String get pairDeviceBtn => 'ESP32 सेन्सर जोडा';

  @override
  String get manualEntryTitle => 'हाताने माती माहिती भरा';

  @override
  String get soilMoisturePct => 'मातीतील ओलावा (%)';

  @override
  String get soilPh => 'मातीचा सामू pH (0 - 14)';

  @override
  String get saveReading => 'नोंद जतन करा';

  @override
  String get runRiskCheck => 'रोगाचा धोका तपासा';

  @override
  String get checkingRisk => 'तपासणी सुरू आहे...';

  @override
  String get insectActivity => 'शेतातील कीड प्रादुर्भाव';

  @override
  String get pestNone => 'नाही';

  @override
  String get pestLow => 'कमी';

  @override
  String get pestHigh => 'जास्त';

  @override
  String get whyThisRisk => 'हा धोका का आहे?';

  @override
  String get readAloud => 'ऐका';

  @override
  String get stopReading => 'थांबवा';

  @override
  String get riskLow => 'कमी धोका';

  @override
  String get riskMedium => 'मध्यम धोका';

  @override
  String get riskHigh => 'जास्त धोका';

  @override
  String get riskInsufficient => 'पुरेशी माहिती नाही';

  @override
  String get notConfiguredBadge => 'नियम अद्याप सेट केलेले नाहीत';

  @override
  String get unverifiedWarning => 'डेमो डेटा, शेती सल्ला नाही';

  @override
  String get notEnoughDataExplain =>
      'पुरेशी माहिती किंवा नियम उपलब्ध नाहीत. गहाळ माहिती सुरक्षित मानली जात नाही.';

  @override
  String get matchedFactors => 'जुळणारे धोका घटक';

  @override
  String get unmatchedFactors => 'न जुळणारे घटक';

  @override
  String get missingFactors => 'उपलब्ध नसलेले घटक';

  @override
  String get notConfiguredFactors => 'सेट न केलेले घटक';

  @override
  String get preventiveActions => 'प्रतिबंधात्मक उपाय';

  @override
  String get noPreventiveActions => 'अद्याप प्रमाणित उपाय नोंदवलेले नाहीत.';

  @override
  String get dataCompleteness => 'माहिती पूर्णता';

  @override
  String get leafPhotoTitle => 'पानाचा फोटो';

  @override
  String get takePhoto => 'पानाचा फोटो काढा';

  @override
  String get chooseFromGallery => 'गॅलरीतून निवडा';

  @override
  String get leafModelNotReady =>
      'पानाचा फोटो जतन झाला आहे. AI मॉडेल टप्पा ६ मध्ये जोडले जाईल.';

  @override
  String get consentLocationTitle => 'ठिकाण परवानगी';

  @override
  String get consentLocationBody =>
      'क्रॉपगार्ड फक्त हवामान अंदाज मिळवण्यासाठी तुमचे ठिकाण वापरते. तुम्ही जिल्हा निवडू शकता.';

  @override
  String get consentCameraTitle => 'कॅमेरा परवानगी';

  @override
  String get consentCameraBody =>
      'पानाचा फोटो जोडण्यासाठीच कॅमेरा किंवा गॅलरी वापरली जाईल.';

  @override
  String get allow => 'परवानगी द्या';

  @override
  String get cancel => 'रद्द करा';

  @override
  String get offlineCachedBanner =>
      'शेवटचा जतन केलेला निकाल दाखवत आहे (ऑफलाइन).';

  @override
  String get noFarmsYet => 'अद्याप शेत जोडलेले नाही. \'शेत जोडा\' दाबा.';

  @override
  String get noAssessmentsYet => 'अद्याप कोणतीही तपासणी नाही.';

  @override
  String get noAlertsYet => 'अद्याप कोणतीही उच्च-धोक्याची सूचना नाही.';

  @override
  String get signOut => 'साइन आउट';

  @override
  String get cropCotton => 'कापूस';

  @override
  String get cropOnion => 'कांदा';

  @override
  String get cropTurmeric => 'हळद';

  @override
  String get cropGroundnut => 'भुईमूग';

  @override
  String get aboutPrivacy =>
      'तुमची शेत माहिती सुरक्षित आहे. ठिकाण आणि कॅमेरा तुमच्या संमतीनेच वापरले जातात.';

  @override
  String get simulatedModeTitle => 'सिम्युलेटेड माती सेन्सर मोड';

  @override
  String get simulatedModeSubtitle =>
      'ESP32 हार्डवेअरशिवाय मातीतील ओलावा आणि pH डेमो';

  @override
  String get sendSimulatedReading => 'सिम्युलेटेड माती नोंद पाठवा';

  @override
  String get weatherTitle => 'स्थानिक हवामान';

  @override
  String get weatherSource => 'स्रोत: Weather API';

  @override
  String get weatherCachedLabel => 'कॅश केलेले';

  @override
  String get weatherStaleLabel => 'कॅश केलेले (जुने)';

  @override
  String get weatherUnavailable =>
      'Weather API उपलब्ध नाही — तापमान, आर्द्रता व पाऊस गहाळ म्हणून नोंदवले आहेत.';

  @override
  String get weatherExpired =>
      'कॅश केलेले हवामान २४ तासांपेक्षा जुने आहे आणि थेट Weather API अयशस्वी झाले — तापमान, आर्द्रता व पाऊस गहाळ मानले आहेत.';

  @override
  String get lastUpdated => 'शेवटचे अपडेट';

  @override
  String get soilSourceLabel => 'स्रोत';
}
