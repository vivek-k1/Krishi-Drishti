"""Statutory land units. Dismil and kattha/laggi never share a silent default."""

from __future__ import annotations

from decimal import Decimal

D = Decimal

HA_PER_ACRE = D("0.40468564224")
SQFT_PER_ACRE = D("43560")
DISMIL_SQFT = D("435.6")  # 0.01 acre

# Customary kattha. The same word is not the same area.
KATTHA_SQFT = {
    "4-haath": D("720"),  # urban Ranchi
    "5.5-haath": D("1361.25"),  # Patna / Bihar
    "6-haath": D("1620"),  # rural Jharkhand
}

LAGGI_REGION = {
    "4-haath": "Urban Ranchi",
    "5.5-haath": "Patna / Bihar",
    "6-haath": "Rural Jharkhand",
}


def _q(value: Decimal, places: str = "0.0001") -> float:
    return float(value.quantize(D(places)))


def to_hectares(value: float | Decimal, unit: str, laggi: str | None = None) -> Decimal:
    qty = D(str(value))
    key = unit.strip().lower()
    if key in {"ha", "hectare", "hectares"}:
        return qty
    if key in {"acre", "acres"}:
        return qty * HA_PER_ACRE
    if key in {"dismil", "dismils"}:
        return qty * D("0.01") * HA_PER_ACRE
    if key in {"kattha", "katha", "cottah"}:
        if laggi not in KATTHA_SQFT:
            raise ValueError(
                "kattha requires laggi: 4-haath (720 sq ft), 5.5-haath (1361.25 sq ft), or 6-haath (1620 sq ft)"
            )
        acres = (qty * KATTHA_SQFT[laggi]) / SQFT_PER_ACRE
        return acres * HA_PER_ACRE
    raise ValueError(f"unknown land unit: {unit}")


def from_hectares(hectares: Decimal) -> dict:
    acres = hectares / HA_PER_ACRE
    dismils = acres / D("0.01")
    sqft = acres * SQFT_PER_ACRE
    kattha = {name: sqft / size for name, size in KATTHA_SQFT.items()}
    return {
        "hectares": _q(hectares, "0.000001"),
        "acres": _q(acres, "0.0001"),
        "dismils": _q(dismils, "0.01"),
        "sqft": _q(sqft, "0.1"),
        "kattha": {name: _q(n, "0.01") for name, n in kattha.items()},
    }


def dosage_error(selected_laggi: str, governing_laggi: str) -> dict:
    """How far a kattha dose moves when the haath-laggi is the wrong one.

    6-haath / 4-haath = 1620 / 720 = 2.25×, which is 225% of the other reading.
    """
    if selected_laggi not in KATTHA_SQFT or governing_laggi not in KATTHA_SQFT:
        raise ValueError("unknown laggi")
    selected = KATTHA_SQFT[selected_laggi]
    governing = KATTHA_SQFT[governing_laggi]
    times = max(selected, governing) / min(selected, governing)
    dose_ratio = selected / governing
    return {
        "selected_laggi": selected_laggi,
        "governing_laggi": governing_laggi,
        "selected_sqft": float(selected),
        "governing_sqft": float(governing),
        "mismatch_times": float(times),
        "mismatch_percent": int((times * 100).quantize(D("1"))),
        "dose_ratio_selected_over_true": float(dose_ratio.quantize(D("0.0001"))),
        "interpretation": (
            f"{selected_laggi} vs {governing_laggi} changes the area by {times}× "
            f"({int((times * 100).quantize(D('1')))}% of the smaller kattha)."
        ),
    }


def convert_area(value: float, unit: str, laggi: str | None = None, governing_laggi: str = "6-haath") -> dict:
    hectares = to_hectares(value, unit, laggi)
    out = {
        "input_value": value,
        "input_unit": unit,
        "laggi": laggi,
        **from_hectares(hectares),
    }
    if unit.strip().lower() in {"kattha", "katha", "cottah"}:
        out["laggi_error"] = dosage_error(laggi or "", governing_laggi)
        out["max_observed_mismatch"] = dosage_error("4-haath", "6-haath")
    else:
        out["laggi_error"] = None
        out["max_observed_mismatch"] = dosage_error("4-haath", "6-haath")
    return out
