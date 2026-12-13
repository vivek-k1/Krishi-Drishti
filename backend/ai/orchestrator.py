"""Dialect routing and vernacular replies. Tool numbers stay in Python."""

from __future__ import annotations

import threading

from ai.claude_client import (
    HAIKU,
    REPLY_SCHEMA,
    ROUTE_SCHEMA,
    build_message_payload,
    create_message,
    demo_mock_enabled,
    inr_cost,
    parse_message,
)
from ai.mcp_server import call_tool
from ai.sarvam_speech import sarvam_configured
from engines.fertilizer_stcr_engine import sample_dhanbad_shc

_LOCK = threading.Lock()
_EVENTS: list[dict] = []

LEXICON = (
    ("tanr", "Tanr upland"),
    ("baid", "Baid midland"),
    ("don", "Don lowland"),
    ("bichra", "broadcast sowing"),
    ("kattha", "kattha; haath-laggi required"),
    ("katha", "kattha; haath-laggi required"),
    ("dismil", "dismil = 0.01 acre"),
    ("jhulsa", "blast or drought scorch"),
    ("tirpal", "HDPE tarpaulin"),
    ("khadar", "lowland floodplain"),
    ("bhangar", "older alluvial upland"),
    ("regur", "deep black clay"),
)

INTENT_WORDS = (
    ("pest", ("phorate", "monocrotophos", "endosulfan", "dawai", "keetna", "jhulsa", "blast", "kitnashak")),
    ("fertilizer", ("dap", "ssp", "urea", "urvarak", "khad", "kattha", "borax", "chuna", "lime", "fertilizer")),
    ("harvest", ("katna", "harvest", "tirpal", "kaat", "mandi")),
    ("irrigation", ("sichai", "sinchai", "irrigation", "awd", "pani")),
    ("contingency", ("variety", "beej", "boeni", "delay", "monsoon", "fasal badal")),
    ("weather", ("barish", "mausam", "rain", "hawa", "spray", "kal")),
)


def telemetry_snapshot() -> dict:
    with _LOCK:
        events = list(_EVENTS[-20:])
    inr = round(sum(event.get("inr") or 0 for event in events), 4)
    reads = sum(event.get("cache_read_input_tokens") or 0 for event in events)
    fresh = sum(event.get("input_tokens") or 0 for event in events)
    denom = reads + fresh
    return {
        "mode": "demo_mock" if demo_mock_enabled() else "claude-5.5",
        "calls": len(events),
        "sarvam": sarvam_configured(),
        "inr": inr,
        "cache_hit_rate": round(reads / denom, 4) if denom else 0,
        "events": events,
    }


def record_usage(model: str, usage: dict) -> None:
    event = inr_cost(model, usage)
    with _LOCK:
        _EVENTS.append(event)


def map_lexicon(text: str) -> list[dict]:
    lowered = text.lower()
    return [{"term": term, "canonical": canonical} for term, canonical in LEXICON if term in lowered]


def detect_intent(text: str) -> str:
    lowered = text.lower()
    for intent, words in INTENT_WORDS:
        if any(word in lowered for word in words):
            return intent
    return "general"


def _plot(plot: dict | None) -> dict:
    shc = sample_dhanbad_shc()
    base = {
        "lat": 23.7957,
        "lon": 86.4304,
        "onset_delay_weeks": 0,
        "land_class": "Baid",
        "region": "dhanbad",
        "area_value": 1.5,
        "area_unit": "acre",
        "crop": "rice",
        "storm_probability": 0.8,
        "ph": shc["ph"],
        "n": shc["n"],
        "p": shc["p"],
        "k": shc["k"],
        "s": shc["s"],
        "b": shc["b"],
        "state": "Jharkhand",
    }
    if plot:
        base.update({key: value for key, value in plot.items() if value is not None})
    return base


