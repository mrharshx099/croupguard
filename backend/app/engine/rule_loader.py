"""Pure Python loader that converts rule JSON files into DiseaseRule objects."""

import json
from pathlib import Path
from typing import Any

from app.engine.risk_engine import DiseaseRule, ParameterRule


def parse_disease_rule(raw: dict[str, Any]) -> DiseaseRule:
    """Convert a raw JSON rule dict into an immutable DiseaseRule."""
    names = raw.get("names") or {}
    disease_name = (
        names.get("en")
        if isinstance(names, dict)
        else raw.get("diseaseName")
    ) or raw["diseaseId"]

    params: list[ParameterRule] = []
    for p in raw.get("parameters", []):
        label_raw = p.get("label")
        if isinstance(label_raw, dict):
            label = label_raw.get("en") or p["key"]
        else:
            label = str(label_raw or p["key"])

        fav = p.get("favourableValues") or []
        params.append(
            ParameterRule(
                key=p["key"],
                label=label,
                param_type=p["type"],
                unit=p.get("unit") or "",
                min_value=p.get("min"),
                max_value=p.get("max"),
                favourable_values=tuple(str(v) for v in fav),
                weight=p.get("weight"),
                source=p.get("source") or "",
                verified=bool(p.get("verified", False)),
            )
        )

    actions_raw = raw.get("preventiveActions") or []
    actions: list[str] = []
    for item in actions_raw:
        if isinstance(item, dict):
            text = item.get("en") or ""
            if text:
                actions.append(text)
        elif isinstance(item, str) and item:
            actions.append(item)

    return DiseaseRule(
        rule_id=raw["ruleId"],
        crop=raw["crop"],
        disease_id=raw["diseaseId"],
        disease_name=disease_name,
        verified=bool(raw.get("verified", False)),
        source=raw.get("source") or "",
        parameters=tuple(params),
        preventive_actions=tuple(actions),
    )


def load_rules_from_json(json_path: str | Path) -> list[DiseaseRule]:
    """Load all disease rules from a JSON seed/rules file."""
    data = json.loads(Path(json_path).read_text(encoding="utf-8"))
    rules_list = data.get("rules", data) if isinstance(data, dict) else data
    return [parse_disease_rule(item) for item in rules_list]
