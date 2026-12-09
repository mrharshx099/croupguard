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
  String get refreshLabel => 'रीफ्रेश';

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
  String coordinatesLabel(String lat, String lon) {
    return 'अक्षांश/देशांतर: $lat, $lon';
  }

  @override
  String get soilHealthCard => 'मृदा स्वास्थ्य कार्ड (N-P-K वैकल्पिक)';

  @override
  String get nitrogenLabel => 'N (kg/ha)';

  @override
  String get phosphorusLabel => 'P (kg/ha)';

  @override
  String get potassiumLabel => 'K (kg/ha)';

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
  String get devicePairedSuccess => 'ESP32 सेंसर जुड़ गया!';

  @override
  String get devicePairFailed => 'सेंसर जोड़ने में विफल';

  @override
  String pairedLabel(String deviceId) {
    return 'जुड़ा हुआ: $deviceId';
  }

  @override
  String get noSensorConnected => 'कोई सेंसर जुड़ा नहीं है';

  @override
  String get requiredField => 'आवश्यक';

  @override
  String get minEightChars => 'कम से कम 8 अक्षर';

  @override
  String get manualEntryTitle => 'मैनुअल मिट्टी रीडिंग';

  @override
  String get enterSoilReadingHint => 'मिट्टी की नमी या pH दर्ज करें।';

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
  String get ttsVoiceUnavailable =>
      'इस डिवाइस पर इस भाषा के लिए आवाज़ उपलब्ध नहीं है';

  @override
  String get readInEnglishInstead => 'अंग्रेज़ी में सुनें';

  @override
  String get readWithHindiVoiceApprox => 'हिंदी आवाज़ में सुनें (अनुमानित)';

  @override
  String get hindiVoiceInaccurateNote =>
      'नोट: मराठी पाठ के लिए हिंदी आवाज़ का उपयोग करने पर उच्चारण सटीक नहीं हो सकता।';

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
  String get noPreventiveActions => 'अभी तक कोई उपाय दर्ज नहीं किए गए हैं।';

  @override
  String get dataCompleteness => 'डेटा पूर्णता';

  @override
  String get leafPhotoTitle => 'पत्ती की फोटो';

  @override
  String get takePhoto => 'पत्ती की फोटो लें';

  @override
  String get chooseFromGallery => 'गैलरी से चुनें';

  @override
  String get comingSoonLabel => 'जल्द आ रहा है';

  @override
  String get leafModelComingSoon =>
      'पत्ती की फोटो जांच के साथ सहेजी गई है। AI विश्लेषण: जल्द आ रहा है।';

  @override
  String leafImageSavedId(String imageId) {
    return 'सहेजी गई फोटो ID: $imageId';
  }

  @override
  String get leafPhotoAttached => 'पत्ती की फोटो जुड़ी है (AI: जल्द आ रहा है)';

  @override
  String get leafPhotoSavedBadge => 'पत्ती की फोटो सहेजी गई';

  @override
  String get leafAnalysisSuggestionTitle => 'पत्ती जांच का सुझाव';

  @override
  String get leafHealthyLabel => 'स्वस्थ पत्ती';

  @override
  String leafPredictedCrop(String crop) {
    return 'पहचानी गई फसल: $crop';
  }

  @override
  String leafConfidencePct(int pct) {
    return 'विश्वास: $pct%';
  }

  @override
  String get leafSuggestionNote =>
      'प्रायोगिक, पक्का निदान नहीं। यह केवल प्रारंभिक दृश्य सुझाव है — छिड़काव से पहले पूरा जोखिम स्कोर देखें और कृषि अधिकारी से सलाह लें।';

  @override
  String get leafRejectedLowConfidenceTitle =>
      'फोटो अस्पष्ट — पहचान नहीं हो सकी';

  @override
  String leafRejectedLowConfidenceBody(int pct) {
    return 'विश्वास केवल $pct% था। बिना अनुमान लगाए फोटो सहेजा गया है। कृपया एक पत्ती की साफ और रोशनी में नज़दीकी फोटो दोबारा लें।';
  }

  @override
  String get leafRejectedWrongCropTitle => 'गलत फसल की पहचान';

  @override
  String leafRejectedWrongCropBody(String detectedCrop, String farmCrop) {
    return 'यह पत्ती $farmCrop के बजाय $detectedCrop की लगती है। बिना सुझाव के फोटो सहेजा गया है। कृपया अपने $farmCrop खेत की पत्ती की फोटो लें।';
  }

  @override
  String get leafUnsupportedDiseasesTitle =>
      'पत्ती AI द्वारा समर्थित नहीं होने वाले रोग';

  @override
  String get leafExperimentalBadge => 'प्रायोगिक (Experimental)';

  @override
  String get leafUnsureBadge => 'अनिश्चित (Unsure)';

  @override
  String get leafUnsureUnsupportedTitle =>
      'अनिश्चित — इस फसल के रोग समर्थित नहीं हैं';

  @override
  String get leafUnsureUnsupportedBody =>
      'अनिश्चित: इस फसल के रोगों के लिए पत्ती फोटो AI जांच अभी समर्थित नहीं है। कृपया मौसम और मिट्टी जोखिम जांच पर निर्भर रहें।';

  @override
  String get leafUnsupportedOnionNote =>
      'बैंगनी धब्बा और स्टेम्फीलियम झुलसा अभी पत्ती फोटो AI पहचान के लिए समर्थित नहीं हैं (कृपया मौसम/मिट्टी जोखिम जांच का उपयोग करें)।';

  @override
  String get leafUnsupportedTurmericNote =>
      'प्रकंद सड़न (राइज़ोम रॉट) पत्ती फोटो AI द्वारा समर्थित नहीं है (जड़ का रोग; खेत नियमों से जांचा जाता है)। पत्ती धब्बा समर्थित है।';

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
  String get noChartScoresYet =>
      'अभी कोई संख्यात्मक जोखिम स्कोर नहीं है (नियम अधूरे या डेटा कम)।';

  @override
  String get noAlertsYet => 'अभी कोई उच्च-जोखिम अलर्ट नहीं है।';

  @override
  String get markRead => 'पढ़ा हुआ चिह्नित करें';

  @override
  String sentLabel(String time) {
    return 'भेजा गया: $time';
  }

  @override
  String get signOut => 'साइन आउट';

  @override
  String get farmerFallbackName => 'किसान';

  @override
  String get cropCotton => 'कपास';

  @override
  String get cropOnion => 'प्याज';

  @override
  String get cropTurmeric => 'हल्दी';

  @override
  String get cropGroundnut => 'मूंगफली';

  @override
  String get simulatedModeTitle => 'सिमुलेटेड मिट्टी सेंसर मोड';

  @override
  String get simulatedModeSubtitle =>
      'ESP32 हार्डवेयर के बिना मिट्टी नमी (%) डेमो (pH मैनुअल दर्ज करें)';

  @override
  String get sendSimulatedReading => 'सिमुलेटेड मिट्टी नमी भेजें';

  @override
  String simulatedReadingSaved(String moisture) {
    return 'सिमुलेटेड नमी रीडिंग सहेजी गई: $moisture%';
  }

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
  String get metricUnavailable => 'उपलब्ध नहीं';

  @override
  String get weatherExpired =>
      'कैश्ड मौसम 24 घंटे से अधिक पुराना है और लाइव Weather API विफल रहा — तापमान, नमी व वर्षा छूटी हुई मानी गई हैं।';

  @override
  String get lastUpdated => 'अंतिम अपडेट';

  @override
  String get soilSourceLabel => 'स्रोत';

  @override
  String get sourceSoilSensor => 'सेंसर';

  @override
  String get sourceManual => 'मैनुअल';

  @override
  String get sourceSimulated => 'सिमुलेटेड';

  @override
  String weatherMetricsLine(String temp, String humidity, String rain) {
    return 'तापमान: $temp °C • नमी: $humidity% • वर्षा: $rain';
  }

  @override
  String forecastRainAddon(String rain) {
    return ' (48 घंटे: $rain mm)';
  }

  @override
  String soilMetricsLine(String moisture, String ph) {
    return 'नमी: $moisture% • pH: $ph';
  }

  @override
  String get stageLabel => 'चरण';

  @override
  String sourceLabel(String source) {
    return 'स्रोत: $source';
  }

  @override
  String get aboutPrivacyTitle => 'परिचय और गोपनीयता';

  @override
  String get aboutPrivacySubtitle => 'प्रोजेक्ट जानकारी, डेटा सुरक्षा और नियम';

  @override
  String get aboutPrivacy =>
      'आपका खेत डेटा निजी है। स्थान और कैमरा केवल आपकी सहमति से उपयोग होते हैं।';

  @override
  String get aboutProjectDescription =>
      'क्रॉपगार्ड महाराष्ट्र के किसानों के लिए Weather API, मिट्टी रीडिंग, फसल चरण और कीट गतिविधि के आधार पर रोग जोखिम बताने वाली प्रारंभिक चेतावनी प्रणाली है।';

  @override
  String get aboutPrivacyDetails =>
      '1. आपके खेत, रीडिंग, इतिहास और पत्ती की फोटो केवल आपके खाते के लिए निजी हैं।\n2. स्थानीय मौसम पूर्वानुमान के लिए स्थान केवल आपकी सहमति से लिया जाता है।\n3. पत्ती की फोटो जोड़ते समय कैमरा या गैलरी केवल आपकी सहमति से खुलती है।\n4. सत्यापित कृषि सलाह जुड़ने तक असत्यापित नियमों पर \'डेमो डेटा, कृषि सलाह नहीं\' दिखाया जाता है।';

  @override
  String get diseaseBacterialBlight => 'जीवाणु झुलसा';

  @override
  String get diseaseAlternariaLeafSpot => 'अल्टरनेरिया पत्ती धब्बा';

  @override
  String get diseasePurpleBlotch => 'बैंगनी धब्बा';

  @override
  String get diseaseStemphyliumBlight => 'स्टेम्फीलियम झुलसा';

  @override
  String get diseaseLeafBlotch => 'पत्ती धब्बा';

  @override
  String get diseaseRhizomeRot => 'प्रकंद सड़न';

  @override
  String get diseaseEarlyLeafSpot => 'अगेती टिक्का रोग';

  @override
  String get diseaseLateLeafSpot => 'पछेती टिक्का रोग';

  @override
  String get diseaseRust => 'रतुआ रोग';

  @override
  String get paramAirTemp => 'हवा का तापमान';

  @override
  String get paramAirHumidity => 'हवा की नमी';

  @override
  String get paramRain24h => '24 घंटे की वर्षा';

  @override
  String get paramForecastHumidity => '48 घंटे अधिकतम नमी पूर्वानुमान';

  @override
  String get paramForecastRain => '48 घंटे वर्षा पूर्वानुमान';

  @override
  String get paramSoilMoisture => 'मिट्टी की नमी';

  @override
  String get paramSoilPh => 'मिट्टी का pH';

  @override
  String get paramSoilN => 'मिट्टी में नाइट्रोजन (N)';

  @override
  String get paramSoilP => 'मिट्टी में फॉस्फोरस (P)';

  @override
  String get paramSoilK => 'मिट्टी में पोटाश (K)';

  @override
  String get paramCropStage => 'फसल वृद्धि चरण';

  @override
  String get paramLeafMatch => 'पत्ती फोटो CNN मिलान';

  @override
  String get pestWhitefly => 'सफेद मक्खी गतिविधि';

  @override
  String get pestBollworm => 'सुंडी (बॉलवर्म) गतिविधि';

  @override
  String get pestJassid => 'जैसिड गतिविधि';

  @override
  String get pestThrips => 'थ्रिप्स गतिविधि';

  @override
  String get pestCaterpillar => 'इल्ली गतिविधि';

  @override
  String get pestRhizomeFly => 'राइजोम मक्खी गतिविधि';

  @override
  String get pestShootBorer => 'तना छेदक गतिविधि';

  @override
  String get pestAphid => 'माहू (एफिड) गतिविधि';

  @override
  String get pestLeafMiner => 'पत्ती सुरंग कीट';

  @override
  String get stagePreSowing => 'बुवाई पूर्व';

  @override
  String get stageEstablishment => 'अंकुरण चरण';

  @override
  String get stageVegetative => 'वानस्पतिक वृद्धि';

  @override
  String get stageReproductive => 'फूल और फली चरण';

  @override
  String get stageMaturity => 'पकने का चरण';

  @override
  String riskSummaryText(
    String disease,
    String level,
    String score,
    int matchedCount,
    int unmatchedCount,
    String completeness,
  ) {
    return '$disease: $level ($score/100) — $matchedCount मिले, $unmatchedCount नहीं मिले ($completeness% डेटा)';
  }

  @override
  String insufficientSummaryText(String disease, String completeness) {
    return '$disease के लिए पर्याप्त डेटा नहीं: $completeness% नियम भार उपलब्ध (न्यूनतम 50% आवश्यक)।';
  }

  @override
  String noRulesConfiguredSummaryText(String disease) {
    return '$disease के लिए अभी तक नियम सेट नहीं हैं।';
  }

  @override
  String paramMatchedReason(String label, String actual, String expected) {
    return '$label $actual है, जो अनुकूल सीमा ($expected) के भीतर है।';
  }

  @override
  String paramUnmatchedReason(String label, String actual, String expected) {
    return '$label $actual है, जो अनुकूल सीमा ($expected) से बाहर है।';
  }

  @override
  String paramMissingReason(String label) {
    return '$label उपलब्ध नहीं है, इसलिए इसे सुरक्षित न मानकर अलग रखा गया।';
  }

  @override
  String paramNotConfiguredReason(String label) {
    return '$label के लिए नियम अभी सेट नहीं है।';
  }

  @override
  String get soilExpired =>
      'मिट्टी की रीडिंग 24 घंटे से अधिक पुरानी है — मिट्टी की नमी व pH छूटे हुए माने गए हैं।';

  @override
  String get errorUnsupportedImageType => 'कृपया JPEG या PNG फोटो चुनें';

  @override
  String get errorImageTooLarge => 'फोटो बहुत बड़ा है (अधिकतम 5 MB) ।';

  @override
  String get errorNetwork =>
      'सर्वर से संपर्क नहीं हो सका। अपना इंटरनेट जांचें।';

  @override
  String get errorUnauthorized =>
      'साइन-इन समाप्त हो गया या अनुमति नहीं है। कृपया फिर से साइन इन करें।';

  @override
  String get errorInvalidDeviceKey => 'ESP32 डिवाइस ID या कुंजी गलत है।';

  @override
  String get errorServiceUnavailable =>
      'सर्वर सेवा अस्थायी रूप से उपलब्ध नहीं है।';

  @override
  String get errorInvalidInput =>
      'कृपया दर्ज किए गए मान जांचें और फिर प्रयास करें।';

  @override
  String get errorSignInFailed =>
      'Google साइन इन पूरा नहीं हो सका। कृपया फिर प्रयास करें।';

  @override
  String get errorUnexpected => 'कुछ गलत हो गया। कृपया फिर प्रयास करें।';

  @override
  String invalidNumberError(String label) {
    return '$label एक मान्य संख्या होनी चाहिए।';
  }

  @override
  String rangeValidationError(String label, String min, String max) {
    return '$label $min और $max के बीच होना चाहिए।';
  }

  @override
  String serverHealthDetails(String status, String firebase, String weather) {
    return '$status (Firebase: $firebase, मौसम: $weather)';
  }

  @override
  String get statusReady => 'तैयार';

  @override
  String get statusNotReady => 'सेट नहीं';

  @override
  String get soilCardTitle => 'मिट्टी की रीडिंग';

  @override
  String soilMoistureLine(String moisture) {
    return 'नमी: $moisture%';
  }

  @override
  String soilPhLine(String ph) {
    return 'pH: $ph';
  }

  @override
  String get soilValueMissing => 'अनुपलब्ध';

  @override
  String get moistureExpiredLabel => 'नमी रीडिंग पुरानी (>24 घंटे)';

  @override
  String get phExpiredLabel => 'pH रीडिंग पुरानी (>30 दिन)';

  @override
  String get soilPhCardTitle => 'मिट्टी का pH (किसान प्रविष्टि)';

  @override
  String get soilPhHealthCardHint =>
      'अपने मृदा स्वास्थ्य कार्ड (Soil Health Card) से pH मान दर्ज करें (0-14)। यह 30 दिनों तक मान्य रहता है।';

  @override
  String get saveSoilPh => 'मिट्टी का pH सहेजें';

  @override
  String get soilPhSaved => 'मिट्टी का pH सहेजा गया';

  @override
  String get manualMoistureHint =>
      'ESP32 उपलब्ध न होने पर वैकल्पिक मैनुअल मिट्टी नमी (%) प्रविष्टि।';

  @override
  String get esp32MoistureNote =>
      'ESP32 केवल मिट्टी की नमी (0-100%) मापता है। pH ऊपर मैनुअल रूप से दर्ज करें।';
}
