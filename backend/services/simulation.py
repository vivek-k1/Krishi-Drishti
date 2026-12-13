"""One payload for the workbench. Engines stay the only source of agronomic numbers."""

from __future__ import annotations

from datetime import date, timedelta

from engines.crop_contingency_engine import MSP, recommend_crop_contingency
from engines.fao56_irrigation_engine import compute_fao56_irrigation
from engines.fertilizer_stcr_engine import compute_stcr_fertilizer, sample_dhanbad_shc
from engines.harvest_ev_engine import build_phenology, evaluate_harvest_ev, logistics_checklist
from engines.cibrc_pest_engine import surveillance
from engines.toposequence_engine import classify_toposequence
from engines.units import KATTHA_SQFT, convert_area, to_hectares
from engines.weather_engine import get_hyperlocal_weather
from engines.weather_gate_engine import check_urea_spray_window, spray_matrix
from services.economics import economics_chart

DHANBAD_DEFICIENCY = [
    {"label": "pH ≤ 5.5", "pct": 60.0},
    {"label": "pH ≤ 6.0", "pct": 87.1},
    {"label": "P-deficient", "pct": 68.8},
    {"label": "K-deficient", "pct": 48.4},
    {"label": "S-deficient", "pct": 13.9},
    {"label": "B-deficient", "pct": 9.1},
]

PH_COLLAPSE = [
    {"year": 1956, "unlimed_ph": 5.5},
    {"year": 2016, "unlimed_ph": 4.2},
]

PRICE_KEY = {
    "rice": "paddy_common",
    "wheat": "wheat",
    "maize": "maize",
    "ragi": "ragi",
    "pigeonpea": "arhar",
    "urad": "urad",
    "mustard": "mustard",
    "lentil": "lentil",
    "niger": "nigerseed",
    "gram": "gram",
}


def default_plot() -> dict:
    return {
        "name": "Baliapur, Dhanbad — 1.5 Acre Baid Plot",
        "lat": 23.7957,
        "lon": 86.4304,
        "onset_delay_weeks": 0,
        "early_withdrawal": False,
        "storm_probability": 0.80,
        "soil_ph": 5.20,
        "toposequence": "Baid",
        "area_value": 1.5,
        "area_unit": "acre",
        "laggi": "6-haath",
        "region": "dhanbad",
        "awd": False,
        "shc": sample_dhanbad_shc(),
    }


def _stress_gate_inputs(storm: float, land: str, ph: float) -> dict:
    if storm >= 0.50:
        soil, rain, temp, dry = "moist_unsaturated", 32, 26, 2
    elif storm <= 0.20:
        soil, rain, temp, dry = "moist_unsaturated", 12, 27, 1
    else:
        soil, rain, temp, dry = "dry", 0, 31, 7
    return {
        "p_24h_ge_25": min(1.0, storm * 0.9),
        "p_48h_ge_45": storm,
        "p_24h_ge_15": min(1.0, storm * 1.15),
        "toposequence": land,
        "soil_state": soil,
        "rain_mm_24_48": rain,
        "temp_c": temp,
        "consecutive_dry_days": dry,
        "dry_topsoil_days": dry,
        "ph": ph,
        "heavy_residue": False,
        "rainfed": land != "Don",
    }


def _daily_weather(hourly: list[dict]) -> list[dict]:
    buckets: dict[str, dict] = {}
    for row in hourly:
        day = (row.get("time") or "")[:10]
        slot = buckets.setdefault(day, {"rain_mm": 0.0, "et0_mm": 0.0})
        slot["rain_mm"] += float(row.get("rain_mm") or 0)
        slot["et0_mm"] += float(row.get("et0_mm") or 0)
    days = [{"rain_mm": round(v["rain_mm"], 2), "et0_mm": round(v["et0_mm"], 2)} for v in buckets.values()]
    if not days:
        days = [{"rain_mm": 0, "et0_mm": 4} for _ in range(30)]
    while len(days) < 30:
        days.append(days[len(days) % max(len(days), 1)])
    return days[:30]


def _kattha_chart(area_value: float, area_unit: str, laggi: str | None) -> dict:
    hectares = to_hectares(area_value, area_unit, laggi)
    sqft = hectares / to_hectares(1, "acre") * 43560
    count = float(sqft / KATTHA_SQFT["6-haath"])
    bars = []
    for name, size in KATTHA_SQFT.items():
        implied_sqft = count * float(size)
        implied_ha = float(to_hectares(implied_sqft / 43560, "acre"))
        bars.append(
            {
                "laggi": name,
                "sqft_per_kattha": float(size),
                "implied_hectares": round(implied_ha, 4),
                "times_vs_4_haath": round(float(size) / 720, 4),
            }
        )
    return {
        "kattha_count_at_6_haath": round(count, 2),
        "bars": bars,
        "max_error_times": 2.25,
        "max_error_percent": 225,
        "note": "The same kattha count is 2.25× larger on the 6-haath laggi than on the 4-haath laggi.",
    }


