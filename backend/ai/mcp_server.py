"""Strict MCP tool surface for the eight agronomic engines."""

from __future__ import annotations

from mcp.server.mcpserver import MCPServer

from engines.cibrc_pest_engine import surveillance, verify_cibrc_chemical
from engines.crop_contingency_engine import recommend_crop_contingency
from engines.fao56_irrigation_engine import compute_fao56_irrigation
from engines.fertilizer_stcr_engine import compute_stcr_fertilizer
from engines.harvest_ev_engine import evaluate_harvest_ev
from engines.toposequence_engine import classify_toposequence
from engines.weather_engine import get_hyperlocal_weather
from engines.weather_gate_engine import check_urea_spray_window

server = MCPServer("KrishiDrishti")


def _strict(properties: dict, required: list[str]) -> dict:
    return {
        "type": "object",
        "additionalProperties": False,
        "properties": properties,
        "required": required,
    }


def _num():
    return {"type": "number"}


def _str():
    return {"type": "string"}


def _bool():
    return {"type": "boolean"}


TOOL_SCHEMAS = {
    "get_hyperlocal_weather": _strict({"lat": _num(), "lon": _num()}, ["lat", "lon"]),
    "classify_toposequence": _strict(
        {"land_class": _str(), "region": _str(), "specific_catchment_m": _num(), "slope_degrees": _num()},
        ["land_class"],
    ),
    "recommend_crop_contingency": _strict(
        {
            "onset_delay_weeks": _num(),
            "land_class": _str(),
            "region": _str(),
            "early_withdrawal": _bool(),
            "perishable_block_share": _num(),
        },
        ["onset_delay_weeks", "land_class"],
    ),
    "compute_stcr_fertilizer": _strict(
        {
            "area_value": _num(),
            "area_unit": _str(),
            "laggi": _str(),
            "crop": _str(),
            "target_yield_q_ha": _num(),
            "land_class": _str(),
            "ph": _num(),
            "n": _num(),
            "p": _num(),
            "k": _num(),
            "s": _num(),
            "b": _num(),
        },
        ["area_value", "area_unit", "crop", "ph", "n", "p", "k", "s", "b"],
    ),
    "check_urea_spray_window": _strict(
        {
            "p_24h_ge_25": _num(),
            "p_48h_ge_45": _num(),
            "p_24h_ge_15": _num(),
            "toposequence": _str(),
            "soil_state": _str(),
            "rain_mm_24_48": _num(),
            "temp_c": _num(),
            "consecutive_dry_days": _num(),
            "dry_topsoil_days": _num(),
            "ph": _num(),
            "heavy_residue": _bool(),
            "rainfed": _bool(),
        },
        ["p_24h_ge_25", "p_48h_ge_45", "p_24h_ge_15", "toposequence", "soil_state", "rain_mm_24_48", "temp_c", "ph"],
    ),
    "compute_fao56_irrigation": _strict(
        {"crop": _str(), "land_class": _str(), "et0_mm": _num(), "rain_mm": _num(), "p_rain_15mm_48h": _num(), "awd": _bool()},
        ["crop", "land_class"],
    ),
    "evaluate_harvest_ev": _strict(
        {"quintals": _num(), "price_per_qtl": _num(), "storm_probability": _num(), "crop": _str()},
        ["storm_probability"],
    ),
    "verify_cibrc_chemical": _strict(
        {"query": _str(), "crop": _str(), "state": _str(), "basmati": _bool()},
        ["query"],
    ),
}


def tool_manifest() -> list[dict]:
    descriptions = {
        "get_hyperlocal_weather": "15-day Open-Meteo forecast and ECMWF IFS ensemble probabilities on an H3 cell.",
        "classify_toposequence": "Topographic wetness index and Tanr / Baid / Don soil properties.",
        "recommend_crop_contingency": "ICAR-CRIDA contingency cell for the onset delay and land class.",
        "compute_stcr_fertilizer": "STCR-IPNS nutrients, FCO bags, lime, and boron.",
        "check_urea_spray_window": "48-hour urea gate.",
        "compute_fao56_irrigation": "FAO-56 root-zone depletion for one day repeated across a short horizon.",
        "evaluate_harvest_ev": "Harvest-now versus wait expected value.",
        "verify_cibrc_chemical": "CIBRC October 2026 legal block and IPM alternative.",
    }
    return [
        {"name": name, "description": descriptions[name], "inputSchema": schema}
        for name, schema in TOOL_SCHEMAS.items()
    ]


def call_tool(name: str, arguments: dict) -> dict:
    if name not in TOOL_SCHEMAS:
        raise KeyError(name)
    schema = TOOL_SCHEMAS[name]
    unknown = set(arguments) - set(schema["properties"])
    if unknown:
        raise ValueError(f"unexpected fields: {sorted(unknown)}")
    missing = [key for key in schema["required"] if key not in arguments]
    if missing:
        raise ValueError(f"missing fields: {missing}")
    return _DISPATCH[name](arguments)


