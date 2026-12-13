"""Urea weather gate and the 72-hour spray traffic light. No probabilities are invented here."""

from __future__ import annotations


def check_urea_spray_window(
    p_24h_ge_25: float,
    p_48h_ge_45: float,
    p_24h_ge_15: float,
    toposequence: str,
    soil_state: str,
    rain_mm_24_48: float,
    temp_c: float,
    consecutive_dry_days: int,
    dry_topsoil_days: int,
    ph: float,
    heavy_residue: bool,
    rainfed: bool,
    protective_water: bool = False,
) -> dict:
    """48-hour granular-urea state machine. First matching rule wins."""
    washout = (
        p_24h_ge_25 >= 0.50
        or p_48h_ge_45 >= 0.50
        or (toposequence in {"Tanr", "upland"} and p_24h_ge_15 >= 0.50)
    )
    if washout:
        return {
            "status": "RED",
            "code": "washout_hold",
            "title": "Washout hold",
            "advice": "Do not apply granular urea. The ensemble puts a heavy rain on this plot.",
            "p_24h_ge_25": p_24h_ge_25,
            "p_48h_ge_45": p_48h_ge_45,
            "p_24h_ge_15": p_24h_ge_15,
        }
    if rainfed and consecutive_dry_days >= 11:
        foliar = " If a little protective water is on hand, a 2% urea or 2% KNO3 foliar spray is the alternative." if protective_water else " Foliar 2% urea or 2% KNO3 only if protective water exists."
        return {
            "status": "RED",
            "code": "dry_spell_hold",
            "title": "Dry-spell hold",
            "advice": "Hold granular urea. More than 10 dry days on a rainfed plot will volatilize a surface dose." + foliar,
            "p_24h_ge_25": p_24h_ge_25,
            "p_48h_ge_45": p_48h_ge_45,
            "p_24h_ge_15": p_24h_ge_15,
        }
    gentle = 10 <= rain_mm_24_48 <= 16
    if soil_state == "moist_unsaturated" and gentle:
        return {
            "status": "GREEN",
            "code": "ideal",
            "title": "Ideal topdressing window",
            "advice": "Moist, unsaturated soil and 10–16 mm of gentle rain in 24–48 h. That cut in ammonia loss is the reason to apply now.",
            "p_24h_ge_25": p_24h_ge_25,
            "p_48h_ge_45": p_48h_ge_45,
            "p_24h_ge_15": p_24h_ge_15,
        }
    hot_dry = temp_c > 25 and dry_topsoil_days >= 6
    if hot_dry or ph > 7.0 or heavy_residue:
        why = []
        if hot_dry:
            why.append("warm and the topsoil has been dry for 6 days or more")
        if ph > 7.0:
            why.append("pH is above 7.0")
        if heavy_residue:
            why.append("heavy zero-till residue raises urease activity")
        return {
            "status": "AMBER",
            "code": "volatilization",
            "title": "Volatilization risk",
            "advice": "Place urea 3–5 cm below the surface. Surface broadcasting will lose ammonia because " + "; ".join(why) + ".",
            "p_24h_ge_25": p_24h_ge_25,
            "p_48h_ge_45": p_48h_ge_45,
            "p_24h_ge_15": p_24h_ge_15,
        }
    return {
        "status": "AMBER",
        "code": "watch",
        "title": "No ideal window",
        "advice": "Wait for moist soil and a gentle 10–16 mm rain, or place the dose 3–5 cm deep.",
        "p_24h_ge_25": p_24h_ge_25,
        "p_48h_ge_45": p_48h_ge_45,
        "p_24h_ge_15": p_24h_ge_15,
    }


def score_spray_hour(wind_kmh: float, delta_t_c: float, temp_c: float, rain_mm: float, product: str = "systemic") -> dict:
    status = "GREEN"
    flags: list[str] = []

    def bump(level: str, reason: str) -> None:
        nonlocal status
        rank = {"GREEN": 0, "AMBER": 1, "RED": 2}
        if rank[level] > rank[status]:
            status = level
        flags.append(reason)

    if wind_kmh < 3:
        bump("RED", "Wind under 3 km/h: clear-sky inversion, spray can hang and drift later")
    elif wind_kmh > 10:
        bump("RED", "Wind above 10 km/h: drift")
    if delta_t_c < 2:
        bump("RED", "Delta-T under 2°C: droplets run off")
    elif delta_t_c > 10:
        bump("RED", "Delta-T above 10°C: droplets evaporate")
    elif delta_t_c > 8:
        bump("AMBER", "Delta-T above the 2–8°C band")
    if temp_c > 30:
        bump("RED", "Air above 30°C: temperature block")
    if rain_mm >= 0.2:
        bump("RED", "Rain in this hour")
    rainfast = "1–6 h systemic" if product == "systemic" else "4–24 h contact"
    return {
        "status": status,
        "flags": flags,
        "wind_kmh": round(wind_kmh, 2),
        "delta_t_c": round(delta_t_c, 2),
        "temp_c": round(temp_c, 2),
        "rain_mm": round(rain_mm, 2),
        "rainfast": rainfast,
        "product": product,
    }


def spray_matrix(hourly: list[dict], product: str = "systemic") -> list[dict]:
    rows = []
    for i, hour in enumerate(hourly[:72]):
        scored = score_spray_hour(
            wind_kmh=float(hour.get("wind_kmh", 0)),
            delta_t_c=float(hour.get("delta_t_c", 0)),
            temp_c=float(hour.get("temp_c", 0)),
            rain_mm=float(hour.get("rain_mm", 0)),
            product=product,
        )
        scored["hour_index"] = i
        scored["time"] = hour.get("time")
        rows.append(scored)
    return rows