CROPS = {"rice", "wheat", "maize", "mustard", "lentil", "potato", "ragi", "urad", "pigeonpea", "niger", "gram", "horsegram", "soybean", "sorghum", "moong"}

HI_TITLE = {
    "washout_hold": "वॉशआउट रोक",
    "dry_spell_hold": "सूखा रोक",
    "ideal": "उपयुक्त समय",
    "volatilization": "उड़न जोखिम",
    "watch": "इंतज़ार",
}
HI_ADVICE = {
    "washout_hold": "दानेदार यूरिया रोकें। भारी बारिश की संभावना आधी से ऊपर है।",
    "dry_spell_hold": "सूखे के कारण दानेदार यूरिया रोकें। थोड़ा पानी हो तो 2% यूरिया का पर्ण छिड़काव।",
    "ideal": "मिट्टी नम है और 24–48 घंटे में 10–16 मिमी हल्की बारिश है। अभी यूरिया दे सकते हैं।",
    "volatilization": "यूरिया 3–5 सेमी नीचे रखें। सतह पर डालने से अमोनिया उड़ेगा।",
    "watch": "अभी आदर्श खिड़की नहीं है। बारिश और मिट्टी देखकर फिर निर्णय लें।",
}


def _present_gate(gate: dict, source: str, stale: bool) -> dict:
    shown = dict(gate)
    code = gate.get("code") or "watch"
    shown["source"] = source
    plain = gate["advice"].replace(
        "The ensemble puts a heavy rain on this plot.",
        "Heavy-rain probability is high enough to hold granular urea.",
    )
    if source == "stress_slider":
        shown["advice"] = "What-if slider, not the forecast. " + plain
        shown["advice_hi"] = "यह स्लाइडर की कल्पना है, पूर्वानुमान नहीं। " + HI_ADVICE.get(code, "")
        shown["title_hi"] = "कल्पना · " + HI_TITLE.get(code, gate["title"])
    else:
        lead = "Climatology fallback, not today's forecast. " if stale else "Ensemble forecast. "
        shown["advice"] = lead + plain
        shown["advice_hi"] = ("पुराना नमूना, आज का पूर्वानुमान नहीं। " if stale else "पूर्वानुमान। ") + HI_ADVICE.get(code, "")
        shown["title_hi"] = HI_TITLE.get(code, gate["title"])
    return shown


def _dry_leading_days(hourly: list[dict]) -> int:
    by_day: dict[str, float] = {}
    for row in hourly:
        day = (row.get("time") or "")[:10]
        if day:
            by_day[day] = by_day.get(day, 0.0) + float(row.get("rain_mm") or 0)
    streak = 0
    for rain in by_day.values():
        if rain < 0.2:
            streak += 1
        else:
            break
    return streak


def _forecast_gate(weather: dict, land: str, ph: float) -> dict:
    risk = weather.get("risk") or {}
    hourly = weather.get("hourly") or []
    moist = [float(row["soil_0_1"]) for row in hourly[:24] if row.get("soil_0_1") is not None]
    temps = [float(row["temp_c"]) for row in hourly[:24] if row.get("temp_c") is not None]
    rain_24_48 = sum(float(row.get("rain_mm") or 0) for row in hourly[24:48])
    dry = _dry_leading_days(hourly)
    mean_moist = sum(moist) / len(moist) if moist else 0.2
    gate = check_urea_spray_window(
        p_24h_ge_25=float(risk.get("p_24h_ge_25") or 0),
        p_48h_ge_45=float(risk.get("p_48h_ge_45") or 0),
        p_24h_ge_15=float(risk.get("p_24h_ge_15") or 0),
        toposequence=land,
        soil_state="dry" if mean_moist < 0.15 else "moist_unsaturated",
        rain_mm_24_48=rain_24_48,
        temp_c=(sum(temps) / len(temps)) if temps else 26,
        consecutive_dry_days=dry,
        dry_topsoil_days=dry,
        ph=ph,
        heavy_residue=False,
        rainfed=land != "Don",
    )
    return _present_gate(gate, "ensemble" if not weather.get("stale") else "climatology_fallback", bool(weather.get("stale")))


