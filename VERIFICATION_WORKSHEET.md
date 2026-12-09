# CropGuard — Rules & Preventive Actions Verification Worksheet

Generated directly from [rules_template.json](backend/app/seed/rules_template.json), [RULES_TO_RESEARCH.csv](docs/RULES_TO_RESEARCH.csv), [PREVENTIVE_ACTIONS_TO_RESEARCH.csv](docs/PREVENTIVE_ACTIONS_TO_RESEARCH.csv), and backend engine/service code ([assessment_service.py](backend/app/services/assessment_service.py), [weather_service.py](backend/app/services/weather_service.py), [soil_service.py](backend/app/services/soil_service.py), [crop_stage.py](backend/app/engine/crop_stage.py), [csv_rules.py](backend/app/engine/csv_rules.py), [risk_engine.py](backend/app/engine/risk_engine.py)).

---

## 1. Disease Rules Summary (9 Diseases, `135` Total Parameter Rows: `16` Filled, `119` Empty, `0` Verified)

> All `9/9` diseases currently have rule-level `verified: false` and parameter-level `verified: false`. Empty parameters have `min: null`, `max: null`, `favourableValues: []`, `weight: null`, and `source: ""`, so [risk_engine.py](backend/app/engine/risk_engine.py) treats them as `not_configured` (excluded from scoring).

