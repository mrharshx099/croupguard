"""Pure Python CSV validation and JSON import for CropGuard disease rules."""

import csv
import json
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Optional


ALLOWED_CROPS = {"cotton", "onion", "turmeric", "groundnut"}
ALLOWED_PARAM_TYPES = {"numeric", "categorical"}
ALLOWED_PEST_LEVELS = {"none", "low", "high"}
ALLOWED_STAGES = {
    "pre_sowing",
    "establishment",
    "vegetative",
    "reproductive",
    "maturity",
}

REQUIRED_COLUMNS = (
    "crop",
    "disease_id",
    "disease_name_en",
    "disease_name_mr",
    "disease_name_hi",
    "parameter_key",
    "parameter_label_en",
    "parameter_type",
    "unit",
    "min",
    "max",
    "favourable_values",
    "weight",
    "source",
    "verified",
    "notes",
)


@dataclass(frozen=True)
class CsvValidationResult:
    """Validation and import summary."""

    errors: tuple[str, ...]
    rules_payload: dict[str, Any]
    total_rows: int
    configured_rows: int
    verified_rows: int

    @property
    def is_valid(self) -> bool:
        return len(self.errors) == 0


def validate_numeric_parameter_bounds(
    param_key: str,
    unit: str,
    min_val: Optional[float],
    max_val: Optional[float],
    label: str,
) -> list[str]:
    """Validate physical range bounds so unit mismatches (e.g. RH in rainfall) fail."""
    errs: list[str] = []
    if min_val is not None and max_val is not None and min_val > max_val:
        errs.append(f"{label}: min ({min_val}) cannot exceed max ({max_val}).")
    for bound_name, val in (("min", min_val), ("max", max_val)):
        if val is None:
            continue
        if unit == "%" and not (0.0 <= val <= 100.0):
            errs.append(f"{label}: percentage {bound_name} ({val}) must be between 0 and 100.")
        elif param_key in {"rain_24h_mm", "forecast_rain_mm"} and val < 0.0:
            errs.append(f"{label}: rainfall {bound_name} ({val}) cannot be negative.")
        elif param_key == "soil_ph" and not (0.0 <= val <= 14.0):
            errs.append(f"{label}: soil_ph {bound_name} ({val}) must be between 0 and 14.")
        elif param_key in {"soil_n", "soil_p", "soil_k"} and val < 0.0:
            errs.append(f"{label}: NPK {bound_name} ({val}) cannot be negative.")
    return errs


def validate_rule_document(rule_doc: dict[str, Any]) -> list[str]:
    """Validate a serialized disease rule dict (used by seed & admin API)."""
    errors: list[str] = []
    rule_id = str(rule_doc.get("ruleId") or "<unknown>")
    for param in rule_doc.get("parameters") or []:
        key = str(param.get("key") or "")
        ptype = str(param.get("type") or "").lower()
        unit = str(param.get("unit") or "")
        min_v = param.get("min")
        max_v = param.get("max")
        fav = param.get("favourableValues") or []
        weight = param.get("weight")
        has_criteria = (min_v is not None or max_v is not None) if ptype == "numeric" else bool(fav)
        has_weight = weight is not None
        if has_weight and float(weight) <= 0:
            errors.append(f"{rule_id}/{key}: weight must be > 0 when provided.")
        if has_criteria != has_weight:
            errors.append(
                f"{rule_id}/{key}: partial configuration — provide both criteria and positive weight, or leave both empty."
            )
        if ptype == "numeric":
            errors.extend(
                validate_numeric_parameter_bounds(
                    key,
                    unit,
                    float(min_v) if min_v is not None else None,
                    float(max_v) if max_v is not None else None,
                    f"{rule_id}/{key}",
                )
            )
    return errors


def _parse_optional_float(raw: str, field_name: str, row_num: int, errors: list[str]) -> Optional[float]:
    text = raw.strip()
    if not text:
        return None
    try:
        return float(text)
    except ValueError:
        errors.append(f"Row {row_num}: '{field_name}' must be a number, got '{raw}'.")
        return None