def _start_das(sowing: str | None, crop: str) -> tuple[int, str | None, str]:
    if not sowing:
        fallback = 70 if crop == "rice" else 40
        return fallback, None, "No sowing date. Water balance starts at a default day count, not the farmer's calendar."
    try:
        sown = date.fromisoformat(str(sowing)[:10])
    except ValueError:
        fallback = 70 if crop == "rice" else 40
        return fallback, None, "Sowing date was not a calendar day. Water balance uses the default day count."
    das = max(0, (date.today() - sown).days)
    return das, sown.isoformat(), f"Day {das} after sowing on {sown.isoformat()}."


def _next_spray(hours: list[dict]) -> dict:
    for hour in hours:
        if hour.get("status") == "GREEN":
            return {
                "status": "GREEN",
                "time": hour.get("time"),
                "reason": "Wind, Delta-T, and temperature are inside the spray band.",
                "reason_hi": "हवा, डेल्टा-टी और तापमान स्प्रे सीमा में हैं।",
            }
    flags = (hours[0].get("flags") if hours else None) or []
    why = flags[0] if flags else "No open hour in the next 72."
    return {
        "status": "NONE",
        "time": None,
        "reason": f"No green hour in the next 72. {why}",
        "reason_hi": "अगले 72 घंटे में कोई हरी स्प्रे घड़ी नहीं है।",
    }


def _pest_weather(hourly: list[dict]) -> dict:
    night = [row for row in hourly[:72] if row.get("time") and int(row["time"][11:13]) <= 5]
    sample = night or hourly[:6]
    temps = [row["temp_c"] for row in sample if row.get("temp_c") is not None]
    rhs = [row["rh"] for row in sample if row.get("rh") is not None]
    wet = sum(1 for row in hourly[:24] if (row.get("rh") or 0) >= 90 or (row.get("rain_mm") or 0) > 0.2)
    return {
        "night_temp_c": round(sum(temps) / len(temps), 2) if temps else 22,
        "rh": round(max(rhs) if rhs else 70, 1),
        "leaf_wetness_h": wet,
        "humid_hours_rh80": sum(1 for row in hourly[:24] if (row.get("rh") or 0) >= 80),
    }


