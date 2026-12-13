"""Harvest expected value, GDD, and the Sentinel offset decoder.

EV_now = V * (1 - d_immature) - C_dry
EV_wait = (1 - p_storm) * V + p_storm * [V * (1 - L_lodge) * (1 - q_FAQ) - C_labor]
"""

from __future__ import annotations

from decimal import Decimal, ROUND_HALF_UP

D = Decimal

# Worked 1.5-acre Dhanbad paddy: 27 qtl at the 2026-27 common MSP.
REFERENCE_QUINTALS = D(27)
REFERENCE_PRICE = D(2441)
REFERENCE_V = REFERENCE_QUINTALS * REFERENCE_PRICE  # 65907
REFERENCE_IMMATURE_DOCK_INR = D(2000)
REFERENCE_D_IMMATURE = REFERENCE_IMMATURE_DOCK_INR / REFERENCE_V
REFERENCE_C_DRY = D(848)
REFERENCE_L_LODGE = D("0.20")
REFERENCE_Q_FAQ = D("0.08")
_SALVAGE = (D(1) - REFERENCE_L_LODGE) * (D(1) - REFERENCE_Q_FAQ)
_STORM_NET_AT_WORKED_CASE = (D(51758) - (D(1) - D("0.8")) * REFERENCE_V) / D("0.8")
REFERENCE_C_LABOR = REFERENCE_V * _SALVAGE - _STORM_NET_AT_WORKED_CASE

GDD_BASE = {
    "rice": 10.0,
    "maize": 10.0,
    "wheat": 4.4,
    "potato": 7.0,
    "mustard": 5.0,
    "lentil": 5.0,
    "chickpea": 5.0,
    "ragi": 10.0,
    "niger": 10.0,
    "urad": 10.0,
    "pigeonpea": 10.0,
    "gram": 5.0,
    "horsegram": 10.0,
}
GDD_CAP = 30.0
GDD_TARGET = {
    "rice": 1700,
    "wheat": 1600,
    "maize": 1750,
    "potato": 1500,
    "mustard": 1400,
    "lentil": 1500,
    "ragi": 1400,
    "niger": 1300,
    "urad": 1100,
    "pigeonpea": 1900,
    "gram": 1500,
    "horsegram": 1100,
}


def _rupee(amount: Decimal) -> int:
    return int(amount.quantize(D("1"), rounding=ROUND_HALF_UP))


def daily_gdd(tmin_c: float, tmax_c: float, base_c: float, cap_c: float = GDD_CAP) -> float:
    tmax_capped = min(tmax_c, cap_c)
    tmin_capped = min(tmin_c, cap_c)
    average = (tmax_capped + tmin_capped) / 2.0
    return max(0.0, average - base_c)


def cumulative_gdd(days: list[tuple[float, float]], crop: str) -> list[dict]:
    base = GDD_BASE.get(crop, 10.0)
    running = 0.0
    rows = []
    for i, (tmin, tmax) in enumerate(days, start=1):
        gdd = daily_gdd(tmin, tmax, base)
        running += gdd
        rows.append({"day": i, "tmin": tmin, "tmax": tmax, "gdd": round(gdd, 2), "gdd_cum": round(running, 2)})
    return rows


def decode_sentinel_index(raw: float) -> dict:
    """Sentinel-2 style digital numbers carry a +1000 baseline. Physical indices do not."""
    if raw > 1.5:
        return {"index": round((raw - 1000.0) / 1000.0, 4), "offset_applied": True, "raw": raw}
    return {"index": round(raw, 4), "offset_applied": False, "raw": raw}