| # | Crop & Disease (`ruleId`) | Filled Parameters & Current Values | Empty Parameter Names | Rule `verified` & Citation |
|---:|---|---|---|---|
| 1 | **Cotton — Bacterial Blight**<br>`cotton__bacterial_blight`<br>MR: करपा (जिवाणूजन्य करपा)<br>HI: जीवाणु झुलसा | • `air_temp_c` (`°C`): **30.0 – 40.0 °C**, weight **35.0** (`verified: false`)<br>• `air_humidity_pct` (`%`): **85.0 – 100.0 %**, weight **65.0** (`verified: false`) | `rain_24h_mm`, `forecast_max_humidity_pct`, `forecast_rain_mm`, `soil_moisture_pct`, `soil_ph`, `soil_n`, `soil_p`, `soil_k`, `crop_stage`, `pest_whitefly`, `pest_bollworm`, `pest_jassid`, `pest_thrips`, `leaf_disease_match` *(14 empty)* | `false`<br>TNAU AgriTech (`cotton_d9.html`) ; ACES (`ANR-3270_BacterialBlightOfCotton_072426L-G.pdf`) |
| 2 | **Cotton — Alternaria Leaf Spot**<br>`cotton__alternaria_leaf_spot`<br>MR: अल्टरनेरिया पानांवरील ठिपके<br>HI: अल्टरनेरिया पत्ती धब्बा | • `air_temp_c` (`°C`): **20.0 – 30.0 °C**, weight **35.0** (`verified: false`)<br>• `air_humidity_pct` (`%`): **80.0 – 100.0 %**, weight **65.0** (`verified: false`) | `rain_24h_mm`, `forecast_max_humidity_pct`, `forecast_rain_mm`, `soil_moisture_pct`, `soil_ph`, `soil_n`, `soil_p`, `soil_k`, `crop_stage`, `pest_whitefly`, `pest_bollworm`, `pest_jassid`, `pest_thrips`, `leaf_disease_match` *(14 empty)* | `false`<br>FAO AGRIS (`65df33796eef00c2cea21624`) ; TNAU AgriTech (`cotton_d6.html`) |
| 3 | **Onion — Purple Blotch**<br>`onion__purple_blotch`<br>MR: जांभळा करपा<br>HI: बैंगनी धब्बा | • `air_temp_c` (`°C`): **21.0 – 30.0 °C**, weight **35.0** (`verified: false`)<br>• `air_humidity_pct` (`%`): **80.0 – 100.0 %**, weight **65.0** (`verified: false`) | `rain_24h_mm`, `forecast_max_humidity_pct`, `forecast_rain_mm`, `soil_moisture_pct`, `soil_ph`, `soil_n`, `soil_p`, `soil_k`, `crop_stage`, `pest_thrips`, `pest_caterpillar`, `leaf_disease_match` *(12 empty)* | `false`<br>Plantix (`100278`, 21–30 °C / 80–90% RH); ResearchGate (`230180307`, 21–30 °C); Nunhems Maharashtra (80–90% RH) |
| 4 | **Onion — Stemphylium Blight**<br>`onion__stemphylium_blight`<br>MR: स्टेम्फिलियम करपा<br>HI: स्टेम्फीलियम झुलसा | • `air_temp_c` (`°C`): **18.0 – 26.0 °C**, weight **35.0** (`verified: false`)<br>• `air_humidity_pct` (`%`): **80.0 – 100.0 %**, weight **65.0** (`verified: false`) | `rain_24h_mm`, `forecast_max_humidity_pct`, `forecast_rain_mm`, `soil_moisture_pct`, `soil_ph`, `soil_n`, `soil_p`, `soil_k`, `crop_stage`, `pest_thrips`, `pest_caterpillar`, `leaf_disease_match` *(12 empty)* | `false`<br>VRI NZ (18–25 °C); PlantAnimalia `377` (17.5–26.5 °C, 65–85% RH); Agrobotany (above 85% RH; 80 noted as compromise) |
| 5 | **Turmeric — Leaf Blotch**<br>`turmeric__leaf_blotch`<br>MR: पानांवरील करपा<br>HI: पत्ती धब्बा | • `air_temp_c` (`°C`): **21.0 – 24.0 °C**, weight **35.0** (`verified: false`)<br>• `air_humidity_pct` (`%`): **80.0 – 100.0 %**, weight **65.0** (`verified: false`) | `rain_24h_mm`, `forecast_max_humidity_pct`, `forecast_rain_mm`, `soil_moisture_pct`, `soil_ph`, `soil_n`, `soil_p`, `soil_k`, `crop_stage`, `pest_rhizome_fly`, `pest_shoot_borer`, `pest_thrips`, `leaf_disease_match` *(13 empty)* | `false`<br>TNAU AgriTech (`turmeric_ex.html`) ; CELKAU (`Turmeric/plant_protection.aspx`) |
| 6 | **Turmeric — Rhizome Rot**<br>`turmeric__rhizome_rot`<br>MR: कंदकुज<br>HI: प्रकंद सड़न | *(None — 0 filled)* | `air_temp_c`, `air_humidity_pct`, `rain_24h_mm`, `forecast_max_humidity_pct`, `forecast_rain_mm`, `soil_moisture_pct`, `soil_ph`, `soil_n`, `soil_p`, `soil_k`, `crop_stage`, `pest_rhizome_fly`, `pest_shoot_borer`, `pest_thrips`, `leaf_disease_match` *(15 empty)* | `false`<br>*(Empty — rule returns `insufficient_data`)* |
| 7 | **Groundnut — Early Leaf Spot (Tikka)**<br>`groundnut__early_leaf_spot`<br>MR: लवकर येणारा टिक्का रोग<br>HI: अगेती टिक्का रोग | • `air_temp_c` (`°C`): **20.0 – 30.0 °C**, weight **35.0** (`verified: false`)<br>• `air_humidity_pct` (`%`): **85.0 – 100.0 %**, weight **65.0** (`verified: false`) | `rain_24h_mm`, `forecast_max_humidity_pct`, `forecast_rain_mm`, `soil_moisture_pct`, `soil_ph`, `soil_n`, `soil_p`, `soil_k`, `crop_stage`, `pest_aphid`, `pest_thrips`, `pest_leaf_miner`, `leaf_disease_match` *(13 empty)* | `false`<br>TNAU AgriTech (`Crop-production-pathology-crp-4.html`, noted low confidence) |
| 8 | **Groundnut — Late Leaf Spot (Tikka)**<br>`groundnut__late_leaf_spot`<br>MR: उशिरा येणारा टिक्का रोग<br>HI: पछेती टिक्का रोग | • `air_temp_c` (`°C`): **20.0 – 30.0 °C**, weight **35.0** (`verified: false`)<br>• `air_humidity_pct` (`%`): **85.0 – 100.0 %**, weight **65.0** (`verified: false`) | `rain_24h_mm`, `forecast_max_humidity_pct`, `forecast_rain_mm`, `soil_moisture_pct`, `soil_ph`, `soil_n`, `soil_p`, `soil_k`, `crop_stage`, `pest_aphid`, `pest_thrips`, `pest_leaf_miner`, `leaf_disease_match` *(13 empty)* | `false`<br>ICRISAT OAR (`CP_576.pdf`, noted low confidence; interpolated) |
| 9 | **Groundnut — Rust**<br>`groundnut__rust`<br>MR: तांबेरा<br>HI: रतुआ रोग | • `air_temp_c` (`°C`): **20.0 – 25.0 °C**, weight **35.0** (`verified: false`)<br>• `air_humidity_pct` (`%`): **85.0 – 100.0 %**, weight **65.0** (`verified: false`) | `rain_24h_mm`, `forecast_max_humidity_pct`, `forecast_rain_mm`, `soil_moisture_pct`, `soil_ph`, `soil_n`, `soil_p`, `soil_k`, `crop_stage`, `pest_aphid`, `pest_thrips`, `pest_leaf_miner`, `leaf_disease_match` *(13 empty)* | `false`<br>TNAU AgriTech (`Crop-production-pathology-crp-6.html`) |

