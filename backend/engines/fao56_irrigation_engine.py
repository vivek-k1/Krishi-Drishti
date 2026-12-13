"""FAO-56 root-zone balance. Kc values follow Table 12 primary entries."""

from __future__ import annotations

# ini, mid, end, and the day lengths used to place Kc through the season.
FAO56_TABLE12 = {
    "rice": {"kc_ini": 1.05, "kc_mid": 1.20, "kc_end": 0.90, "l_ini": 30, "l_dev": 30, "l_mid": 40, "l_late": 30, "p": 0.20, "zr_m": 0.50},
    "wheat": {"kc_ini": 0.30, "kc_mid": 1.15, "kc_end": 0.25, "l_ini": 15, "l_dev": 25, "l_mid": 50, "l_late": 30, "p": 0.55, "zr_m": 1.00},
    "maize": {"kc_ini": 0.30, "kc_mid": 1.20, "kc_end": 0.35, "l_ini": 20, "l_dev": 35, "l_mid": 40, "l_late": 30, "p": 0.55, "zr_m": 0.90},
    "mustard": {"kc_ini": 0.35, "kc_mid": 1.10, "kc_end": 0.35, "l_ini": 20, "l_dev": 30, "l_mid": 50, "l_late": 25, "p": 0.60, "zr_m": 0.80},
    "chickpea": {"kc_ini": 0.40, "kc_mid": 1.00, "kc_end": 0.35, "l_ini": 20, "l_dev": 30, "l_mid": 40, "l_late": 20, "p": 0.50, "zr_m": 0.80},
    "gram": {"kc_ini": 0.40, "kc_mid": 1.00, "kc_end": 0.35, "l_ini": 20, "l_dev": 30, "l_mid": 40, "l_late": 20, "p": 0.50, "zr_m": 0.80},
    "lentil": {"kc_ini": 0.40, "kc_mid": 1.10, "kc_end": 0.30, "l_ini": 20, "l_dev": 30, "l_mid": 40, "l_late": 20, "p": 0.50, "zr_m": 0.60},
    "groundnut": {"kc_ini": 0.40, "kc_mid": 1.15, "kc_end": 0.60, "l_ini": 25, "l_dev": 35, "l_mid": 45, "l_late": 25, "p": 0.50, "zr_m": 0.60},
    "potato": {"kc_ini": 0.50, "kc_mid": 1.15, "kc_end": 0.75, "l_ini": 25, "l_dev": 30, "l_mid": 30, "l_late": 25, "p": 0.35, "zr_m": 0.40},
    "ragi": {"kc_ini": 0.30, "kc_mid": 1.00, "kc_end": 0.30, "l_ini": 20, "l_dev": 25, "l_mid": 40, "l_late": 20, "p": 0.50, "zr_m": 0.70},
    "urad": {"kc_ini": 0.40, "kc_mid": 1.05, "kc_end": 0.35, "l_ini": 15, "l_dev": 25, "l_mid": 30, "l_late": 15, "p": 0.50, "zr_m": 0.60},
    "pigeonpea": {"kc_ini": 0.40, "kc_mid": 1.05, "kc_end": 0.35, "l_ini": 25, "l_dev": 40, "l_mid": 50, "l_late": 30, "p": 0.50, "zr_m": 0.90},
    "niger": {"kc_ini": 0.35, "kc_mid": 1.05, "kc_end": 0.35, "l_ini": 15, "l_dev": 25, "l_mid": 35, "l_late": 20, "p": 0.55, "zr_m": 0.70},
    "horsegram": {"kc_ini": 0.35, "kc_mid": 1.00, "kc_end": 0.30, "l_ini": 15, "l_dev": 20, "l_mid": 30, "l_late": 15, "p": 0.55, "zr_m": 0.60},
}

RUNOFF = {"Tanr": 0.40, "Baid": 0.20, "Don": 0.05, "upland": 0.40, "midland": 0.20, "lowland": 0.05}

SOIL_WATER = {
    "Tanr": {"theta_fc": 0.18, "theta_wp": 0.08},
    "Baid": {"theta_fc": 0.28, "theta_wp": 0.12},
    "Don": {"theta_fc": 0.36, "theta_wp": 0.18},
}


def crop_coefficients(crop: str) -> dict:
    return FAO56_TABLE12.get(crop, FAO56_TABLE12["rice"])


def kc_on_day(crop: str, das: int) -> float:
    spec = crop_coefficients(crop)
    ini, dev, mid = spec["l_ini"], spec["l_dev"], spec["l_mid"]
    if das <= ini:
        return spec["kc_ini"]
    if das <= ini + dev:
        frac = (das - ini) / max(dev, 1)
        return spec["kc_ini"] + frac * (spec["kc_mid"] - spec["kc_ini"])
    if das <= ini + dev + mid:
        return spec["kc_mid"]
    late = spec["l_late"]
    into = das - (ini + dev + mid)
    frac = min(1.0, into / max(late, 1))
    return spec["kc_mid"] + frac * (spec["kc_end"] - spec["kc_mid"])


def total_available_water(theta_fc: float, theta_wp: float, zr_m: float) -> float:
    return 1000.0 * (theta_fc - theta_wp) * zr_m


def readily_available_water(taw_mm: float, depletion_fraction: float) -> float:
    return depletion_fraction * taw_mm


def effective_rain_mm(rain_mm: float, land_class: str) -> tuple[float, float]:
    """Return (P - RO, RO). Drizzle under 5 mm is discarded."""
    if rain_mm < 5:
        return 0.0, rain_mm
    ro_frac = RUNOFF.get(land_class, 0.20)
    ro = rain_mm * ro_frac
    return rain_mm - ro, ro