def _weather(args: dict) -> dict:
    report = get_hyperlocal_weather(float(args["lat"]), float(args["lon"]))
    return {
        "h3_res6": report["h3_res6"],
        "source": report["source"],
        "stale": report["stale"],
        "member_count": report["member_count"],
        "risk": report["risk"],
        "staleness": report["staleness"],
    }


def _topo(args: dict) -> dict:
    return classify_toposequence(
        land_class=args.get("land_class"),
        region=args.get("region") or "jharkhand",
        specific_catchment_m=args.get("specific_catchment_m"),
        slope_degrees=args.get("slope_degrees"),
    )


def _crop(args: dict) -> dict:
    result = recommend_crop_contingency(
        onset_delay_weeks=float(args["onset_delay_weeks"]),
        land_class=args["land_class"],
        region=args.get("region") or "dhanbad",
        early_withdrawal=bool(args.get("early_withdrawal") or False),
        perishable_block_share=float(args.get("perishable_block_share") or 0),
    )
    return {
        "scenario_id": result["scenario_id"],
        "scenario_label": result["scenario_label"],
        "cultivars": result["cultivars"],
        "intercrop": result["intercrop"],
        "primary_crop": result["primary_crop"],
        "target_yield_q_ha": result["target_yield_q_ha"],
    }


def _fertilizer(args: dict) -> dict:
    shc = {
        "ph": args["ph"],
        "ec": 0.2,
        "oc": 0.4,
        "n": args["n"],
        "p": args["p"],
        "k": args["k"],
        "s": args["s"],
        "zn": 0.8,
        "b": args["b"],
        "fe": 10,
        "mn": 5,
        "cu": 0.6,
    }
    plan = compute_stcr_fertilizer(
        area_value=float(args["area_value"]),
        area_unit=args["area_unit"],
        laggi=args.get("laggi"),
        shc=shc,
        crop=args["crop"],
        target_yield_q_ha=float(args.get("target_yield_q_ha") or 45),
        land_class=args.get("land_class") or "Baid",
    )
    return {
        "dap_total_inr": plan["dap_plan"]["total_inr"],
        "ssp_total_inr": plan["ssp_plan"]["total_inr"],
        "sulphur_kg": plan["ssp_plan"]["sulphur_kg"],
        "calcium_kg": plan["ssp_plan"]["calcium_kg"],
        "lime_bags": plan["lime"]["bags_50kg"],
        "borax_kg": plan["boron"]["borax_kg"],
        "nutrients_kg_ha": plan["nutrients_kg_ha"],
    }


def _gate(args: dict) -> dict:
    return check_urea_spray_window(
        p_24h_ge_25=float(args["p_24h_ge_25"]),
        p_48h_ge_45=float(args["p_48h_ge_45"]),
        p_24h_ge_15=float(args["p_24h_ge_15"]),
        toposequence=args["toposequence"],
        soil_state=args["soil_state"],
        rain_mm_24_48=float(args["rain_mm_24_48"]),
        temp_c=float(args["temp_c"]),
        consecutive_dry_days=int(args.get("consecutive_dry_days") or 0),
        dry_topsoil_days=int(args.get("dry_topsoil_days") or 0),
        ph=float(args["ph"]),
        heavy_residue=bool(args.get("heavy_residue") or False),
        rainfed=bool(args.get("rainfed", True)),
    )


def _fao(args: dict) -> dict:
    daily = [{"et0_mm": float(args.get("et0_mm") or 4), "rain_mm": float(args.get("rain_mm") or 0)} for _ in range(7)]
    result = compute_fao56_irrigation(
        crop=args["crop"],
        land_class=args["land_class"],
        daily=daily,
        p_rain_15mm_48h=float(args.get("p_rain_15mm_48h") or 0),
        awd=bool(args.get("awd") or False),
    )
    return {"taw_mm": result["taw_mm"], "raw_mm": result["raw_mm"], "next": result["next"]}


def _harvest(args: dict) -> dict:
    result = evaluate_harvest_ev(
        quintals=float(args.get("quintals") or 27),
        price_per_qtl=float(args.get("price_per_qtl") or 2441),
        storm_probability=float(args["storm_probability"]),
        crop=args.get("crop") or "rice",
    )
    return {
        "ev_now_inr": result["ev_now_inr"],
        "ev_wait_inr": result["ev_wait_inr"],
        "protected_inr": result["protected_inr"],
        "breakeven_pct": result["breakeven_pct"],
        "decision": result["decision"],
    }