def run_tools(intent: str, plot: dict) -> list[dict]:
    calls = []

    def add(name: str, arguments: dict) -> None:
        calls.append({"name": name, "arguments": arguments, "output": call_tool(name, arguments)})

    if intent in {"fertilizer", "general"}:
        add(
            "compute_stcr_fertilizer",
            {
                "area_value": plot["area_value"],
                "area_unit": plot["area_unit"],
                "crop": plot["crop"],
                "land_class": plot["land_class"],
                "ph": plot["ph"],
                "n": plot["n"],
                "p": plot["p"],
                "k": plot["k"],
                "s": plot["s"],
                "b": plot["b"],
                "target_yield_q_ha": 45 if plot["crop"] == "rice" else 20,
            },
        )
        add("check_urea_spray_window", _gate_args(plot))
    elif intent == "weather":
        add("get_hyperlocal_weather", {"lat": plot["lat"], "lon": plot["lon"]})
        add("check_urea_spray_window", _gate_args(plot))
    elif intent == "contingency":
        add(
            "recommend_crop_contingency",
            {
                "onset_delay_weeks": plot["onset_delay_weeks"],
                "land_class": plot["land_class"],
                "region": plot["region"],
            },
        )
    elif intent == "harvest":
        add("evaluate_harvest_ev", {"storm_probability": plot["storm_probability"], "crop": plot["crop"]})
    elif intent == "irrigation":
        add(
            "compute_fao56_irrigation",
            {"crop": plot["crop"], "land_class": plot["land_class"], "p_rain_15mm_48h": plot["storm_probability"]},
        )
    elif intent == "pest":
        add("verify_cibrc_chemical", {"query": plot.get("query") or "blast IPM", "crop": plot["crop"], "state": plot["state"]})
    return calls


def _gate_args(plot: dict) -> dict:
    storm = float(plot["storm_probability"])
    if storm >= 0.5:
        soil, rain, temp, dry = "moist_unsaturated", 30, 26, 1
    elif storm <= 0.2:
        soil, rain, temp, dry = "moist_unsaturated", 12, 27, 1
    else:
        soil, rain, temp, dry = "dry", 0, 31, 7
    return {
        "p_24h_ge_25": min(1.0, storm * 0.9),
        "p_48h_ge_45": storm,
        "p_24h_ge_15": min(1.0, storm * 1.15),
        "toposequence": plot["land_class"],
        "soil_state": soil,
        "rain_mm_24_48": rain,
        "temp_c": temp,
        "consecutive_dry_days": dry,
        "dry_topsoil_days": dry,
        "ph": plot["ph"],
        "heavy_residue": False,
        "rainfed": True,
    }


def deterministic_reply(intent: str, calls: list[dict], language: str) -> str:
    by_name = {call["name"]: call["output"] for call in calls}
    hi = language.startswith("hi")
    if "compute_stcr_fertilizer" in by_name:
        fert = by_name["compute_stcr_fertilizer"]
        gate = by_name.get("check_urea_spray_window", {})
        if hi:
            text = (
                f"DAP ₹{fert['dap_total_inr']}, SSP ₹{fert['ssp_total_inr']}. "
                f"SSP par {fert['sulphur_kg']} kg gandhak aur {fert['calcium_kg']} kg calcium. "
                f"Chuna {fert['lime_bags']} bora. Urea gate: {gate.get('title', 'dekhain')}."
            )
        else:
            text = (
                f"DAP plan ₹{fert['dap_total_inr']}, SSP plan ₹{fert['ssp_total_inr']}. "
                f"SSP adds {fert['sulphur_kg']} kg sulphur and {fert['calcium_kg']} kg calcium. "
                f"Furrow lime {fert['lime_bags']} bags. Urea gate: {gate.get('title', 'check')}."
            )
    elif "evaluate_harvest_ev" in by_name:
        harvest = by_name["evaluate_harvest_ev"]
        text = (
            f"Ab kaaten: ₹{harvest['ev_now_inr']}. Intezaar: ₹{harvest['ev_wait_inr']}. "
            f"Surakshit ₹{harvest['protected_inr']}. Barish ka santulan {harvest['breakeven_pct']}%."
            if hi
            else f"Harvest now ₹{harvest['ev_now_inr']}. Wait ₹{harvest['ev_wait_inr']}. "
            f"Protected ₹{harvest['protected_inr']}. Breakeven storm chance {harvest['breakeven_pct']}%. "
            f"Dry on 200 GSM tirpal."
        )
    elif "recommend_crop_contingency" in by_name:
        crop = by_name["recommend_crop_contingency"]
        names = ", ".join(crop["cultivars"][:3])
        text = (
            f"{crop['scenario_label']}, {crop['primary_crop']}: {names}."
            if not hi
            else f"{crop['scenario_label']}: {names}. {crop.get('intercrop') or 'Intercrop upland plots.'}"
        )
    elif "verify_cibrc_chemical" in by_name:
        chemical = by_name["verify_cibrc_chemical"]["chemical"]
        if chemical["allowed"]:
            text = "Is product is not on the October 2026 ban list. Still start with the IPM step and read the label PHI."
        else:
            text = f"Mat khariden. {chemical['citation']} Pehle: {chemical['ipm_first'][0]}"
    elif "get_hyperlocal_weather" in by_name:
        risk = by_name["get_hyperlocal_weather"]["risk"]
        gate = by_name.get("check_urea_spray_window", {})
        p25 = risk.get("p_24h_ge_25")
        shown = "n/a" if p25 is None else f"{round(float(p25) * 100)}%"
        text = f"P(25 mm / 24h) {shown}. Urea gate: {gate.get('title', 'check')}."
    elif "compute_fao56_irrigation" in by_name:
        irr = by_name["compute_fao56_irrigation"]
        text = f"RAW {irr['raw_mm']} mm. Depletion {irr['next']['dr_mm'] if irr['next'] else 'n/a'} mm. {irr['next']['action'] if irr['next'] else ''}."
    else:
        text = "Plot kholen aur sawal seedha poochhein: khad, barish, katni, ya sichai." if hi else "Ask about fertilizer, rain, harvest, or irrigation for this plot."
    text = " ".join(text.split())
    if len(text) > 350:
        text = text[:347].rsplit(" ", 1)[0] + "..."
    return text