def evaluate_harvest_ev(
    quintals: float = 27,
    price_per_qtl: float = 2441,
    storm_probability: float = 0.80,
    d_immature: float | None = None,
    c_dry: float | None = None,
    l_lodge: float = 0.20,
    q_faq: float = 0.08,
    c_labor: float | None = None,
    crop: str = "rice",
) -> dict:
    use_reference = (
        D(str(quintals)) == REFERENCE_QUINTALS
        and D(str(price_per_qtl)) == REFERENCE_PRICE
        and d_immature is None
        and c_dry is None
        and D(str(l_lodge)) == REFERENCE_L_LODGE
        and D(str(q_faq)) == REFERENCE_Q_FAQ
        and c_labor is None
    )
    gross = D(str(quintals)) * D(str(price_per_qtl))
    if use_reference:
        immature = REFERENCE_D_IMMATURE
        drying = REFERENCE_C_DRY
        labor = REFERENCE_C_LABOR
        lodge = REFERENCE_L_LODGE
        faq = REFERENCE_Q_FAQ
    else:
        immature = D(str(0.03 if d_immature is None else d_immature))
        drying = D(str(900 if c_dry is None else c_dry))
        labor = D(str(1200 if c_labor is None else c_labor))
        lodge = D(str(l_lodge))
        faq = D(str(q_faq))

    p = D(str(storm_probability))
    salvage = (D(1) - lodge) * (D(1) - faq)
    ev_now = gross * (D(1) - immature) - drying
    storm_net = gross * salvage - labor
    ev_wait = (D(1) - p) * gross + p * storm_net
    gap = gross - storm_net
    p_star = (gross - ev_now) / gap if gap != 0 else D(0)
    protected = ev_now - ev_wait
    protected_pct = (protected / gross * 100) if gross else D(0)
    moisture = "12–14% paddy" if crop == "rice" else "<12% wheat" if crop == "wheat" else "safe storage moisture for the crop"

    return {
        "crop": crop,
        "quintals": float(quintals),
        "price_per_qtl": float(price_per_qtl),
        "gross_inr": _rupee(gross),
        "storm_probability": float(p),
        "parameters": {
            "d_immature": float(immature),
            "c_dry_inr": _rupee(drying),
            "l_lodge": float(lodge),
            "q_faq": float(faq),
            "c_labor_inr": _rupee(labor),
            "reference_case": use_reference,
        },
        "ev_now_inr": _rupee(ev_now),
        "ev_wait_inr": _rupee(ev_wait),
        "protected_inr": _rupee(protected),
        "protected_pct": float(protected_pct.quantize(D("0.1"), rounding=ROUND_HALF_UP)),
        "breakeven_storm_probability": float(p_star.quantize(D("0.001"), rounding=ROUND_HALF_UP)),
        "breakeven_pct": float((p_star * 100).quantize(D("0.1"), rounding=ROUND_HALF_UP)),
        "decision": "harvest_now" if ev_now >= ev_wait else "wait",
        "curve": _curve(gross, ev_now, storm_net),
        "checklist": logistics_checklist(moisture, crop),
    }


def _curve(gross: Decimal, ev_now: Decimal, storm_net: Decimal) -> list[dict]:
    rows = []
    now = _rupee(ev_now)
    for step in range(0, 101, 2):
        p = D(step) / 100
        wait = (D(1) - p) * gross + p * storm_net
        rows.append({"p": step, "ev_now": now, "ev_wait": _rupee(wait)})
    return rows


def logistics_checklist(moisture_target: str, crop: str = "rice") -> list[dict]:
    shared_tail = [
        {"id": "cut", "phase": "harvest", "text": "Cut and thresh in a clear 48-hour window. Do not leave bundles in a storm path."},
        {"id": "tirpal", "phase": "post", "text": f"Dry in a thin layer on 200 GSM HDPE tirpal to {moisture_target}."},
        {"id": "turn", "phase": "post", "text": "Turn the grain twice a day. A heap on bare earth re-wets from below."},
        {"id": "bag", "phase": "post", "text": "Bag only after the moisture target. Mark lots for PACS or mandi, not a mixed heap."},
    ]
    if crop == "rice":
        return [
            {"id": "drain", "phase": "pre", "text": "Drain the field 14 days before the maturity cut so the panicle can dry standing."},
            {"id": "watch", "phase": "pre", "text": "Walk the plot: hard grain, flag-leaf dry-down, and no green shoulders on the panicle."},
            *shared_tail,
            {"id": "chc", "phase": "post", "text": "Book a Happy Seeder or Super Seeder through the CHC. SMAM covers about 40–50% of the implement subsidy."},
            {"id": "residue", "phase": "post", "text": "Spread the paddy straw for the seeder. Do not burn it."},
        ]
    if crop == "wheat":
        return [
            {"id": "watch", "phase": "pre", "text": "Walk the plot: hard grain, a dry peduncle, and no green shoulders on the ear."},
            *shared_tail,
            {"id": "residue", "phase": "post", "text": "Leave the wheat straw spread for the next sowing. Do not burn it."},
        ]
    return [
        {"id": "watch", "phase": "pre", "text": f"Walk the {crop} plot for hard seed or grain and a dry canopy."},
        *shared_tail,
        {"id": "residue", "phase": "post", "text": "Leave the residue for the next sowing. Do not burn it."},
    ]


