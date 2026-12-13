"""Chotanagpur catena: Tanr, Baid, Don, with regional onboarding names."""

from __future__ import annotations

import math

SOILS = {
    "upland": {
        "jharkhand_name": "Tanr",
        "position": "Upland",
        "sand_pct": 73.4,
        "clay_pct": 11.3,
        "pawc_pct": 8.02,
        "mean_ph": 5.20,
        "drainage": "fast",
        "texture_note": "sandy, fast drainage",
    },
    "midland": {
        "jharkhand_name": "Baid",
        "position": "Midland",
        "sand_pct": 65.8,
        "clay_pct": 15.8,
        "pawc_pct": 9.34,
        "mean_ph": 5.28,
        "drainage": "bunded loamy",
        "texture_note": "bunded loamy",
    },
    "lowland": {
        "jharkhand_name": "Don",
        "position": "Lowland",
        "sand_pct": 56.5,
        "clay_pct": 20.5,
        "pawc_pct": 10.89,
        "mean_ph": 6.45,
        "drainage": "clayey moisture-retentive",
        "texture_note": "clayey, moisture-retentive",
    },
}

REGIONAL_LABELS = {
    "jharkhand": {"upland": "Tanr", "midland": "Baid", "lowland": "Don"},
    "bihar": {"upland": "Bhangar", "midland": "Bhangar", "lowland": "Khadar"},
    "uttar_pradesh": {"upland": "Bhangar", "midland": "Bhangar", "lowland": "Khadar"},
    "maharashtra": {
        "upland": "Shallow red",
        "midland": "Medium black",
        "lowland": "Deep black Regur",
    },
    "punjab": {"upland": "Upland", "midland": "Medium land", "lowland": "Floodplain"},
}

JHARKHAND_ALIAS = {
    "tanr": "upland",
    "upland": "upland",
    "baid": "midland",
    "midland": "midland",
    "don": "lowland",
    "lowland": "lowland",
}


def topographic_wetness_index(specific_catchment_m: float, slope_degrees: float) -> float:
    """TWI = ln(a / tan(beta)), with beta in radians and a floor so flat cells stay finite."""
    if specific_catchment_m <= 0:
        raise ValueError("specific catchment a must be positive")
    beta = math.radians(max(slope_degrees, 0.05))
    return math.log(specific_catchment_m / math.tan(beta))


def class_from_twi(twi: float) -> str:
    if twi < 8.5:
        return "upland"
    if twi < 12.5:
        return "midland"
    return "lowland"


def classify_toposequence(
    specific_catchment_m: float | None = None,
    slope_degrees: float | None = None,
    land_class: str | None = None,
    region: str = "jharkhand",
) -> dict:
    region_key = region.strip().lower().replace(" ", "_")
    labels = REGIONAL_LABELS.get(region_key, REGIONAL_LABELS["jharkhand"])
    twi = None
    if land_class:
        tier = JHARKHAND_ALIAS.get(land_class.strip().lower())
        if tier is None:
            raise ValueError(f"unknown land class: {land_class}")
    else:
        if specific_catchment_m is None or slope_degrees is None:
            raise ValueError("provide land_class or both catchment and slope")
        twi = topographic_wetness_index(specific_catchment_m, slope_degrees)
        tier = class_from_twi(twi)
    soil = SOILS[tier]
    return {
        "region": region_key,
        "tier": tier,
        "local_name": labels[tier],
        "jharkhand_name": soil["jharkhand_name"],
        "position": soil["position"],
        "sand_pct": soil["sand_pct"],
        "clay_pct": soil["clay_pct"],
        "pawc_pct": soil["pawc_pct"],
        "mean_ph": soil["mean_ph"],
        "drainage": soil["drainage"],
        "texture_note": soil["texture_note"],
        "twi": None if twi is None else round(twi, 3),
        "catena": [
            {
                "tier": key,
                "local_name": labels[key],
                **{k: v for k, v in row.items() if k != "jharkhand_name"},
                "jharkhand_name": row["jharkhand_name"],
            }
            for key, row in SOILS.items()
        ],
        "runoff_fraction": {"upland": 0.40, "midland": 0.20, "lowland": 0.05}[tier],
    }