def _claude_json(schema: dict, user_text: str, effort: str = "low") -> dict | None:
    if demo_mock_enabled():
        return None
    payload = build_message_payload(
        model=HAIKU,
        user_content=user_text,
        schema=schema,
        effort=effort,
        thinking="between_tools",
        max_tokens=1024,
    )
    try:
        raw = create_message(payload)
        parsed = parse_message(raw)
    except Exception as exc:
        with _LOCK:
            _EVENTS.append({"model": HAIKU, "error": type(exc).__name__, "inr": 0})
        return None
    record_usage(HAIKU, parsed["usage"])
    return parsed["parsed_output"]


def answer(text: str, plot: dict | None = None, language: str = "hi", query_chemical: str | None = None) -> dict:
    context = _plot(plot)
    if query_chemical:
        context["query"] = query_chemical
    lexicon = map_lexicon(text)
    intent = detect_intent(text)
    routed = _claude_json(
        ROUTE_SCHEMA,
        f"Farmer text:\n{text}\n\nKnown lexicon hits:\n{lexicon}\n\nReturn only the intent and any extra lexicon rows.",
    )
    if routed and routed.get("intent") in {name for name, _ in INTENT_WORDS} | {"general"}:
        intent = routed["intent"]
        for row in routed.get("lexicon") or []:
            if row not in lexicon:
                lexicon.append(row)
    calls = run_tools(intent, context)
    draft = deterministic_reply(intent, calls, language)
    anchor = ""
    if calls:
        output = calls[0]["output"]
        for key in ("dap_total_inr", "ev_now_inr", "scenario_label"):
            if isinstance(output, dict) and key in output:
                anchor = str(output[key])
                break
        if calls[0]["name"] == "verify_cibrc_chemical":
            anchor = "Mat khariden" if not output["chemical"]["allowed"] else "IPM"
    polished = _claude_json(
        REPLY_SCHEMA,
        "Write the spoken reply in under 350 characters using only these tool results. "
        f"Language: {language}. Do not invent quantities.\n{calls}\nDraft: {draft}",
        effort="low",
    )
    reply = draft
    if polished and isinstance(polished.get("reply"), str):
        candidate = " ".join(polished["reply"].split())
        if len(candidate) <= 350 and (not anchor or anchor in candidate or anchor == "IPM"):
            reply = candidate
    return {
        "transcript": text,
        "lexicon": lexicon,
        "intent": intent,
        "tool_calls": calls,
        "reply": reply,
        "characters": len(reply),
        "within_350": len(reply) <= 350,
        "math": "deterministic_python",
        "telemetry": telemetry_snapshot(),
    }
