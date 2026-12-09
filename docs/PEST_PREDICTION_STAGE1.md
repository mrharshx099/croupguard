# Pest Prediction — Stage 1: Verified Literature Research & Design Proposal

> [!IMPORTANT]
> **Status:** **Stage 1 ONLY — Research & Design Proposal (STOPPED awaiting user approval).**
> No `pest_rules` collection, CSV importer, backend routes, or Flutter UI changes have been implemented yet.

---

## 1. Verified Research Table (Onion & Cotton — Maharashtra / Pune Context)

Rules for this table:
- Only peer-reviewed papers and official Indian agricultural institute sources (**ICAR-DOGR**, **ICAR-CICR**, **ICAR IJPP**, **TNAU Agritech**, open-access **PMC** studies) directly retrieved and inspected are cited below.
- Numeric ranges and crop-age bounds appear **only** when explicitly stated in the inspected source. Where a source only describes a directional correlation or general qualitative weather pattern without a numeric bound, the **Value / Range** column is intentionally left **empty**.

### A. Onion (*Allium cepa*) — Maharashtra / Pune Focus

| Pest | Parameter (`engine key`) | Favourable Value / Range | Exact Source URL | What the Source Actually Says (Verbatim / Exact Finding) |
| :--- | :--- | :--- | :--- | :--- |
| **Onion Thrips** (*Thrips tabaci*) | `air_temp_c` | `15–25` °C (egg hatchability optimum); `20.8–27.7` °C (aerial dispersal); `30` °C (growth/development optimum) | [ICAR-DOGR PMC10188569](https://pmc.ncbi.nlm.nih.gov/articles/PMC10188569/) | *"temperature between 15 and 25 °C has been found to be optimum for maximum (> 80%) hatchability"* ; growth/development peaks around `30 °C` (`25–35 °C` shortens development); aerial dispersal occurs between `20.8 and 27.7 °C` (stops `> 30.6 °C`). |
| **Onion Thrips** (*Thrips tabaci*) | `air_temp_c` | *(directional positive correlation; no single field threshold stated)* | [ICAR IJPP 105705](https://epubs.icar.org.in/index.php/IJPP/article/view/105705) | *"Temperature and relative humidity were the most important weather factors affecting thrips population on onion... significant positive correlation was found between temperature and the density of thrips on cultivars."* |
| **Onion Thrips** (*Thrips tabaci*) | `air_humidity_pct` | *(empty — negative correlation only; no field cutoff numeric range stated)* | [ICAR IJPP 105705](https://epubs.icar.org.in/index.php/IJPP/article/view/105705) | *"Average relative humidity was correlated negatively significant"* with *Thrips tabaci* density across weekly cultivar observations. |
| **Onion Thrips** (*Thrips tabaci*) | `rain_24h_mm` / Dry Spell | *(empty — qualitative trigger: dry spell = surge, heavy rain = wash-off; no mm threshold stated)* | [ICAR-DOGR Drought Advisory](https://www.dogr.res.in/index.php/component/content/article/advisoryfordrought?layout=edit&catid=2) ; [PMC10188569](https://pmc.ncbi.nlm.nih.gov/articles/PMC10188569/) | DOGR: *"During dry spell, thrips population may increase above economic threshold level (10 thrips/plant)"*. PMC10188569: *"Generally, thrips populations multiply in hot and dry weather, while heavy rains wipe the thrips off the plants"*. |
| **Onion Thrips** (*Thrips tabaci*) | `crop_stage` (Days After Transplanting) | `0–45` DAT (early infestation symptom window) | [ICAR-DOGR Onion Agropedia](https://www.dogr.res.in/index.php/component/content/article/onion-agropedia-2?layout=edit&catid=2) | *"Thrips infestation at the early stage (transplanting to 45 days) can be identified by curling and twisting of leaves"*; ETL cited as `30 thrips/plant` under standard conditions (`10 thrips/plant` under drought stress). |
| **Onion Cutworm / Armyworm** (*Spodoptera* spp.) | `air_temp_c` / `air_humidity_pct` / `rain_24h_mm` | *(empty — no peer-reviewed Indian Maharashtra numeric onion threshold verified yet)* | — | MPKV Rahuri & onion literature record *Spodoptera* as a foliage/defoliator pest in Maharashtra onion plots, but exact numeric weather bounds for onion were not found in the inspected DOGR/ICAR/PMC sources. Needs dedicated KVK / MPKV bulletin review before configuring values. |

### B. Cotton (*Gossypium* spp.) — Central Zone (Maharashtra) Focus

| Pest | Parameter (`engine key`) | Favourable Value / Range | Exact Source URL | What the Source Actually Says (Verbatim / Exact Finding) |
| :--- | :--- | :--- | :--- | :--- |
| **Cotton Jassids / Leafhopper** (*Amrasca biguttula biguttula*) | `crop_stage` (Days After Sowing) | `1–50` DAS | [ICAR-CICR Tech Bulletin 11](https://cicr.org.in/wp-content/uploads/2026/04/TC_BL_11.pdf) | Table 3 (ETL): Jassids ETL (`1-2 nymphs/leaf`) applies at crop age **`1-50` days**; Table 2 Central Zone peak occurrence: **`July-Nov.`** |
| **Cotton Jassids / Leafhopper** (*Amrasca biguttula biguttula*) | `air_temp_c` / `air_humidity_pct` / `rain_24h_mm` | *(empty — qualitative / moderate positive correlation with RH/rain/cloud in one study; no verified Maharashtra cutoff)* | [PMC9075644](https://pmc.ncbi.nlm.nih.gov/articles/PMC9075644/) | *"relation of humidity, rainfall and sky condition with jassid population is positive and moderate"* while temperature alone showed weaker significance in that trial. |
| **Cotton Whitefly** (*Bemisia tabaci*) | `air_temp_c` | `20–34` °C | [PMC11227808 (citing ICAR-CICR)](https://pmc.ncbi.nlm.nih.gov/articles/PMC11227808/) | *"The most favorable temperature for whitefly is between 20–34 °C (ICAR-CICR, unpublished data, 2016–2019)"*; cites literature developmental optimum `20–33 °C`. |
| **Cotton Whitefly** (*Bemisia tabaci*) | `air_humidity_pct` | *(empty — evening RH positively correlated / "hot and humid conditions are more conducive", no single % cutoff stated)* | [PMC11227808](https://pmc.ncbi.nlm.nih.gov/articles/PMC11227808/) | *"for rapid population build up of this insect, hot and humid conditions are more conducive"* and evening RH correlates positively with whitefly counts. |
| **Cotton Whitefly** (*Bemisia tabaci*) | `rain_24h_mm` | *(empty — heavy rainfall suppresses nymphs; no exact mm threshold stated)* | [PMC11227808](https://pmc.ncbi.nlm.nih.gov/articles/PMC11227808/) | *"Rainfall does have a negative impact on the population of pest but it always require higher intensity rainfall which helps in dislodgement of the whitefly nymphs"*. |
| **Cotton Whitefly** (*Bemisia tabaci*) | `crop_stage` (Days After Sowing) | `35–110` DAS | [ICAR-CICR Tech Bulletin 11](https://cicr.org.in/wp-content/uploads/2026/04/TC_BL_11.pdf) | Table 3 (ETL `8-10 adults or 20 nymphs/leaf`): **`35-110` days**; Central Zone peak occurrence: **`Sep.-Oct.`** |
| **Cotton Thrips** (*Thrips tabaci*) | `crop_stage` (Days After Sowing) | `1–30` DAS | [ICAR-CICR Tech Bulletin 11](https://cicr.org.in/wp-content/uploads/2026/04/TC_BL_11.pdf) | Table 3 (ETL `10 thrips/leaf or 15-20% infested plant`): **`1-30` days**; Central Zone peak occurrence: **`Sep.-Oct.`** |
| **Spotted & Spiny Bollworms** (*Earias vittella*, *E. insulana*) | `crop_stage` (Days After Sowing) | `35–110` DAS | [ICAR-CICR Tech Bulletin 11](https://cicr.org.in/wp-content/uploads/2026/04/TC_BL_11.pdf) ; [TNAU Agritech Cotton](https://agritech.tnau.ac.in/crop_protection/crop_prot_crop_insectpest%20_cotton.html) | CICR Table 3 (ETL `>=10% attacked shoots/reproductive parts`): **`35-110` days**; Central Zone peak: **`Sep.-Jan.`** TNAU notes drying of terminal shoots during pre-flowering stage and shedding of squares/young bolls. |
| **American Bollworm** (*Helicoverpa armigera*) | `crop_stage` (Days After Sowing) | `65–110` DAS | [ICAR-CICR Tech Bulletin 11](https://cicr.org.in/wp-content/uploads/2026/04/TC_BL_11.pdf) | CICR Table 3 (ETL `1 egg or 1 larva/plant or 5-10% damaged fruiting structures`): **`65-110` days**; Central Zone peak occurrence: **`Aug.-Oct.`** *(Numeric temp/RH/rain bounds left empty until verified from CICR/MPKV weather regression tables.)* |
| **Pink Bollworm** (*Pectinophora gossypiella*) | `crop_stage` (Days After Sowing) | `65–110` DAS | [ICAR-CICR Tech Bulletin 11](https://cicr.org.in/wp-content/uploads/2026/04/TC_BL_11.pdf) ; [TNAU Agritech Cotton](https://agritech.tnau.ac.in/crop_protection/crop_prot_crop_insectpest%20_cotton.html) | CICR Table 3 (ETL `>=10% attacked bolls`): **`65-110` days**; Central Zone peak occurrence: **`Oct.-Nov.`** TNAU notes *"Rosetted flowers"* and larvae feeding inside seed kernels. *(Numeric temp/RH/rain bounds left empty until verified from CICR bollworm literature.)* |

---

## 2. Design Proposal (Architecture Only — Awaiting Approval)

### A. Firestore Collection & Research CSV Workflow
1. **New Firestore Collection `pest_rules`** (mirroring `disease_rules`, never mixed into disease risk scores):
   - Document ID: `<crop>__<pest_id>` (e.g. `onion__thrips_tabaci`, `cotton__pink_bollworm`, `cotton__whitefly`, `cotton__jassids`, `cotton__american_bollworm`).
   - Top-level fields: `ruleId`, `crop`, `pestId`, `pestName`, `verified` (`bool`, rule-level verified flag), `source`, `parameters[]`, `preventiveActions` (`en/mr/hi` localized scouting/cultural advice + `source` + `verified`).
   - **Per-parameter verification**: every object inside `parameters[]` carries `key`, `label`, `paramType`, `unit`, `minValue`, `maxValue`, `favourableValues`, `weight`, `source`, and **`verified` (`bool`)**. Only parameters whose `source` and numeric/categorical range were reviewed by the team get `verified: true`; unverified or empty parameters stay excluded/flagged.
2. **Research CSVs + Validation/Import Scripts**:
   - `docs/PEST_RULES_TO_RESEARCH.csv`: columns `rule_id,crop,pest_id,pest_name,param_key,param_label,param_type,unit,min_value,max_value,favourable_values,weight,source,verified`.
   - Validation script rejects weights without bounds, invalid ranges (`min > max`), or `verified=true` with blank `source`. Preserves existing verified entries cleanly.

### B. Reusing `RiskFusionEngine` Without Mixing Pest & Disease Scores
- Pass `pest_rules` rules through the existing pure-Python [`RiskFusionEngine`](file:///Users/harshwardhantushardangat/Documents/EDI%20FINAL/backend/app/engine/risk_engine.py) (`DiseaseRule` / an identical parameter-evaluation schema), keeping weights, 50% `insufficient_data` guard, and excluded missing values intact.
- Add derived meteorological/agronomic keys to `FarmReadings` cleanly if needed later (e.g., `crop_age_days` computed from `farm.sowingDate`, and `dry_spell_days` / `rain_7d_mm` from trailing Open-Meteo history).
- Classify unrounded pest pressure score into:
  - `low`: `< 40.0`
  - `medium`: `40.0 <= score < 70.0`
  - `high`: `>= 70.0`
  - `insufficient_data`: available configured weight `< 50%` of total configured weight.

### C. Safe UI Wording, Demo Banner, and Verified-Only 24h Alerts
- **UI wording (EN / MR / HI)**: never claim pest presence. Always phrase as **"Favourable weather/stage conditions for &lt;Pest&gt; pressure"** (`LOW / MEDIUM / HIGH / Insufficient Data`), alongside *"Demo data, not farming advice"* whenever `rule.verified == false` (or any evaluated parameter has `verified == false`).
- **Scouting advice**: link scouting thresholds (e.g., CICR pheromone traps / ETL counts) as IPM check-in steps rather than blanket pesticide prescriptions.
- **Alerts & FCM push**:
  - Trigger High pest-pressure alerts and FCM push notifications **only** when `rule.verified == true` AND all contributing parameters used in that rule carry `verified == true`.
  - Reuse the exact 24-hour per-(`farmId`, `pestId`) cooldown in `alert_service` so farmers never receive duplicate pest-pressure pushes within 24 hours.

---

> [!CAUTION]
> **STOPPED HERE FOR PART 5 (Stage 1 Only).**
> Waiting for your approval of this research table and design proposal before creating `docs/PEST_RULES_TO_RESEARCH.csv`, `pest_rules` schema/Firestore seed, or any pest-pressure backend/UI code.