---

## 2. Parameter Reference: Units & Exact Code Meanings

Every parameter key below is populated in [assessment_service.py](backend/app/services/assessment_service.py) and evaluated by [risk_engine.py](backend/app/engine/risk_engine.py) (`min <= actual <= max` for numeric; case-insensitive membership in `favourableValues` for categorical):

| Parameter Key | Rule Type & Unit | Label in Rules | Source & Exact Meaning in Code |
|---|---|---|---|
| `air_temp_c` | `numeric`, `°C` | Air Temperature | OpenWeatherMap current `main.temp` in metric Celsius (`weather_service.py`). Treated as `missing` if OWM fails and no cache `<= 24h` exists. Never read from hardware sensors. |
| `air_humidity_pct` | `numeric`, `%` | Air Relative Humidity | OpenWeatherMap current `main.humidity` (`0–100%`, `csv_rules.py` enforces `0–100`). Treated as `missing` if weather unavailable/expired (`> 24h`). |
| `rain_24h_mm` | `numeric`, `mm` | 24h Rainfall | True past-24h rainfall total (`rain24hMm`, sum of the trailing 24 hourly `rain` values in mm) fetched from Open-Meteo (`hourly=rain&past_days=1&forecast_days=1&timezone=UTC`; no API key) in [weather_service.py](backend/app/services/weather_service.py). Returns `None` (`missing` in the risk engine, never `0.0`) if Open-Meteo fails or returns incomplete data (`< 24` values or `null` entries). Bounds validated `>= 0`. |
| `forecast_max_humidity_pct` | `numeric`, `%` | 48h Forecast Max Humidity | Maximum `main.humidity` across the next `16` 3-hour forecast slots (`48h`) from OpenWeatherMap 5-day/3h forecast (`weather_service.py`). Validated `0–100%`. |
| `forecast_rain_mm` | `numeric`, `mm` | 48h Forecast Rainfall | Sum of `rain["3h"]` across the next `16` 3-hour forecast slots (`48h` total expected rainfall in mm, `weather_service.py`). Validated `>= 0`. |
| `soil_moisture_pct` | `numeric`, `%` | Soil Moisture | Latest valid moisture reading (`0–100%`) resolved by `resolve_latest_soil_state()` (`soil_service.py`) from paired ESP32 (`esp32`, ignored if `pairedDeviceId` is empty), manual, or simulated readings within **24 hours** (`SOIL_MAX_STALE_HOURS`). `None` (`missing`) if older than 24h. |
| `soil_ph` | `numeric`, `pH` | Soil pH | Latest manual/simulated soil pH (`0–14`) from `resolve_latest_soil_state()` within **30 days** (`SOIL_PH_MAX_STALE_DAYS`). ESP32 ingest rejects pH (`422`). `None` (`missing`) if older than 30d. |
| `soil_n` | `numeric`, `kg/ha` | Soil Nitrogen (N) | Static farm Soil Health Card `farm.soilNpk.n` (`>= 0` in `csv_rules.py`). Optional (`None` if omitted). |
| `soil_p` | `numeric`, `kg/ha` | Soil Phosphorus (P) | Static farm Soil Health Card `farm.soilNpk.p` (`>= 0`). Optional. |
| `soil_k` | `numeric`, `kg/ha` | Soil Potassium (K) | Static farm Soil Health Card `farm.soilNpk.k` (`>= 0`). Optional. |
| `crop_stage` | `categorical`, `""` | Crop Growth Stage | Computed from `today - sowingDate` in [crop_stage.py](backend/app/engine/crop_stage.py): `<0` days `pre_sowing`, `0–20` `establishment`, `21–60` `vegetative`, `61–105` `reproductive`, `>105` `maturity` (`None` if `sowingDate` missing). |
| `pest_whitefly` | `categorical`, `""` | Whitefly Activity *(Cotton)* | Value from farmer `insectReports` (`none`, `low`, `high`) merged via `merge_pest_observations()` (`assessment_service.py`). Currently no `seasonal_defaults` dict is passed, so unreported pests are `missing`. |
| `pest_bollworm` | `categorical`, `""` | Bollworm Activity *(Cotton)* | Farmer-reported pest activity (`none`, `low`, `high`) for Cotton. |
| `pest_jassid` | `categorical`, `""` | Jassid Activity *(Cotton)* | Farmer-reported pest activity (`none`, `low`, `high`) for Cotton. |
| `pest_thrips` | `categorical`, `""` | Thrips Activity *(All 4 crops)* | Farmer-reported pest activity (`none`, `low`, `high`); tracked across Cotton, Onion, Turmeric, and Groundnut. |
| `pest_caterpillar` | `categorical`, `""` | Caterpillar Activity *(Onion)* | Farmer-reported pest activity (`none`, `low`, `high`) for Onion. |
| `pest_rhizome_fly` | `categorical`, `""` | Rhizome Fly Activity *(Turmeric)* | Farmer-reported pest activity (`none`, `low`, `high`) for Turmeric. |
| `pest_shoot_borer` | `categorical`, `""` | Shoot Borer Activity *(Turmeric)* | Farmer-reported pest activity (`none`, `low`, `high`) for Turmeric. |
| `pest_aphid` | `categorical`, `""` | Aphid Activity *(Groundnut)* | Farmer-reported pest activity (`none`, `low`, `high`) for Groundnut. |
| `pest_leaf_miner` | `categorical`, `""` | Leaf Miner Activity *(Groundnut)* | Farmer-reported pest activity (`none`, `low`, `high`) for Groundnut. |
| `leaf_disease_match` | `categorical`, `""` | Leaf Photo CNN Match | Set to `analysis["predictedLabel"]` in `assessment_service.py` **only if** `leafImageId` was attached AND CNN screening had `accepted == true` (otherwise `None` / `missing`). Currently unconfigured (`weight: null`) across all 9 rules, so it does not change risk scores. |