def _parse_bool(raw: str, row_num: int, errors: list[str]) -> bool:
    text = raw.strip().lower()
    if text == "":
        return False
    if text in {"true", "1", "yes"}:
        return True
    if text in {"false", "0", "no"}:
        return False
    errors.append(f"Row {row_num}: 'verified' must be true/false or empty, got '{raw}'.")
    return False


def validate_and_build_rules_from_csv(csv_path: str | Path) -> CsvValidationResult:
    """Validate a RULES_TO_RESEARCH.csv file and convert it to rules JSON structure."""
    path = Path(csv_path)
    errors: list[str] = []

    with path.open("r", encoding="utf-8", newline="") as handle:
        reader = csv.DictReader(handle)
        fieldnames = reader.fieldnames or []
        missing_cols = [col for col in REQUIRED_COLUMNS if col not in fieldnames]
        if missing_cols:
            return CsvValidationResult(
                errors=(f"Missing required CSV columns: {', '.join(missing_cols)}",),
                rules_payload={"rules": []},
                total_rows=0,
                configured_rows=0,
                verified_rows=0,
            )

        diseases: dict[str, dict[str, Any]] = {}
        seen_keys: set[tuple[str, str, str]] = set()
        total_rows = 0
        configured_rows = 0
        verified_rows = 0

        for idx, row in enumerate(reader, start=2):
            total_rows += 1
            crop = (row.get("crop") or "").strip().lower()
            disease_id = (row.get("disease_id") or "").strip().lower()
            disease_name_en = (row.get("disease_name_en") or "").strip()
            disease_name_mr = (row.get("disease_name_mr") or "").strip()
            disease_name_hi = (row.get("disease_name_hi") or "").strip()
            param_key = (row.get("parameter_key") or "").strip()
            param_label_en = (row.get("parameter_label_en") or "").strip()
            param_type = (row.get("parameter_type") or "").strip().lower()
            unit = (row.get("unit") or "").strip()
            source = (row.get("source") or "").strip()

            if crop not in ALLOWED_CROPS:
                errors.append(f"Row {idx}: invalid crop '{crop}'.")
            if not disease_id or not disease_name_en:
                errors.append(f"Row {idx}: disease_id and disease_name_en are required.")
            if not param_key or not param_label_en:
                errors.append(f"Row {idx}: parameter_key and parameter_label_en are required.")
            if param_type not in ALLOWED_PARAM_TYPES:
                errors.append(f"Row {idx}: parameter_type must be 'numeric' or 'categorical', got '{param_type}'.")

            dedupe_key = (crop, disease_id, param_key)
            if dedupe_key in seen_keys:
                errors.append(f"Row {idx}: duplicate parameter '{param_key}' for {crop}/{disease_id}.")
            seen_keys.add(dedupe_key)

            row_errors_before = len(errors)
            min_val = _parse_optional_float(row.get("min") or "", "min", idx, errors)
            max_val = _parse_optional_float(row.get("max") or "", "max", idx, errors)
            weight_val = _parse_optional_float(row.get("weight") or "", "weight", idx, errors)
            verified = _parse_bool(row.get("verified") or "", idx, errors)

            raw_fav = (row.get("favourable_values") or "").strip()
            fav_values = [item.strip().lower() for item in raw_fav.split("|") if item.strip()] if raw_fav else []

            if weight_val is not None and weight_val <= 0:
                errors.append(f"Row {idx}: 'weight' must be > 0 when provided.")

            if param_type == "numeric":
                if fav_values:
                    errors.append(f"Row {idx}: numeric parameter cannot have 'favourable_values'.")
                errors.extend(
                    validate_numeric_parameter_bounds(
                        param_key,
                        unit,
                        min_val,
                        max_val,
                        f"Row {idx} ({param_key})",
                    )
                )
                has_criteria = min_val is not None or max_val is not None
            elif param_type == "categorical":
                if min_val is not None or max_val is not None:
                    errors.append(f"Row {idx}: categorical parameter cannot have numeric 'min' or 'max'.")
                if param_key.startswith("pest_"):
                    invalid_pests = [v for v in fav_values if v not in ALLOWED_PEST_LEVELS]
                    if invalid_pests:
                        errors.append(
                            f"Row {idx}: invalid pest levels {invalid_pests}; allowed: {sorted(ALLOWED_PEST_LEVELS)}."
                        )
                elif param_key == "crop_stage":
                    invalid_stages = [v for v in fav_values if v not in ALLOWED_STAGES]
                    if invalid_stages:
                        errors.append(
                            f"Row {idx}: invalid crop_stage values {invalid_stages}; allowed: {sorted(ALLOWED_STAGES)}."
                        )
                has_criteria = len(fav_values) > 0
            else:
                has_criteria = False

            has_weight = weight_val is not None
            if has_criteria != has_weight:
                errors.append(
                    f"Row {idx}: partial configuration for '{param_key}' — "
                    "provide both favourable criteria (min/max or favourable_values) and positive weight, or leave both empty."
                )

            if verified:
                if not source:
                    errors.append(f"Row {idx}: verified=true requires a non-empty 'source' citation.")
                if not (has_criteria and has_weight):
                    errors.append(f"Row {idx}: verified=true requires configured range/values and weight.")

            if len(errors) == row_errors_before and has_criteria and has_weight:
                configured_rows += 1
            if verified:
                verified_rows += 1

            rule_id = f"{crop}__{disease_id}"
            if rule_id not in diseases:
                diseases[rule_id] = {
                    "ruleId": rule_id,
                    "crop": crop,
                    "diseaseId": disease_id,
                    "names": {
                        "en": disease_name_en,
                        "mr": disease_name_mr,
                        "hi": disease_name_hi,
                    },
                    "verified": False,
                    "source": "",
                    "parameters": [],
                    "preventiveActions": [],
                }

            diseases[rule_id]["parameters"].append(
                {
                    "key": param_key,
                    "label": {"en": param_label_en},
                    "type": param_type,
                    "unit": unit,
                    "min": min_val,
                    "max": max_val,
                    "favourableValues": fav_values,
                    "weight": weight_val,
                    "source": source,
                    "verified": verified,
                }
            )

        # Compute disease-level verified flag & combined unique sources
        for disease in diseases.values():
            configured_params = [
                p for p in disease["parameters"]
                if p["weight"] is not None and (p["min"] is not None or p["max"] is not None or p["favourableValues"])
            ]
            sources = sorted({p["source"] for p in configured_params if p["source"]})
            disease["source"] = "; ".join(sources)
            disease["verified"] = bool(configured_params) and all(p["verified"] for p in configured_params)

        return CsvValidationResult(
            errors=tuple(errors),
            rules_payload={"rules": list(diseases.values())},
            total_rows=total_rows,
            configured_rows=configured_rows,
            verified_rows=verified_rows,
        )


def import_csv_to_json(csv_path: str | Path, json_path: str | Path) -> CsvValidationResult:
    """Validate CSV and write JSON rules file only if validation succeeds.

    Preserves existing `preventiveActions` on matching `ruleId`s if `json_path`
    already exists, so re-importing rules never overwrites preventive actions.
    """
    result = validate_and_build_rules_from_csv(csv_path)
    if result.is_valid:
        out_path = Path(json_path)
        existing_actions: dict[str, list[Any]] = {}
        if out_path.is_file():
            try:
                existing_data = json.loads(out_path.read_text(encoding="utf-8"))
                for item in existing_data.get("rules", []):
                    rid = item.get("ruleId")
                    if rid and item.get("preventiveActions"):
                        existing_actions[rid] = item["preventiveActions"]
            except json.JSONDecodeError:
                pass

        for rule_obj in result.rules_payload["rules"]:
            rid = rule_obj["ruleId"]
            if rid in existing_actions:
                rule_obj["preventiveActions"] = existing_actions[rid]

        out_path.parent.mkdir(parents=True, exist_ok=True)
        out_path.write_text(
            json.dumps(result.rules_payload, indent=2, ensure_ascii=False) + "\n",
            encoding="utf-8",
        )
    return result
