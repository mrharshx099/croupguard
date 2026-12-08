"""Pure Python Risk Fusion Engine for CropGuard.

Design principles (viva-friendly and strictly modular):
- Zero imports from FastAPI, Firebase, Pydantic, or HTTP libraries.
- Compares live farm readings against disease-specific parameter rules.
- Score = (matched_weight / available_weight) * 100.
- Unrounded score classification:
    * score < 40.0  -> "low"
    * 40.0 <= score < 70.0 -> "medium"
    * score >= 70.0 -> "high"
- Missing inputs are excluded from available_weight (never treated as safe).
- If total configured weight is 0 or available_weight < 50% of total configured
  weight, the engine returns level = "insufficient_data" and score = None.
- Parameters with no configured range/values or no weight are NOT counted as
  matched, unmatched, or missing; they are listed under `not_configured`.
"""

from dataclasses import dataclass, field
from typing import Any, Literal, Mapping, Optional, Sequence


ParameterType = Literal["numeric", "categorical"]
RiskLevel = Literal["low", "medium", "high", "insufficient_data"]


@dataclass(frozen=True)
class EngineThresholds:
    """Configurable risk classification thresholds."""

    medium_min: float = 40.0
    high_min: float = 70.0
    min_available_weight_ratio: float = 0.5


@dataclass(frozen=True)
class ParameterRule:
    """Single environmental, soil, pest, stage, or image rule for a disease."""

    key: str
    label: str
    param_type: ParameterType
    unit: str = ""
    min_value: Optional[float] = None
    max_value: Optional[float] = None
    favourable_values: tuple[str, ...] = ()
    weight: Optional[float] = None
    source: str = ""
    verified: bool = False

    def is_configured(self) -> bool:
        """Return True only when both weight and favourable criteria exist."""
        if self.weight is None or self.weight <= 0:
            return False
        if self.param_type == "numeric":
            return self.min_value is not None or self.max_value is not None
        return len(self.favourable_values) > 0

    def expected_description(self) -> str:
        """Human-readable summary of the favourable range or values."""
        unit_suffix = "" if not self.unit or self.unit.lower() == "ph" else f" {self.unit}"
        if self.param_type == "numeric":
            if self.min_value is not None and self.max_value is not None:
                return f"{self.min_value} to {self.max_value}{unit_suffix}"
            if self.min_value is not None:
                return f">= {self.min_value}{unit_suffix}"
            if self.max_value is not None:
                return f"<= {self.max_value}{unit_suffix}"
            return "not configured"
        if self.favourable_values:
            return ", ".join(self.favourable_values)
        return "not configured"


@dataclass(frozen=True)
class DiseaseRule:
    """Full rule definition for one crop disease."""

    rule_id: str
    crop: str
    disease_id: str
    disease_name: str
    verified: bool
    source: str
    parameters: tuple[ParameterRule, ...]
    preventive_actions: tuple[str, ...] = ()


@dataclass(frozen=True)
class FarmReadings:
    """Normalized live and manual readings passed into the Risk Fusion Engine."""

    values: Mapping[str, Any] = field(default_factory=dict)

    def get(self, key: str) -> Any:
        return self.values.get(key)


@dataclass(frozen=True)
class ParameterEvaluation:
    """Explainable outcome for a single parameter."""

    key: str
    label: str
    status: Literal["matched", "unmatched", "missing", "not_configured"]
    actual_value: Any
    unit: str
    weight: Optional[float]
    expected: str
    reason: str
    param_type: ParameterType = "numeric"
    min_value: Optional[float] = None
    max_value: Optional[float] = None
    favourable_values: tuple[str, ...] = ()


@dataclass(frozen=True)
class DiseaseRiskResult:
    """Explainable risk prediction for one disease."""

    rule_id: str
    crop: str
    disease_id: str
    disease_name: str
    score: Optional[float]
    raw_score: Optional[float]
    level: RiskLevel
    data_completeness_pct: float
    available_weight: float
    total_configured_weight: float
    matched_weight: float
    verified_rule: bool
    source: str
    summary_reason: str
    matched: tuple[ParameterEvaluation, ...]
    unmatched: tuple[ParameterEvaluation, ...]
    missing: tuple[ParameterEvaluation, ...]
    not_configured: tuple[ParameterEvaluation, ...]
    preventive_actions: tuple[str, ...]