---

## 3. Preventive Actions Grouped by Disease (`29` Total, `0` Verified)

*(Contents verified identical between [PREVENTIVE_ACTIONS_TO_RESEARCH.csv](docs/PREVENTIVE_ACTIONS_TO_RESEARCH.csv) and [rules_template.json](backend/app/seed/rules_template.json). All carry `verified: false`.)*

### 1. Cotton — Bacterial Blight (`cotton__bacterial_blight`, 4 actions)
1. **EN:** Plant a bacterial-blight-resistant cotton variety and use clean seed.
   - **MR:** जिवाणूजन्य करपा रोगास प्रतिकारक कापूस वाण लावा आणि स्वच्छ बियाणे वापरा.
   - **HI:** जीवाणु झुलसा रोग प्रतिरोधी कपास किस्म लगाएं और साफ बीज का उपयोग करें।
   - **Source / Verified:** `https://www.aces.edu/wp-content/uploads/2026/07/ANR-3270_BacterialBlightOfCotton_072426L-G.pdf ; https://agritech.tnau.ac.in/crop_protection/cotton_diseases/cotton_d9.html` | `verified: false` *(A1)*
2. **EN:** Keep enough potassium in the soil, and avoid poor tillage and late irrigation.
   - **MR:** जमिनीत पुरेसे पोटॅश ठेवा; खराब मशागत आणि उशिरा सिंचन टाळा.
   - **HI:** मिट्टी में पर्याप्त पोटाश रखें; खराब जुताई और देर से सिंचाई से बचें।
   - **Source / Verified:** `https://agritech.tnau.ac.in/crop_protection/cotton_diseases/cotton_d9.html (inferred from the favourable-conditions list)` | `verified: false` *(A2)*
3. **EN:** After harvest, shred or remove cotton stalks, and avoid moving equipment through wet fields.
   - **MR:** काढणीनंतर कापसाच्या काड्या तोडून टाका किंवा काढून टाका; ओल्या शेतात अवजारे नेणे टाळा.
   - **HI:** कटाई के बाद कपास के डंठल काटकर नष्ट करें या हटा दें; गीले खेत में उपकरण चलाने से बचें।
   - **Source / Verified:** `https://cropscience.bayer.us/articles/dad/bacterial-blight-in-cotton` | `verified: false` *(A3)*