def step_water_balance(
    dr_prev_mm: float,
    rain_mm: float,
    irrigation_mm: float,
    et0_mm: float,
    kc: float,
    land_class: str,
    taw_mm: float,
    capillary_mm: float = 0.0,
) -> dict:
    """Dr,i = Dr,i-1 - (P - RO) - I - CR + ETc + DP, with DP clearing water above field capacity."""
    pe, ro = effective_rain_mm(rain_mm, land_class)
    etc = kc * et0_mm
    tentative = dr_prev_mm - pe - irrigation_mm - capillary_mm + etc
    if tentative < 0:
        deep_percolation = -tentative
        dr = 0.0
    else:
        deep_percolation = 0.0
        dr = min(tentative, taw_mm)
    return {
        "dr_mm": round(dr, 3),
        "pe_mm": round(pe, 3),
        "ro_mm": round(ro, 3),
        "etc_mm": round(etc, 3),
        "dp_mm": round(deep_percolation, 3),
    }


def irrigation_decision(
    dr_mm: float,
    raw_mm: float,
    crop: str,
    das: int,
    p_rain_15mm_48h: float,
    awd: bool = False,
    land_class: str = "Baid",
) -> dict:
    if p_rain_15mm_48h >= 0.65:
        return {"action": "PAUSE", "reason": "48h rain lookahead: P(>=15 mm) is at least 65%. Hold the pump."}
    critical = crop == "wheat" and (20 <= das <= 25 or 80 <= das <= 85)
    if awd and crop == "rice" and land_class in {"Don", "lowland"}:
        threshold = 15.0
        reason = "AWD: irrigate when root-zone depletion reaches 15 mm, then re-flood."
    elif critical:
        threshold = 0.70 * raw_mm
        reason = "Critical-stage override at 70% of RAW (wheat CRI or flowering)."
    else:
        threshold = raw_mm
        reason = "Irrigate at RAW."
    if dr_mm >= threshold:
        return {"action": "IRRIGATE", "reason": reason, "threshold_mm": round(threshold, 2), "critical_stage": critical}
    return {"action": "HOLD", "reason": reason, "threshold_mm": round(threshold, 2), "critical_stage": critical}


def compute_fao56_irrigation(
    crop: str,
    land_class: str,
    daily: list[dict],
    start_das: int = 70,
    dr0_mm: float = 10,
    awd: bool = False,
    p_rain_15mm_48h: float = 0.2,
) -> dict:
    if crop not in FAO56_TABLE12:
        return {
            "crop": crop,
            "land_class": land_class,
            "withheld": True,
            "kc_note": f"FAO-56 Table 12 in this app has no {crop} row. Rice coefficients are not used in its place.",
            "kc_table": None,
            "series": [],
            "next": None,
            "taw_mm": None,
            "raw_mm": None,
            "raw70_mm": None,
            "awd": False,
            "p_rain_15mm_48h": p_rain_15mm_48h,
            "irrigation_applied_mm": 0,
            "pump_pauses": 0,
        }
    spec = crop_coefficients(crop)
    soil = SOIL_WATER.get(land_class, SOIL_WATER["Baid"])
    taw = total_available_water(soil["theta_fc"], soil["theta_wp"], spec["zr_m"])
    raw = readily_available_water(taw, spec["p"])
    dr = dr0_mm
    rows = []
    applied = 0.0
    pauses = 0
    for i, day in enumerate(daily):
        das = start_das + i
        kc = kc_on_day(crop, das)
        decision = irrigation_decision(dr, raw, crop, das, p_rain_15mm_48h, awd, land_class)
        irrig = 0.0
        if decision["action"] == "IRRIGATE":
            irrig = dr  # refill to field capacity
            applied += irrig
        elif decision["action"] == "PAUSE":
            pauses += 1
        stepped = step_water_balance(
            dr_prev_mm=dr,
            rain_mm=float(day.get("rain_mm", 0)),
            irrigation_mm=irrig,
            et0_mm=float(day.get("et0_mm", 4)),
            kc=kc,
            land_class=land_class,
            taw_mm=taw,
        )
        # Irrigation is applied before the day's ETc in this ordering: the step already
        # includes I. Depletion used for the decision is the morning value.
        dr = stepped["dr_mm"]
        critical = crop == "wheat" and (20 <= das <= 25 or 80 <= das <= 85)
        rows.append(
            {
                "day": i + 1,
                "das": das,
                "kc": round(kc, 3),
                "et0_mm": float(day.get("et0_mm", 4)),
                "etc_mm": stepped["etc_mm"],
                "rain_mm": float(day.get("rain_mm", 0)),
                "pe_mm": stepped["pe_mm"],
                "irrigation_mm": round(irrig, 2),
                "dr_mm": stepped["dr_mm"],
                "raw_mm": round(raw, 2),
                "raw70_mm": round(0.70 * raw, 2),
                "taw_mm": round(taw, 2),
                "action": decision["action"],
                "critical_stage": critical,
                "pause": decision["action"] == "PAUSE",
            }
        )
    next_row = rows[0] if rows else None
    return {
        "crop": crop,
        "land_class": land_class,
        "kc_table": {k: spec[k] for k in ("kc_ini", "kc_mid", "kc_end", "p", "zr_m")},
        "theta_fc": soil["theta_fc"],
        "theta_wp": soil["theta_wp"],
        "taw_mm": round(taw, 2),
        "raw_mm": round(raw, 2),
        "raw70_mm": round(0.70 * raw, 2),
        "awd": awd and crop == "rice" and land_class in {"Don", "lowland"},
        "p_rain_15mm_48h": p_rain_15mm_48h,
        "irrigation_applied_mm": round(applied, 2),
        "pump_pauses": pauses,
        "next": next_row,
        "series": rows,
    }