def _cibrc(args: dict) -> dict:
    chemical = verify_cibrc_chemical(
        args["query"],
        crop=args.get("crop") or "rice",
        state=args.get("state") or "Jharkhand",
        basmati=bool(args.get("basmati") or False),
    )
    risks = surveillance({"night_temp_c": 24, "rh": 70, "leaf_wetness_h": 2}, crop=args.get("crop") or "rice")
    return {"chemical": chemical, "highest_risk": risks["highest"]["pest"]}


_DISPATCH = {
    "get_hyperlocal_weather": _weather,
    "classify_toposequence": _topo,
    "recommend_crop_contingency": _crop,
    "compute_stcr_fertilizer": _fertilizer,
    "check_urea_spray_window": _gate,
    "compute_fao56_irrigation": _fao,
    "evaluate_harvest_ev": _harvest,
    "verify_cibrc_chemical": _cibrc,
}


@server.tool(name="get_hyperlocal_weather")
def mcp_weather(lat: float, lon: float) -> dict:
    """15-day Open-Meteo forecast and ECMWF ensemble probabilities on an H3 cell."""
    return _weather({"lat": lat, "lon": lon})


@server.tool(name="classify_toposequence")
def mcp_topo(land_class: str, region: str = "jharkhand") -> dict:
    """Tanr, Baid, and Don properties, or the regional name for the same tier."""
    return _topo({"land_class": land_class, "region": region})


@server.tool(name="recommend_crop_contingency")
def mcp_crop(onset_delay_weeks: float, land_class: str, region: str = "dhanbad", early_withdrawal: bool = False) -> dict:
    """ICAR-CRIDA cultivar recommendation for this onset and land class."""
    return _crop(
        {
            "onset_delay_weeks": onset_delay_weeks,
            "land_class": land_class,
            "region": region,
            "early_withdrawal": early_withdrawal,
        }
    )


@server.tool(name="compute_stcr_fertilizer")
def mcp_fertilizer(
    area_value: float,
    area_unit: str,
    crop: str,
    ph: float,
    n: float,
    p: float,
    k: float,
    s: float,
    b: float,
    land_class: str = "Baid",
    target_yield_q_ha: float = 45,
) -> dict:
    """STCR-IPNS kilograms, 45 kg urea bags, and 50 kg DAP, SSP, and MOP bags."""
    return _fertilizer(
        {
            "area_value": area_value,
            "area_unit": area_unit,
            "crop": crop,
            "ph": ph,
            "n": n,
            "p": p,
            "k": k,
            "s": s,
            "b": b,
            "land_class": land_class,
            "target_yield_q_ha": target_yield_q_ha,
        }
    )


@server.tool(name="check_urea_spray_window")
def mcp_gate(
    p_24h_ge_25: float,
    p_48h_ge_45: float,
    p_24h_ge_15: float,
    toposequence: str,
    soil_state: str,
    rain_mm_24_48: float,
    temp_c: float,
    ph: float,
    consecutive_dry_days: float = 0,
    dry_topsoil_days: float = 0,
    heavy_residue: bool = False,
    rainfed: bool = True,
) -> dict:
    """48-hour urea gate: green, amber, or red."""
    return _gate(
        {
            "p_24h_ge_25": p_24h_ge_25,
            "p_48h_ge_45": p_48h_ge_45,
            "p_24h_ge_15": p_24h_ge_15,
            "toposequence": toposequence,
            "soil_state": soil_state,
            "rain_mm_24_48": rain_mm_24_48,
            "temp_c": temp_c,
            "ph": ph,
            "consecutive_dry_days": consecutive_dry_days,
            "dry_topsoil_days": dry_topsoil_days,
            "heavy_residue": heavy_residue,
            "rainfed": rainfed,
        }
    )


@server.tool(name="compute_fao56_irrigation")
def mcp_fao(crop: str, land_class: str, et0_mm: float = 4, rain_mm: float = 0, p_rain_15mm_48h: float = 0, awd: bool = False) -> dict:
    """FAO-56 depletion, RAW, and the pump decision."""
    return _fao(
        {
            "crop": crop,
            "land_class": land_class,
            "et0_mm": et0_mm,
            "rain_mm": rain_mm,
            "p_rain_15mm_48h": p_rain_15mm_48h,
            "awd": awd,
        }
    )


@server.tool(name="evaluate_harvest_ev")
def mcp_harvest(storm_probability: float, quintals: float = 27, price_per_qtl: float = 2441, crop: str = "rice") -> dict:
    """Harvest-now versus wait expected value in rupees."""
    return _harvest(
        {"storm_probability": storm_probability, "quintals": quintals, "price_per_qtl": price_per_qtl, "crop": crop}
    )


@server.tool(name="verify_cibrc_chemical")
def mcp_cibrc(query: str, crop: str = "rice", state: str = "Jharkhand", basmati: bool = False) -> dict:
    """Block a banned molecule and return the IPM step first."""
    return _cibrc({"query": query, "crop": crop, "state": state, "basmati": basmati})