4. **EN:** Ask your local agriculture officer before spraying any fungicide.
   - **MR:** बुरशीनाशक फवारण्यापूर्वी स्थानिक कृषी अधिकाऱ्यांचा सल्ला घ्या.
   - **HI:** फफूंदनाशक छिड़कने से पहले स्थानीय कृषि अधिकारी से सलाह लें।
   - **Source / Verified:** `general safety advice, no citation` | `verified: false` *(A12)*

### 2. Cotton — Alternaria Leaf Spot (`cotton__alternaria_leaf_spot`, 3 actions)
1. **EN:** Remove and destroy infected plant residues, and plough deeply in summer.
   - **MR:** रोगग्रस्त पिकाचे अवशेष काढून नष्ट करा आणि उन्हाळ्यात खोल नांगरट करा.
   - **HI:** रोगग्रस्त फसल अवशेष हटाकर नष्ट करें और गर्मियों में गहरी जुताई करें।
   - **Source / Verified:** `https://agritech.tnau.ac.in/crop_protection/cotton_diseases/cotton_d6.html` | `verified: false` *(A4)*
2. **EN:** Keep enough space between plants for air to move, and avoid potassium deficiency.
   - **MR:** हवा खेळती राहण्यासाठी रोपांमध्ये पुरेसे अंतर ठेवा आणि पोटॅशची कमतरता टाळा.
   - **HI:** हवा के आवागमन के लिए पौधों के बीच पर्याप्त दूरी रखें और पोटाश की कमी न होने दें।
   - **Source / Verified:** `https://plantix.net/en/library/plant-diseases/100104/alternaria-leaf-spot-of-cotton/` | `verified: false` *(A5)*
3. **EN:** Ask your local agriculture officer before spraying any fungicide.
   - **MR:** बुरशीनाशक फवारण्यापूर्वी स्थानिक कृषी अधिकाऱ्यांचा सल्ला घ्या.
   - **HI:** फफूंदनाशक छिड़कने से पहले स्थानीय कृषि अधिकारी से सलाह लें।
   - **Source / Verified:** `general safety advice, no citation` | `verified: false` *(A12)*

### 3. Onion — Purple Blotch (`onion__purple_blotch`, 5 actions)
1. **EN:** Use drip irrigation instead of overhead irrigation so leaves do not stay wet for long.
   - **MR:** फवारा सिंचनाऐवजी ठिबक सिंचन वापरा, म्हणजे पाने जास्त वेळ ओली राहणार नाहीत. *(needs native check)*
   - **HI:** ऊपर से सिंचाई की जगह ड्रिप सिंचाई करें, ताकि पत्तियां ज्यादा देर गीली न रहें। *(needs native check)*
   - **Source / Verified:** `https://www.nunhems.com/in/en/disease-management/onion-disease-management` | `verified: false`
2. **EN:** Control thrips, because weakened plants get the disease more easily.
   - **MR:** थ्रिप्सवर नियंत्रण ठेवा, कारण कमकुवत झाडे रोगाला लवकर बळी पडतात. *(needs native check)*
   - **HI:** थ्रिप्स का नियंत्रण करें, क्योंकि कमजोर पौधों में रोग जल्दी लगता है। *(needs native check)*
   - **Source / Verified:** `https://plantix.net/en/library/plant-diseases/100278/purple-blotch-of-onion/` | `verified: false`
3. **EN:** Keep proper spacing between plants so air can move through the crop.
   - **MR:** हवा खेळती राहण्यासाठी रोपांमध्ये योग्य अंतर ठेवा. *(needs native check)*
   - **HI:** हवा के आवागमन के लिए पौधों के बीच उचित दूरी रखें। *(needs native check)*
   - **Source / Verified:** `https://www.agrobotany.in/2025/07/purple-blotch-and-stemphylium-blight.html` | `verified: false`
4. **EN:** Harvest in dry weather.
   - **MR:** काढणी कोरड्या हवामानात करा. *(needs native check)*
   - **HI:** कटाई सूखे मौसम में करें। *(needs native check)*
   - **Source / Verified:** `https://www.nunhems.com/in/en/disease-management/onion-disease-management` | `verified: false`
