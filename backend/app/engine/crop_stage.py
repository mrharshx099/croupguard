"""Crop growth stage helper and pest input merging (pure Python)."""

from datetime import date
from typing import Mapping, Optional


# General growth-stage day brackets (days after sowing).
# Used only to classify current stage when sowing_date is supplied.
DEFAULT_STAGE_BRACKETS: tuple[tuple[int, str], ...] = (
    (20, "establishment"),
    (60, "vegetative"),
    (105, "reproductive"),
    (9999, "maturity"),
)

# Crop-specific pests tracked in Maharashtra farmer reports.
CROP_PESTS: dict[str, tuple[str, ...]] = {
    "cotton": ("pest_whitefly", "pest_bollworm", "pest_jassid", "pest_thrips"),
    "onion": ("pest_thrips", "pest_caterpillar"),
    "turmeric": ("pest_rhizome_fly", "pest_shoot_borer", "pest_thrips"),
    "groundnut": ("pest_aphid", "pest_thrips", "pest_leaf_miner"),
}


def compute_crop_stage(
    sowing_date: Optional[date],
    reference_date: Optional[date] = None,
) -> Optional[str]:
    """Compute a simple crop stage string from sowing_date and reference_date."""
    if sowing_date is None:
        return None
    today = reference_date or date.today()
    days = (today - sowing_date).days
    if days < 0:
        return "pre_sowing"
    for max_days, stage_name in DEFAULT_STAGE_BRACKETS:
        if days <= max_days:
            return stage_name
    return "maturity"


def merge_pest_observations(
    farmer_reports: Mapping[str, str],
    seasonal_defaults: Optional[Mapping[str, str]] = None,
) -> dict[str, str]:
    """Combine seasonal pest defaults with explicit farmer observations.

    Farmer observations always override seasonal defaults for the same pest key.
    Values are normalized to lowercase strings ('none', 'low', 'high').
    """
    merged: dict[str, str] = {}
    if seasonal_defaults:
        for key, value in seasonal_defaults.items():
            if value:
                merged[key] = value.strip().lower()
    for key, value in farmer_reports.items():
        if value:
            merged[key] = value.strip().lower()
    return merged