def kharif_temperature_series(days: int = 120) -> list[tuple[float, float]]:
    """Fixed Dhanbad kharif climatology (June–October shape), not a live forecast."""
    series = []
    for i in range(days):
        season = i / max(days - 1, 1)
        tmax = 33.5 - 4.0 * season + (1.2 if 40 < i < 80 else 0)
        tmin = 24.5 - 3.0 * season
        series.append((round(tmin, 2), round(tmax, 2)))
    return series


def build_phenology(crop: str = "rice", cloud_fraction: float = 0.35) -> dict:
    if crop not in GDD_BASE:
        return {
            "crop": crop,
            "withheld": True,
            "series": [],
            "gdd_base_c": None,
            "gdd_cap_c": GDD_CAP,
            "gdd_target": None,
            "gdd_final": None,
            "source": "withheld",
            "satellite_note": f"No degree-day base is loaded for {crop}. The rice curve is not substituted.",
            "cloud_fraction": cloud_fraction,
            "sar_fallback": False,
            "sar_note": "",
            "maturity_window_days": [],
            "maturity_window_length": 0,
        }
    base_days = kharif_temperature_series()
    gdd_rows = cumulative_gdd(base_days, crop)
    target = GDD_TARGET.get(crop, 1700)
    points = []
    window_days = []
    for row in gdd_rows:
        f = row["gdd_cum"] / target
        if f < 0.55:
            ndvi = 0.18 + 0.67 * (f / 0.55)
        elif f < 0.85:
            ndvi = 0.85 - 0.05 * ((f - 0.55) / 0.30)
        else:
            ndvi = 0.80 - 0.50 * min(1.0, (f - 0.85) / 0.20)
        ndvi = max(0.12, min(0.9, ndvi))
        ndre = round(ndvi * 0.74, 3)
        ndmi = round(max(-0.1, 0.05 + 0.45 * ndvi - 0.25 * max(0, f - 0.82)), 3)
        decoded = decode_sentinel_index(round(ndvi * 1000 + 1000, 1))
        in_window = 0.93 <= f <= 1.02
        if in_window:
            window_days.append(row["day"])
        points.append(
            {
                "day": row["day"],
                "gdd_cum": row["gdd_cum"],
                "fraction": round(f, 3),
                "ndvi": round(ndvi, 3),
                "ndre": ndre,
                "ndmi": ndmi,
                "ndvi_dn": round(ndvi * 1000 + 1000, 1),
                "ndvi_decoded": decoded["index"],
                "maturity_window": in_window,
            }
        )
    sar = cloud_fraction >= 0.60
    return {
        "crop": crop,
        "gdd_base_c": GDD_BASE.get(crop, 10.0),
        "gdd_cap_c": GDD_CAP,
        "gdd_target": target,
        "gdd_final": gdd_rows[-1]["gdd_cum"] if gdd_rows else 0,
        "source": "kharif_climatology_degree_days",
        "satellite_note": "NDVI/NDRE/NDMI are stage curves on the Sentinel-2 scale. DN = index × 1000 + 1000, then the +1000 baseline is removed.",
        "cloud_fraction": cloud_fraction,
        "sar_fallback": sar,
        "sar_note": "Monsoon cloud cover is high enough to switch the canopy check to Sentinel-1 SAR." if sar else "Optical Sentinel-2 is usable. SAR stays on standby.",
        "maturity_window_days": window_days,
        "maturity_window_length": len(window_days),
        "series": points[::2],  # every other day keeps the chart readable
    }