5. **EN:** Ask your local agriculture officer before spraying any fungicide.
   - **MR:** बुरशीनाशक फवारण्यापूर्वी स्थानिक कृषी अधिकाऱ्यांचा सल्ला घ्या.
   - **HI:** फफूंदनाशक छिड़कने से पहले स्थानीय कृषि अधिकारी से सलाह लें।
   - **Source / Verified:** `general safety advice, no citation` | `verified: false`

### 4. Onion — Stemphylium Blight (`onion__stemphylium_blight`, 5 actions)
1. **EN:** Use drip irrigation instead of overhead irrigation so leaves do not stay wet for long.
   - **MR:** फवारा सिंचनाऐवजी ठिबक सिंचन वापरा, म्हणजे पाने जास्त वेळ ओली राहणार नाहीत. *(needs native check)*
   - **HI:** ऊपर से सिंचाई की जगह ड्रिप सिंचाई करें, ताकि पत्तियां ज्यादा देर गीली न रहें। *(needs native check)*
   - **Source / Verified:** `https://www.nunhems.com/in/en/disease-management/onion-disease-management` | `verified: false`
2. **EN:** Control thrips, because weakened plants get the disease more easily.
   - **MR:** थ्रिप्सवर नियंत्रण ठेवा, कारण कमकुवत झाडे रोगाला लवकर बळी पडतात. *(needs native check)*
   - **HI:** थ्रिप्स का नियंत्रण करें, क्योंकि कमजोर पौधों में रोग जल्दी लगता है। *(needs native check)*
   - **Source / Verified:** `https://plantix.net/en/library/plant-diseases/100278/purple-blotch-of-onion/` | `verified: false`
3. **EN:** Keep proper spacing between plants so air can move through the crop.
   - **MR:** हवा खेळती राहण्यासाठी रोपांमध्ये योग्य अंतर ठेवा. *(needs native check)*
   - **HI:** हवा के आवागमन के लिए पौधों के बीच उचित दूरी रखें। *(needs native check)*
   - **Source / Verified:** `https://www.agrobotany.in/2025/07/purple-blotch-and-stemphylium-blight.html` | `verified: false`
4. **EN:** Harvest in dry weather.
   - **MR:** काढणी कोरड्या हवामानात करा. *(needs native check)*
   - **HI:** कटाई सूखे मौसम में करें। *(needs native check)*
   - **Source / Verified:** `https://www.nunhems.com/in/en/disease-management/onion-disease-management` | `verified: false`
5. **EN:** Ask your local agriculture officer before spraying any fungicide.
   - **MR:** बुरशीनाशक फवारण्यापूर्वी स्थानिक कृषी अधिकाऱ्यांचा सल्ला घ्या.
   - **HI:** फफूंदनाशक छिड़कने से पहले स्थानीय कृषि अधिकारी से सलाह लें।
   - **Source / Verified:** `general safety advice, no citation` | `verified: false`

### 5. Turmeric — Leaf Blotch (`turmeric__leaf_blotch`, 3 actions)
1. **EN:** Collect infected, dried leaves and burn them.
   - **MR:** रोगग्रस्त वाळलेली पाने गोळा करून जाळून टाका.
   - **HI:** रोगग्रस्त सूखी पत्तियां इकट्ठा करके जला दें।
   - **Source / Verified:** `https://eagriorg.github.io/eagri50/PATH272/lecture07/lec07.pdf` | `verified: false` *(A6)*
2. **EN:** Rotate crops where possible.
   - **MR:** शक्य असेल तेथे पिकांची फेरपालट करा.
   - **HI:** जहां संभव हो फसल चक्र अपनाएं।
   - **Source / Verified:** `https://eagriorg.github.io/eagri50/PATH272/lecture07/lec07.pdf ; https://agritech.tnau.ac.in/govt_schemes_services/aas/turmeric_ex.html` | `verified: false` *(A7)*
3. **EN:** Ask your local agriculture officer before spraying any fungicide.
   - **MR:** बुरशीनाशक फवारण्यापूर्वी स्थानिक कृषी अधिकाऱ्यांचा सल्ला घ्या.
   - **HI:** फफूंदनाशक छिड़कने से पहले स्थानीय कृषि अधिकारी से सलाह लें।
   - **Source / Verified:** `general safety advice, no citation` | `verified: false` *(A12)*