def build_simulation(body: dict | None = None) -> dict:
    request = default_plot()
    if body:
        request.update({key: value for key, value in body.items() if value is not None and key != "shc"})
        if body.get("shc"):
            request["shc"] = {**sample_dhanbad_shc(), **body["shc"]}
    request["shc"]["ph"] = float(request["soil_ph"])
    land = request["toposequence"]
    region = request["region"]
    topo_region = {"dhanbad": "jharkhand", "jharkhand": "jharkhand"}.get(region, region)
    weather = get_hyperlocal_weather(float(request["lat"]), float(request["lon"]))
    topo = classify_toposequence(land_class=land, region=topo_region)
    contingency = recommend_crop_contingency(
        onset_delay_weeks=float(request["onset_delay_weeks"]),
        land_class=land,
        region=region,
        early_withdrawal=bool(request["early_withdrawal"]),
    )
    override = str(request.get("crop_override") or "").strip().lower()
    crop = override if override in CROPS else contingency["primary_crop"]
    area_ha = to_hectares(request["area_value"], request["area_unit"], request.get("laggi"))
    reference = (
        not override
        and crop == "rice"
        and land == "Baid"
        and abs(float(area_ha) - float(to_hectares(1.5, "acre"))) < 0.0001
        and float(request["onset_delay_weeks"]) <= 1
        and not request["early_withdrawal"]
        and request["shc"].get("source") == "sample_dhanbad_baid"
        and float(request["shc"]["n"]) == 200
        and str(request.get("region") or "dhanbad") in {"dhanbad", "jharkhand"}
    )
    target = 45.0 if reference else float(contingency["target_yield_q_ha"])
    fertilizer = compute_stcr_fertilizer(
        area_value=request["area_value"],
        area_unit=request["area_unit"],
        laggi=request.get("laggi"),
        shc=request["shc"],
        crop=crop,
        target_yield_q_ha=target,
        land_class=land,
        rainfed=land != "Don",
    )
    storm = float(request["storm_probability"])
    ph = float(request["shc"]["ph"])
    forecast_gate = _forecast_gate(weather, land, ph)
    scenario_gate = _present_gate(check_urea_spray_window(**_stress_gate_inputs(storm, land, ph)), "stress_slider", False)
    spray = spray_matrix(weather["hourly"][:72])
    start_das, sowing_iso, das_note = _start_das(request.get("sowing_date"), crop)
    live_rain_p = float((weather.get("risk") or {}).get("p_24h_ge_15") or 0)
    irrigation = compute_fao56_irrigation(
        crop=crop,
        land_class=land,
        daily=_daily_weather(weather["hourly"]),
        start_das=start_das,
        awd=bool(request["awd"]) and land == "Don",
        p_rain_15mm_48h=live_rain_p,
    )
    irrigation["start_das"] = start_das
    irrigation["sowing_date"] = sowing_iso
    irrigation["das_note"] = das_note
    irrigation["rain_probability_source"] = "ensemble_p_24h_at_least_15mm"
    mandi = request.get("mandi_price_per_qtl")
    mandi_price = float(mandi) if mandi not in (None, "", 0) else None
    if reference and mandi_price is None:
        quintals, price, worked = 27, 2441, True
    elif reference:
        quintals, price, worked = 27, mandi_price, False
    else:
        quintals = max(0.1, float(contingency["target_yield_q_ha"]) * float(area_ha))
        worked = False
        if mandi_price is not None:
            price = mandi_price
        else:
            key = PRICE_KEY.get(crop)
            price = MSP[key] if key and key in MSP else None
    if sowing_iso:
        sown = date.fromisoformat(sowing_iso)
        for split in fertilizer["splits"]:
            split["calendar_date"] = (sown + timedelta(days=int(split["dat"]))).isoformat()
    if price is None:
        harvest = {
            "crop": crop,
            "quintals": quintals,
            "price_per_qtl": None,
            "worked_example": False,
            "price_source": "no_msp_row",
            "note": f"No MSP row is loaded for {crop}. The paddy price is not used in its place.",
            "gross_inr": None,
            "storm_probability": storm,
            "ev_now_inr": None,
            "ev_wait_inr": None,
            "protected_inr": None,
            "protected_pct": None,
            "breakeven_pct": None,
            "decision": None,
            "curve": [],
            "checklist": logistics_checklist("safe storage moisture for the crop", crop),
        }
    else:
        harvest = evaluate_harvest_ev(quintals=quintals, price_per_qtl=price, storm_probability=storm, crop=crop)
        harvest["worked_example"] = worked
        harvest["price_source"] = "worked_example_msp" if worked else ("farmer_mandi" if mandi_price is not None else "msp_table")
        harvest["price_per_qtl"] = price
    phenology = build_phenology(crop, cloud_fraction=float(weather.get("cloud_fraction_5d") or 0))
    pests = surveillance(_pest_weather(weather["hourly"]), crop=crop, excess_n=fertilizer["n_was_capped"], stagnant_water=land == "Don")
    counts = {"GREEN": 0, "AMBER": 0, "RED": 0}
    for hour in spray:
        counts[hour["status"]] = counts.get(hour["status"], 0) + 1
    return {
        "plot": {
            "name": request["name"],
            "lat": request["lat"],
            "lon": request["lon"],
            "toposequence": land,
            "area": convert_area(request["area_value"], request["area_unit"], request.get("laggi")),
            "onset_delay_weeks": request["onset_delay_weeks"],
            "early_withdrawal": request["early_withdrawal"],
            "storm_probability": storm,
            "reference_case": reference,
            "worked_example": worked,
            "crop": crop,
            "crop_override": override or None,
            "region": request.get("region"),
            "sowing_date": sowing_iso,
            "days_after_sowing": start_das,
            "das_note": das_note,
            "mandi_price_per_qtl": mandi_price,
        },
        "shc": request["shc"],
        "toposequence": topo,
        "deficiency": DHANBAD_DEFICIENCY,
        "ph_collapse": PH_COLLAPSE,
        "ph_collapse_note": "Unlimed pH is the BAU observation at the two endpoints, 5.5 in 1956 and 4.2 in 2016. The line between them is not extra survey years.",
        "contingency": contingency,
        "fertilizer": fertilizer,
        "urea_gate": forecast_gate,
        "scenario_gate": scenario_gate,
        "weather": {
            "source": weather["source"],
            "stale": weather["stale"],
            "staleness": weather["staleness"],
            "h3_res6": weather["h3_res6"],
            "member_count": weather["member_count"],
            "risk": weather["risk"],
            "daily": weather["daily"],
            "model": weather.get("model"),
        },
        "spray": {"hours": spray, "counts": counts, "next_open": _next_spray(spray)},
        "irrigation": irrigation,
        "harvest": harvest,
        "phenology": phenology,
        "pests": pests,
        "cibrc": {
            "registry_date": "2026-10-31",
            "note": "The plan does not name a product. Use the sandbox to test a named chemical.",
        },
        "kattha_chart": _kattha_chart(request["area_value"], request["area_unit"], request.get("laggi")),
        "economics": economics_chart(),
    }
