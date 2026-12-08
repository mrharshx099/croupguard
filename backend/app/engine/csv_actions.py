"""Pure Python CSV validation and non-destructive JSON merge for preventive actions."""

import csv
import json
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from app.engine.csv_rules import ALLOWED_CROPS, _parse_bool


REQUIRED_ACTION_COLUMNS = (
    "crop",
    "disease_id",
    "disease_name_en",
    "action_order",
    "action_en",
    "action_mr",
    "action_hi",
    "source",
    "verified",
    "notes",
)


@dataclass(frozen=True)
class ActionsCsvResult:
    """Validation and merge summary for preventive actions CSV."""

    errors: tuple[str, ...]
    actions_by_rule_id: dict[str, list[dict[str, Any]]]
    total_rows: int
    configured_rows: int
    verified_rows: int

    @property
    def is_valid(self) -> bool:
        return len(self.errors) == 0


def validate_actions_csv(csv_path: str | Path) -> ActionsCsvResult:
    """Validate PREVENTIVE_ACTIONS_TO_RESEARCH.csv without inventing advice."""
    path = Path(csv_path)
    errors: list[str] = []

    with path.open("r", encoding="utf-8", newline="") as handle:
        reader = csv.DictReader(handle)
        fieldnames = reader.fieldnames or []
        missing_cols = [col for col in REQUIRED_ACTION_COLUMNS if col not in fieldnames]
        if missing_cols:
            return ActionsCsvResult(
                errors=(f"Missing required CSV columns: {', '.join(missing_cols)}",),
                actions_by_rule_id={},
                total_rows=0,
                configured_rows=0,
                verified_rows=0,
            )

        actions_by_rule: dict[str, list[dict[str, Any]]] = {}
        seen_orders: set[tuple[str, int]] = set()
        total_rows = 0
        configured_rows = 0
        verified_rows = 0

        for idx, row in enumerate(reader, start=2):
            total_rows += 1
            crop = (row.get("crop") or "").strip().lower()
            disease_id = (row.get("disease_id") or "").strip().lower()
            raw_order = (row.get("action_order") or "").strip()
            action_en = (row.get("action_en") or "").strip()
            action_mr = (row.get("action_mr") or "").strip()
            action_hi = (row.get("action_hi") or "").strip()
            source = (row.get("source") or "").strip()

            if crop not in ALLOWED_CROPS:
                errors.append(f"Row {idx}: invalid crop '{crop}'.")
            if not disease_id:
                errors.append(f"Row {idx}: disease_id is required.")

            try:
                order_num = int(raw_order)
                if order_num < 1:
                    raise ValueError
            except ValueError:
                errors.append(
                    f"Row {idx}: action_order must be a positive integer, got '{raw_order}'."
                )
                order_num = -1

            rule_id = f"{crop}__{disease_id}"
            if order_num >= 1:
                dedupe = (rule_id, order_num)
                if dedupe in seen_orders:
                    errors.append(
                        f"Row {idx}: duplicate action_order {order_num} for {rule_id}."
                    )
                seen_orders.add(dedupe)

            verified = _parse_bool(row.get("verified") or "", idx, errors)
            has_any_text = bool(action_en or action_mr or action_hi)

            if not has_any_text:
                if verified:
                    errors.append(
                        f"Row {idx}: verified=true requires action_en, action_mr, action_hi, and source."
                    )
                actions_by_rule.setdefault(rule_id, [])
                continue

            if not action_en:
                errors.append(
                    f"Row {idx}: action_en is required when an action is filled."
                )

            if verified:
                if not (action_en and action_mr and action_hi):
                    errors.append(
                        f"Row {idx}: verified=true requires all three languages (action_en, action_mr, action_hi)."
                    )
                if not source:
                    errors.append(
                        f"Row {idx}: verified=true requires a non-empty 'source' citation."
                    )

            configured_rows += 1
            if verified:
                verified_rows += 1

            actions_by_rule.setdefault(rule_id, []).append(
                {
                    "order": order_num,
                    "en": action_en,
                    "mr": action_mr,
                    "hi": action_hi,
                    "source": source,
                    "verified": verified,
                }
            )

        for rule_id, items in actions_by_rule.items():
            items.sort(key=lambda item: item["order"])

        return ActionsCsvResult(
            errors=tuple(errors),
            actions_by_rule_id=actions_by_rule,
            total_rows=total_rows,
            configured_rows=configured_rows,
            verified_rows=verified_rows,
        )


def merge_actions_csv_into_json(
    csv_path: str | Path,
    json_path: str | Path,
) -> ActionsCsvResult:
    """Merge validated preventiveActions into existing rules JSON without touching parameters."""
    result = validate_actions_csv(csv_path)
    if not result.is_valid:
        return result

    target = Path(json_path)
    if not target.is_file():
        return ActionsCsvResult(
            errors=(f"Target rules JSON file does not exist: {target}",),
            actions_by_rule_id=result.actions_by_rule_id,
            total_rows=result.total_rows,
            configured_rows=result.configured_rows,
            verified_rows=result.verified_rows,
        )

    data = json.loads(target.read_text(encoding="utf-8"))
    rules_list = data.get("rules", [])
    known_rule_ids = {item["ruleId"] for item in rules_list}

    unknown = [
        rid for rid in result.actions_by_rule_id if rid not in known_rule_ids
    ]
    if unknown:
        return ActionsCsvResult(
            errors=(f"Unknown disease ruleId(s) in CSV: {', '.join(sorted(unknown))}",),
            actions_by_rule_id=result.actions_by_rule_id,
            total_rows=result.total_rows,
            configured_rows=result.configured_rows,
            verified_rows=result.verified_rows,
        )

    for rule_obj in rules_list:
        rid = rule_obj["ruleId"]
        if rid in result.actions_by_rule_id:
            rule_obj["preventiveActions"] = result.actions_by_rule_id[rid]

    target.write_text(
        json.dumps(data, indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8",
    )
    return result