### 6. Turmeric — Rhizome Rot (`turmeric__rhizome_rot`, 4 actions)
1. **EN:** Rotate crops where possible.
   - **MR:** शक्य असेल तेथे पिकांची फेरपालट करा.
   - **HI:** जहां संभव हो फसल चक्र अपनाएं।
   - **Source / Verified:** `https://eagriorg.github.io/eagri50/PATH272/lecture07/lec07.pdf ; https://agritech.tnau.ac.in/govt_schemes_services/aas/turmeric_ex.html` | `verified: false` *(A7)*
2. **EN:** Grow turmeric in light, well-drained soil and avoid waterlogging.
   - **MR:** हळद हलक्या, चांगला निचरा होणाऱ्या जमिनीत लावा आणि पाणी साचू देऊ नका.
   - **HI:** हल्दी हल्की, अच्छे जल निकास वाली मिट्टी में लगाएं और पानी जमा न होने दें।
   - **Source / Verified:** `https://agritech.tnau.ac.in/govt_schemes_services/aas/turmeric_ex.html ; https://plantix.net/en/library/plant-diseases/100365/rhizome-rot/` | `verified: false` *(A8)*
3. **EN:** Plant only disease-free rhizomes.
   - **MR:** फक्त रोगमुक्त कंद लावा.
   - **HI:** केवल रोगमुक्त प्रकंद लगाएं।
   - **Source / Verified:** `https://agritech.tnau.ac.in/govt_schemes_services/aas/turmeric_ex.html` | `verified: false` *(A9)*
4. **EN:** Ask your local agriculture officer before spraying any fungicide.
   - **MR:** बुरशीनाशक फवारण्यापूर्वी स्थानिक कृषी अधिकाऱ्यांचा सल्ला घ्या.
   - **HI:** फफूंदनाशक छिड़कने से पहले स्थानीय कृषि अधिकारी से सलाह लें।
   - **Source / Verified:** `general safety advice, no citation` | `verified: false` *(A12)*

### 7. Groundnut — Early Leaf Spot (Tikka) (`groundnut__early_leaf_spot`, 2 actions)
1. **EN:** Avoid heavy doses of nitrogen and phosphorus fertiliser.
   - **MR:** नत्र आणि स्फुरद खतांच्या जास्त मात्रा टाळा.
   - **HI:** नाइट्रोजन और फॉस्फोरस उर्वरक की अधिक मात्रा से बचें।
   - **Source / Verified:** `https://agritech.tnau.ac.in/agriculture/Crop-production-pathology-crp-4.html` | `verified: false` *(A10)*
2. **EN:** Ask your local agriculture officer before spraying any fungicide.
   - **MR:** बुरशीनाशक फवारण्यापूर्वी स्थानिक कृषी अधिकाऱ्यांचा सल्ला घ्या.
   - **HI:** फफूंदनाशक छिड़कने से पहले स्थानीय कृषि अधिकारी से सलाह लें।
   - **Source / Verified:** `general safety advice, no citation` | `verified: false` *(A12)*

### 8. Groundnut — Late Leaf Spot (Tikka) (`groundnut__late_leaf_spot`, 1 action)
1. **EN:** Ask your local agriculture officer before spraying any fungicide.
   - **MR:** बुरशीनाशक फवारण्यापूर्वी स्थानिक कृषी अधिकाऱ्यांचा सल्ला घ्या.
   - **HI:** फफूंदनाशक छिड़कने से पहले स्थानीय कृषि अधिकारी से सलाह लें।
   - **Source / Verified:** `general safety advice, no citation` | `verified: false` *(A12)*

### 9. Groundnut — Rust (`groundnut__rust`, 2 actions)
1. **EN:** Remove volunteer groundnut plants, because rust survives on them.
   - **MR:** आपोआप उगवलेली भुईमुगाची रोपे काढून टाका, कारण त्यावर तांबेरा टिकून राहतो.
   - **HI:** अपने आप उगे मूंगफली के पौधे हटा दें, क्योंकि रस्ट उन पर बचा रहता है।
   - **Source / Verified:** `https://agritech.tnau.ac.in/agriculture/Crop-production-pathology-crp-6.html` | `verified: false` *(A11)*
2. **EN:** Ask your local agriculture officer before spraying any fungicide.
   - **MR:** बुरशीनाशक फवारण्यापूर्वी स्थानिक कृषी अधिकाऱ्यांचा सल्ला घ्या.
   - **HI:** फफूंदनाशक छिड़कने से पहले स्थानीय कृषि अधिकारी से सलाह लें।
   - **Source / Verified:** `general safety advice, no citation` | `verified: false` *(A12)*