class RiskFusionEngine:
    """Pure Python rule evaluator producing explainable disease risk scores."""

    def __init__(self, thresholds: Optional[EngineThresholds] = None) -> None:
        self.thresholds = thresholds or EngineThresholds()

    def evaluate_disease(
        self,
        rule: DiseaseRule,
        readings: FarmReadings,
    ) -> DiseaseRiskResult:
        """Evaluate one disease rule against current farm readings."""
        matched: list[ParameterEvaluation] = []
        unmatched: list[ParameterEvaluation] = []
        missing: list[ParameterEvaluation] = []
        not_configured: list[ParameterEvaluation] = []

        total_configured_weight = 0.0
        available_weight = 0.0
        matched_weight = 0.0
        has_unverified_param = not rule.verified

        for param in rule.parameters:
            if not param.is_configured():
                not_configured.append(
                    ParameterEvaluation(
                        key=param.key,
                        label=param.label,
                        status="not_configured",
                        actual_value=readings.get(param.key),
                        unit=param.unit,
                        weight=param.weight,
                        expected="not configured",
                        reason=(
                            f"{param.label} rule is not configured yet "
                            "(favourable range or weight missing)."
                        ),
                        param_type=param.param_type,
                        min_value=param.min_value,
                        max_value=param.max_value,
                        favourable_values=param.favourable_values,
                    )
                )
                continue

            # Rule is configured: weight is guaranteed > 0
            weight = float(param.weight)  # type: ignore[arg-type]
            total_configured_weight += weight
            if not param.verified:
                has_unverified_param = True

            actual = readings.get(param.key)
            if self._is_missing(actual):
                missing.append(
                    ParameterEvaluation(
                        key=param.key,
                        label=param.label,
                        status="missing",
                        actual_value=None,
                        unit=param.unit,
                        weight=weight,
                        expected=param.expected_description(),
                        reason=(
                            f"{param.label} reading is missing, so it was "
                            "excluded rather than treated as safe."
                        ),
                        param_type=param.param_type,
                        min_value=param.min_value,
                        max_value=param.max_value,
                        favourable_values=param.favourable_values,
                    )
                )
                continue

            is_match, eval_reason = self._evaluate_parameter(param, actual)
            available_weight += weight
            if is_match:
                matched_weight += weight
                matched.append(
                    ParameterEvaluation(
                        key=param.key,
                        label=param.label,
                        status="matched",
                        actual_value=actual,
                        unit=param.unit,
                        weight=weight,
                        expected=param.expected_description(),
                        reason=eval_reason,
                        param_type=param.param_type,
                        min_value=param.min_value,
                        max_value=param.max_value,
                        favourable_values=param.favourable_values,
                    )
                )
            else:
                unmatched.append(
                    ParameterEvaluation(
                        key=param.key,
                        label=param.label,
                        status="unmatched",
                        actual_value=actual,
                        unit=param.unit,
                        weight=weight,
                        expected=param.expected_description(),
                        reason=eval_reason,
                        param_type=param.param_type,
                        min_value=param.min_value,
                        max_value=param.max_value,
                        favourable_values=param.favourable_values,
                    )
                )

        verified_rule = rule.verified and not has_unverified_param

        if total_configured_weight <= 0.0:
            return DiseaseRiskResult(
                rule_id=rule.rule_id,
                crop=rule.crop,
                disease_id=rule.disease_id,
                disease_name=rule.disease_name,
                score=None,
                raw_score=None,
                level="insufficient_data",
                data_completeness_pct=0.0,
                available_weight=0.0,
                total_configured_weight=0.0,
                matched_weight=0.0,
                verified_rule=verified_rule,
                source=rule.source,
                summary_reason=(
                    f"No configured rules exist for {rule.disease_name} yet."
                ),
                matched=tuple(matched),
                unmatched=tuple(unmatched),
                missing=tuple(missing),
                not_configured=tuple(not_configured),
                preventive_actions=rule.preventive_actions,
            )

        completeness_ratio = available_weight / total_configured_weight
        completeness_pct = round(completeness_ratio * 100.0, 2)

        # Insufficient data when available weight is strictly under 50% (configurable)
        if available_weight <= 0.0 or completeness_ratio < self.thresholds.min_available_weight_ratio:
            return DiseaseRiskResult(
                rule_id=rule.rule_id,
                crop=rule.crop,
                disease_id=rule.disease_id,
                disease_name=rule.disease_name,
                score=None,
                raw_score=None,
                level="insufficient_data",
                data_completeness_pct=completeness_pct,
                available_weight=round(available_weight, 4),
                total_configured_weight=round(total_configured_weight, 4),
                matched_weight=round(matched_weight, 4),
                verified_rule=verified_rule,
                source=rule.source,
                summary_reason=(
                    f"Not enough data for {rule.disease_name}: only "
                    f"{completeness_pct:.1f}% of total rule weight is available "
                    f"(minimum {self.thresholds.min_available_weight_ratio * 100:.0f}% required)."
                ),
                matched=tuple(matched),
                unmatched=tuple(unmatched),
                missing=tuple(missing),
                not_configured=tuple(not_configured),
                preventive_actions=rule.preventive_actions,
            )

        raw_score = (matched_weight / available_weight) * 100.0
        level = self._classify_unrounded_score(raw_score)
        rounded_score = round(raw_score, 2)

        return DiseaseRiskResult(
            rule_id=rule.rule_id,
            crop=rule.crop,
            disease_id=rule.disease_id,
            disease_name=rule.disease_name,
            score=rounded_score,
            raw_score=raw_score,
            level=level,
            data_completeness_pct=completeness_pct,
            available_weight=round(available_weight, 4),
            total_configured_weight=round(total_configured_weight, 4),
            matched_weight=round(matched_weight, 4),
            verified_rule=verified_rule,
            source=rule.source,
            summary_reason=(
                f"{rule.disease_name} risk is {level.upper()} ({rounded_score:.2f}/100) "
                f"based on {len(matched)} matched and {len(unmatched)} unmatched "
                f"parameters ({completeness_pct:.1f}% data completeness)."
            ),
            matched=tuple(matched),
            unmatched=tuple(unmatched),
            missing=tuple(missing),
            not_configured=tuple(not_configured),
            preventive_actions=rule.preventive_actions,
        )

    def evaluate_crop(
        self,
        rules: Sequence[DiseaseRule],
        readings: FarmReadings,
    ) -> list[DiseaseRiskResult]:
        """Evaluate all disease rules for a crop."""
        return [self.evaluate_disease(rule, readings) for rule in rules]

    def _classify_unrounded_score(self, raw_score: float) -> RiskLevel:
        """Classify risk using exact unrounded score comparison."""
        if raw_score < self.thresholds.medium_min:
            return "low"
        if raw_score < self.thresholds.high_min:
            return "medium"
        return "high"

    @staticmethod
    def _is_missing(value: Any) -> bool:
        if value is None:
            return True
        if isinstance(value, str) and not value.strip():
            return True
        return False

    @staticmethod
    def _evaluate_parameter(param: ParameterRule, actual: Any) -> tuple[bool, str]:
        unit_text = "" if not param.unit or param.unit.lower() == "ph" else f" {param.unit}"
        expected = param.expected_description()

        if param.param_type == "numeric":
            try:
                numeric_value = float(actual)
            except (TypeError, ValueError):
                return (
                    False,
                    f"{param.label} value '{actual}' is not numeric; expected {expected}.",
                )

            lower_ok = param.min_value is None or numeric_value >= param.min_value
            upper_ok = param.max_value is None or numeric_value <= param.max_value
            if lower_ok and upper_ok:
                return (
                    True,
                    f"{param.label} is {numeric_value}{unit_text}, within favourable range ({expected}).",
                )
            return (
                False,
                f"{param.label} is {numeric_value}{unit_text}, outside favourable range ({expected}).",
            )

        # Categorical matching (case-insensitive)
        normalized_actual = str(actual).strip().lower()
        allowed = {item.strip().lower() for item in param.favourable_values if item.strip()}
        if normalized_actual in allowed:
            return (
                True,
                f"{param.label} is '{actual}', matching favourable values ({expected}).",
            )
        return (
            False,
            f"{param.label} is '{actual}', not in favourable values ({expected}).",
        )
