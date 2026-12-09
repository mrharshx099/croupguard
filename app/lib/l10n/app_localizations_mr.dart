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
  String get refreshLabel => 'रीफ्रेश';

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
  String coordinatesLabel(String lat, String lon) {
    return 'अक्षांश/रेखांश: $lat, $lon';
  }

  @override
  String get soilHealthCard => 'मृदा आरोग्य पत्रिका (N-P-K ऐच्छिक)';

  @override
  String get nitrogenLabel => 'N (kg/ha)';

  @override
  String get phosphorusLabel => 'P (kg/ha)';

  @override
  String get potassiumLabel => 'K (kg/ha)';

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
  String get devicePairedSuccess => 'ESP32 सेन्सर जोडला गेला!';

  @override
  String get devicePairFailed => 'सेन्सर जोडणे अयशस्वी';

  @override
  String pairedLabel(String deviceId) {
    return 'जोडलेले: $deviceId';
  }

  @override
  String get noSensorConnected => 'कोणताही सेन्सर जोडलेला नाही';

  @override
  String get requiredField => 'आवश्यक आहे';

  @override
  String get minEightChars => 'किमान ८ अक्षरे आवश्यक';

  @override
  String get manualEntryTitle => 'हाताने माती माहिती भरा';

  @override
  String get enterSoilReadingHint => 'मातीतील ओलावा किंवा pH भरा.';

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
  String get ttsVoiceUnavailable =>
      'या डिव्हाइसवर या भाषेसाठी आवाज उपलब्ध नाही';

  @override
  String get readInEnglishInstead => 'इंग्रजीत ऐका';

  @override
  String get readWithHindiVoiceApprox => 'हिंदी आवाजात ऐका (अंदाजे)';

  @override
  String get hindiVoiceInaccurateNote =>
      'टीप: मराठी मजकुरासाठी हिंदी आवाज वापरल्यास उच्चार अचूक नसू शकतात.';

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
  String get noPreventiveActions => 'अद्याप उपाय नोंदवलेले नाहीत.';

  @override
  String get dataCompleteness => 'माहिती पूर्णता';

  @override
  String get leafPhotoTitle => 'पानाचा फोटो';

  @override
  String get takePhoto => 'पानाचा फोटो काढा';

  @override
  String get chooseFromGallery => 'गॅलरीतून निवडा';

  @override
  String get comingSoonLabel => 'लवकरच येत आहे';

  @override
  String get leafModelComingSoon =>
      'पानाचा फोटो तपासणीसोबत जतन केला आहे. AI विश्लेषण: लवकरच येत आहे.';

  @override
  String leafImageSavedId(String imageId) {
    return 'जतन केलेला फोटो ID: $imageId';
  }

  @override
  String get leafPhotoAttached => 'पानाचा फोटो जोडला (AI: लवकरच येत आहे)';

  @override
  String get leafPhotoSavedBadge => 'पानाचा फोटो जतन';

  @override
  String get leafAnalysisSuggestionTitle => 'पानाच्या तपासणीचा अंदाज';

  @override
  String get leafHealthyLabel => 'निरोगी पान';

  @override
  String leafPredictedCrop(String crop) {
    return 'ओळखलेले पीक: $crop';
  }

  @override
  String leafConfidencePct(int pct) {
    return 'विश्वासार्हता: $pct%';
  }

  @override
  String get leafSuggestionNote =>
      'प्रायोगिक, पक्के निदान नाही. हा फक्त प्राथमिक दृश्य अंदाज आहे — फवारणीपूर्वी पूर्ण धोका तपासणी पहा आणि कृषी अधिकाऱ्यांचा सल्ला घ्या.';

  @override
  String get leafRejectedLowConfidenceTitle => 'फोटो अस्पष्ट — ओळखता आले नाही';

  @override
  String leafRejectedLowConfidenceBody(int pct) {
    return 'विश्वासार्हता फक्त $pct% होती. अंदाज न बांधता फोटो जतन केला आहे. कृपया एकाच पानाचा स्पष्ट आणि उजेडातील फोटो पुन्हा काढा.';
  }

  @override
  String get leafRejectedWrongCropTitle => 'चुकीचे पीक आढळले';

  @override
  String leafRejectedWrongCropBody(String detectedCrop, String farmCrop) {
    return 'हे पान $farmCrop ऐवजी $detectedCrop चे वाटते. अंदाजाशिवाय फोटो जतन केला आहे. कृपया तुमच्या $farmCrop शेतातील पानाचा फोटो घ्या.';
  }

  @override
  String get leafUnsupportedDiseasesTitle =>
      'पानाच्या AI द्वारे समर्थित नसलेले रोग';

  @override
  String get leafExperimentalBadge => 'प्रायोगिक (Experimental)';

  @override
  String get leafUnsureBadge => 'अनिश्चित (Unsure)';

  @override
  String get leafUnsureUnsupportedTitle =>
      'अनिश्चित — या पिकाचे रोग समर्थित नाहीत';

  @override
  String get leafUnsureUnsupportedBody =>
      'अनिश्चित: या पिकाच्या रोगांसाठी पानांच्या फोटोची AI तपासणी अद्याप समर्थित नाही. कृपया हवामान व माती धोका तपासणी वापरा.';

  @override
  String get leafUnsupportedOnionNote =>
      'जांभळा करपा आणि स्टेम्फिलियम करपा सध्या पानाच्या फोटो AI साठी समर्थित नाहीत (कृपया हवामान/माती जोखीम तपासणी वापरा).';

  @override
  String get leafUnsupportedTurmericNote =>
      'कंदकुज (रायझोम रॉट) पानाच्या फोटो AI द्वारे समर्थित नाही (मुळाचा रोग; शेत नियमांनी तपासला जातो). पानांवरील करपा समर्थित आहे.';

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
  String get noChartScoresYet =>
      'अद्याप कोणतेही धोका गुण नाहीत (नियम अपूर्ण किंवा माहिती कमी).';

  @override
  String get noAlertsYet => 'अद्याप कोणतीही उच्च-धोक्याची सूचना नाही.';

  @override
  String get markRead => 'वाचले म्हणून खूण करा';

  @override
  String sentLabel(String time) {
    return 'पाठवले: $time';
  }

  @override
  String get signOut => 'साइन आउट';

  @override
  String get farmerFallbackName => 'शेतकरी';

  @override
  String get cropCotton => 'कापूस';

  @override
  String get cropOnion => 'कांदा';

  @override
  String get cropTurmeric => 'हळद';

  @override
  String get cropGroundnut => 'भुईमूग';

  @override
  String get simulatedModeTitle => 'सिम्युलेटेड माती सेन्सर मोड';

  @override
  String get simulatedModeSubtitle =>
      'ESP32 हार्डवेअरशिवाय मातीतील ओलावा (%) डेमो (pH हाताने भरा)';

  @override
  String get sendSimulatedReading => 'सिम्युलेटेड माती ओलावा पाठवा';

  @override
  String simulatedReadingSaved(String moisture) {
    return 'सिम्युलेटेड ओलावा नोंद जतन: $moisture%';
  }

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
  String get metricUnavailable => 'उपलब्ध नाही';

  @override
  String get weatherExpired =>
      'कॅश केलेले हवामान २४ तासांपेक्षा जुने आहे आणि थेट Weather API अयशस्वी झाले — तापमान, आर्द्रता व पाऊस गहाळ मानले आहेत.';

  @override
  String get lastUpdated => 'शेवटचे अपडेट';

  @override
  String get soilSourceLabel => 'स्रोत';

  @override
  String get sourceSoilSensor => 'सेन्सर';

  @override
  String get sourceManual => 'हाताने भरलेले';

  @override
  String get sourceSimulated => 'सिम्युलेटेड';

  @override
  String weatherMetricsLine(String temp, String humidity, String rain) {
    return 'तापमान: $temp °C • आर्द्रता: $humidity% • पाऊस: $rain';
  }

  @override
  String forecastRainAddon(String rain) {
    return ' (४८ तास: $rain mm)';
  }

  @override
  String soilMetricsLine(String moisture, String ph) {
    return 'ओलावा: $moisture% • pH: $ph';
  }

  @override
  String get stageLabel => 'अवस्था';

  @override
  String sourceLabel(String source) {
    return 'स्रोत: $source';
  }

  @override
  String get aboutPrivacyTitle => 'माहिती आणि गोपनीयता';

  @override
  String get aboutPrivacySubtitle => 'प्रकल्प माहिती, डेटा सुरक्षा आणि अटी';

  @override
  String get aboutPrivacy =>
      'तुमची शेत माहिती सुरक्षित आहे. ठिकाण आणि कॅमेरा तुमच्या संमतीनेच वापरले जातात.';

  @override
  String get aboutProjectDescription =>
      'क्रॉपगार्ड ही महाराष्ट्रातील शेतकऱ्यांसाठी Weather API, माती नोंदी, पीक अवस्था आणि कीड निरीक्षणावरून रोग धोका सांगणारी पूर्वइशारा प्रणाली आहे.';

  @override
  String get aboutPrivacyDetails =>
      '१. तुमचे शेत, नोंदी, इतिहास आणि पानाचे फोटो फक्त तुमच्या खात्यासाठी खाजगी आहेत.\n२. स्थानिक हवामान अंदाजासाठी फक्त तुमच्या संमतीने ठिकाण वापरले जाते.\n३. पानाचा फोटो जोडताना फक्त तुमच्या संमतीने कॅमेरा/गॅलरी वापरली जाते.\n४. प्रमाणित कृषी सल्ला मिळेपर्यंत अप्रमाणीकृत नियमांवर \'डेमो डेटा, शेती सल्ला नाही\' अशी सूचना दिसते.';

  @override
  String get diseaseBacterialBlight => 'करपा (जिवाणूजन्य करपा)';

  @override
  String get diseaseAlternariaLeafSpot => 'अल्टरनेरिया पानांवरील ठिपके';

  @override
  String get diseasePurpleBlotch => 'जांभळा करपा';

  @override
  String get diseaseStemphyliumBlight => 'स्टेम्फिलियम करपा';

  @override
  String get diseaseLeafBlotch => 'पानांवरील करपा';

  @override
  String get diseaseRhizomeRot => 'कंदकुज';

  @override
  String get diseaseEarlyLeafSpot => 'लवकर येणारा टिक्का रोग';

  @override
  String get diseaseLateLeafSpot => 'उशिरा येणारा टिक्का रोग';

  @override
  String get diseaseRust => 'तांबेरा';

  @override
  String get paramAirTemp => 'हवेचे तापमान';

  @override
  String get paramAirHumidity => 'हवेतील आर्द्रता';

  @override
  String get paramRain24h => '२४ तासांचा पाऊस';

  @override
  String get paramForecastHumidity => '४८ तास कमाल आर्द्रता अंदाज';

  @override
  String get paramForecastRain => '४८ तास पाऊस अंदाज';

  @override
  String get paramSoilMoisture => 'मातीतील ओलावा';

  @override
  String get paramSoilPh => 'मातीचा सामू (pH)';

  @override
  String get paramSoilN => 'मातीतील नत्र (N)';

  @override
  String get paramSoilP => 'मातीतील स्फुरद (P)';

  @override
  String get paramSoilK => 'मातीतील पालाश (K)';

  @override
  String get paramCropStage => 'पीक वाढीची अवस्था';

  @override
  String get paramLeafMatch => 'पानाचा फोटो CNN जुळणी';

  @override
  String get pestWhitefly => 'पांढरी माशी प्रादुर्भाव';

  @override
  String get pestBollworm => 'बोंडअळी प्रादुर्भाव';

  @override
  String get pestJassid => 'तुडतुडे प्रादुर्भाव';

  @override
  String get pestThrips => 'फुलकिडे प्रादुर्भाव';

  @override
  String get pestCaterpillar => 'अळी प्रादुर्भाव';

  @override
  String get pestRhizomeFly => 'कंदमाशी प्रादुर्भाव';

  @override
  String get pestShootBorer => 'शेंडा अळी प्रादुर्भाव';

  @override
  String get pestAphid => 'मावा प्रादुर्भाव';

  @override
  String get pestLeafMiner => 'पाने पोखरणारी अळी';

  @override
  String get stagePreSowing => 'पेरणीपूर्व';

  @override
  String get stageEstablishment => 'उगवण अवस्था';

  @override
  String get stageVegetative => 'शाखीय वाढ';

  @override
  String get stageReproductive => 'फुलोरा व फलधारणा';

  @override
  String get stageMaturity => 'पक्वता अवस्था';

  @override
  String riskSummaryText(
    String disease,
    String level,
    String score,
    int matchedCount,
    int unmatchedCount,
    String completeness,
  ) {
    return '$disease: $level ($score/100) — $matchedCount जुळणारे, $unmatchedCount न जुळणारे ($completeness% माहिती)';
  }

  @override
  String insufficientSummaryText(String disease, String completeness) {
    return '$disease साठी पुरेशी माहिती नाही: $completeness% माहिती उपलब्ध (किमान ५०% आवश्यक).';
  }

  @override
  String noRulesConfiguredSummaryText(String disease) {
    return '$disease साठी अद्याप नियम सेट केलेले नाहीत.';
  }

  @override
  String paramMatchedReason(String label, String actual, String expected) {
    return '$label $actual आहे, जे अनुकूल मर्यादेत ($expected) आहे.';
  }

  @override
  String paramUnmatchedReason(String label, String actual, String expected) {
    return '$label $actual आहे, जे अनुकूल मर्यादेबाहेर ($expected) आहे.';
  }

  @override
  String paramMissingReason(String label) {
    return '$label उपलब्ध नाही, त्यामुळे सुरक्षित न मानता वगळले आहे.';
  }

  @override
  String paramNotConfiguredReason(String label) {
    return '$label साठी नियम अद्याप सेट केलेला नाही.';
  }

  @override
  String get soilExpired =>
      'मातीची नोंद २४ तासांपेक्षा जुनी आहे — मातीतील ओलावा व pH गहाळ मानले आहेत.';

  @override
  String get errorUnsupportedImageType => 'कृपया JPEG किंवा PNG फोटो निवडा';

  @override
  String get errorImageTooLarge => 'फोटो खूप मोठा आहे (कमाल ५ MB).';

  @override
  String get errorNetwork => 'सर्व्हरशी संपर्क होऊ शकला नाही. इंटरनेट तपासा.';

  @override
  String get errorUnauthorized =>
      'लॉगिनची मुदत संपली किंवा परवानगी नाही. कृपया पुन्हा साइन इन करा.';

  @override
  String get errorInvalidDeviceKey => 'ESP32 डिव्हाइस ID किंवा की चुकीची आहे.';

  @override
  String get errorServiceUnavailable => 'सर्व्हर सेवा तात्पुरती उपलब्ध नाही.';

  @override
  String get errorInvalidInput =>
      'कृपया भरलेली माहिती तपासून पुन्हा प्रयत्न करा.';

  @override
  String get errorSignInFailed =>
      'Google साइन इन पूर्ण होऊ शकले नाही. कृपया पुन्हा प्रयत्न करा.';

  @override
  String get errorUnexpected => 'काहीतरी चूक झाली. कृपया पुन्हा प्रयत्न करा.';

  @override
  String invalidNumberError(String label) {
    return '$label ही वैध संख्या असावी.';
  }

  @override
  String rangeValidationError(String label, String min, String max) {
    return '$label हे $min ते $max दरम्यान असावे.';
  }

  @override
  String serverHealthDetails(String status, String firebase, String weather) {
    return '$status (Firebase: $firebase, हवामान: $weather)';
  }

  @override
  String get statusReady => 'तयार';

  @override
  String get statusNotReady => 'सेट नाही';

  @override
  String get soilCardTitle => 'मातीच्या नोंदी';

  @override
  String soilMoistureLine(String moisture) {
    return 'ओलावा: $moisture%';
  }

  @override
  String soilPhLine(String ph) {
    return 'सामू (pH): $ph';
  }

  @override
  String get soilValueMissing => 'गहाळ';

  @override
  String get moistureExpiredLabel => 'ओलावा नोंद कालबाह्य (>२४ तास)';

  @override
  String get phExpiredLabel => 'pH नोंद कालबाह्य (>३० दिवस)';

  @override
  String get soilPhCardTitle => 'मातीचा सामू / pH (शेतकरी नोंद)';

  @override
  String get soilPhHealthCardHint =>
      'मृदा आरोग्य पत्रिकेतील (Soil Health Card) pH मूल्य भरा (०-१४). हे ३० दिवस वैध राहते.';

  @override
  String get saveSoilPh => 'मातीचा pH जतन करा';

  @override
  String get soilPhSaved => 'मातीचा pH जतन झाला';

  @override
  String get manualMoistureHint =>
      'ESP32 जोडलेले नसल्यास ऐच्छिक हाताने ओलावा (%) नोंद.';

  @override
  String get esp32MoistureNote =>
      'ESP32 फक्त मातीतील ओलावा (०-१००%) मोजते. pH वरील कार्डमध्ये हाताने भरा.';
}
