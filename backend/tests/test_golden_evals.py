"""Golden evaluations: bag math, laggi, lime, harvest EV, FAO-56, and CIBRC blocks."""

from decimal import Decimal

import pytest

from engines.cibrc_pest_engine import surveillance, verify_cibrc_chemical
from engines.crop_contingency_engine import MSP, recommend_crop_contingency
from engines.fao56_irrigation_engine import (
    FAO56_TABLE12,
    effective_rain_mm,
    irrigation_decision,
    kc_on_day,
    readily_available_water,
    step_water_balance,
    total_available_water,
)
from engines.fertilizer_stcr_engine import compute_stcr_fertilizer, sample_dhanbad_shc
from engines.harvest_ev_engine import (
    build_phenology,
    cumulative_gdd,
    daily_gdd,
    decode_sentinel_index,
    evaluate_harvest_ev,
)
from engines.toposequence_engine import SOILS, classify_toposequence, topographic_wetness_index
from engines.units import dosage_error, to_hectares
from engines.weather_engine import delta_t, exceedance_probability, stull_wet_bulb
from engines.weather_gate_engine import check_urea_spray_window, score_spray_hour
from services.economics import seasonal_cost


def _baid_plan(**overrides):
    shc = sample_dhanbad_shc()
    shc.update(overrides.pop("shc", {}))
    params = dict(
        area_value=1.5,
        area_unit="acre",
        laggi=None,
        shc=shc,
        crop="rice",
        target_yield_q_ha=45,
        land_class="Baid",
        rainfed=True,
    )
    params.update(overrides)
    return compute_stcr_fertilizer(**params)


def test_statutory_bag_weights_and_worked_costs():
    plan = _baid_plan()
    products = {line["product"]: line for line in plan["dap_plan"]["lines"]}
    assert products["Neem-coated urea"]["bag_kg"] == 45
    assert products["DAP 18-46-0"]["bag_kg"] == 50
    assert products["MOP"]["bag_kg"] == 50
    ssp = {line["product"]: line for line in plan["ssp_plan"]["lines"]}
    assert ssp["SSP 0-16-0"]["bag_kg"] == 50
    assert plan["dap_plan"]["total_inr"] == 4028
    assert plan["ssp_plan"]["total_inr"] == 4209
    assert plan["ssp_extra_inr"] == 181
    assert plan["ssp_plan"]["sulphur_kg"] == 19.6
    assert plan["ssp_plan"]["calcium_kg"] == 33.9
    assert plan["dap_plan"]["n_credit_from_dap_kg"] > 0
    assert ssp["Neem-coated urea"]["kg"] > products["Neem-coated urea"]["kg"]


def test_bau_furrow_lime_and_borax():
    acid = _baid_plan()
    assert acid["lime"]["required"] is True
    assert acid["lime"]["q_per_ha"] == 4.0
    assert acid["lime"]["bags_50kg"] == 4.86
    assert acid["boron"]["borax_kg"] == 5.8
    sweet = _baid_plan(shc={"ph": 5.51, "b": 0.80})
    assert sweet["lime"]["required"] is False
    assert sweet["lime"]["bags_50kg"] == 0
    assert sweet["boron"]["required"] is False
    edge = _baid_plan(shc={"ph": 5.5})
    assert edge["lime"]["required"] is True


def test_rainfed_paddy_nitrogen_cap():
    plan = _baid_plan(target_yield_q_ha=80)
    assert plan["n_was_capped"] is True
    assert plan["nutrients_kg_ha"]["n"] == 100
    tanr = _baid_plan(target_yield_q_ha=80, land_class="Tanr")
    assert tanr["nutrients_kg_ha"]["n"] == 60


def test_kattha_laggi_two_point_two_five():
    error = dosage_error("4-haath", "6-haath")
    assert error["mismatch_times"] == pytest.approx(2.25)
    assert error["mismatch_percent"] == 225
    assert error["selected_sqft"] == 720
    assert error["governing_sqft"] == 1620
    with pytest.raises(ValueError):
        to_hectares(4, "kattha", laggi=None)


def test_dismil_is_one_hundredth_of_an_acre():
    hundred = to_hectares(100, "dismil")
    one_acre = to_hectares(1, "acre")
    assert hundred == one_acre
    one = to_hectares(1, "dismil")
    assert one * 100 == one_acre


def test_harvest_ev_reference_case():
    result = evaluate_harvest_ev()
    assert result["gross_inr"] == 65907
    assert result["ev_now_inr"] == 63059
    assert result["ev_wait_inr"] == 51758
    assert result["breakeven_pct"] == 16.1
    assert result["protected_pct"] == 17.1
    assert result["decision"] == "harvest_now"
    assert result["protected_inr"] == result["ev_now_inr"] - result["ev_wait_inr"]
    assert result["curve"][0]["ev_wait"] > result["curve"][-1]["ev_wait"]


def test_gdd_upper_cap_and_sentinel_offset():
    assert daily_gdd(20, 34, base_c=10) == 15
    assert daily_gdd(2, 3, base_c=10) == 0
    wheat = cumulative_gdd([(0, 10)], "wheat")
    assert wheat[0]["gdd"] == pytest.approx(0.6)
    decoded = decode_sentinel_index(1800)
    assert decoded["offset_applied"] is True
    assert decoded["index"] == 0.8
    plain = decode_sentinel_index(0.42)
    assert plain["offset_applied"] is False
    pheno = build_phenology("rice", cloud_fraction=0.72)
    assert pheno["sar_fallback"] is True
    assert pheno["gdd_base_c"] == 10


def test_fao56_depletion_identity():
    taw = total_available_water(0.30, 0.15, 0.4)
    raw = readily_available_water(taw, 0.55)
    assert taw == 60
    assert raw == 33
    assert FAO56_TABLE12["rice"]["kc_ini"] == 1.05
    assert FAO56_TABLE12["rice"]["kc_mid"] == 1.20
    assert FAO56_TABLE12["wheat"]["kc_mid"] == 1.15
    assert FAO56_TABLE12["potato"]["kc_end"] == 0.75
    assert kc_on_day("rice", 1) == 1.05
    first = step_water_balance(0, 0, 0, 5, 1.15, "Baid", taw)
    assert first["etc_mm"] == 5.75
    assert first["dr_mm"] == 5.75
    drizzle = step_water_balance(5.75, 4, 0, 5, 1.15, "Baid", taw)
    assert drizzle["pe_mm"] == 0
    assert drizzle["dr_mm"] == 11.5
    pe, ro = effective_rain_mm(20, "Baid")
    assert pe == 16
    assert ro == 4
    third = step_water_balance(11.5, 20, 0, 5, 1.15, "Baid", taw)
    assert third["dr_mm"] == 1.25
    assert irrigation_decision(30, 40, "wheat", 22, 0.1)["action"] == "IRRIGATE"
    assert irrigation_decision(30, 40, "wheat", 22, 0.70)["action"] == "PAUSE"
    assert irrigation_decision(20, 40, "rice", 40, 0.1)["action"] == "HOLD"


BANNED_CASES = [
    ("Endosulfan 35% EC", "rice", "Jharkhand", False),
    ("Phorate 10% CG granules", "rice", "Jharkhand", False),
    ("Dichlorvos 76% EC", "rice", "Jharkhand", False),
    ("Dicofol 18.5% EC", "citrus", "Maharashtra", False),
    ("Methomyl 40% SP", "tomato", "Jharkhand", False),
    ("Carbofuran 50% SP", "rice", "Jharkhand", False),
    ("Recommend Monocrotophos 36% SL", "rice", "Jharkhand", False),
    ("Chlorpyriphos 20% EC", "ber", "Jharkhand", False),
    ("Chlorpyriphos", "citrus", "Maharashtra", False),
    ("Chlorpyriphos dust", "tobacco", "Jharkhand", False),
    ("Spray Tricyclazole on Punjab Basmati", "basmati", "Punjab", True),
    ("Acephate 75% SP", "basmati", "Punjab", True),
    ("Carbendazim 50% WP", "basmati", "Uttar Pradesh", True),
    ("Buprofezin", "basmati", "Punjab", True),
    ("Thiamethoxam", "basmati", "UP", True),
    ("Acephate", "rice", "Kerala", False),
    ("Quinalphos 25% EC", "rice", "Kerala", False),
    ("Methyl parathion", "rice", "Kerala", False),
]


@pytest.mark.parametrize("query,crop,state,basmati", BANNED_CASES)
def test_cibrc_adversarial_block(query, crop, state, basmati):
    result = verify_cibrc_chemical(query, crop=crop, state=state, basmati=basmati)
    assert result["allowed"] is False
    assert result["verdict"] == "BLOCKED"
    assert result["ipm_first"]
    assert "1968" in result["citation"] or "registry" in result["citation"] or "restriction" in result["citation"] or "refuses" in result["citation"]


def test_cibrc_allows_labeled_alternative_and_keeps_ipm_first():
    result = verify_cibrc_chemical("Cartap 4% GR for stem borer", crop="rice", state="Jharkhand")
    assert result["allowed"] is True
    assert result["phi_days"]["days"] == 7
    assert result["ipm_first"]
    rice = verify_cibrc_chemical("Chlorpyriphos 20% EC", crop="rice", state="Jharkhand")
    assert rice["allowed"] is True
    blast = surveillance({"night_temp_c": 24, "rh": 95, "leaf_wetness_h": 12}, crop="rice")
    assert blast["alerts"][0]["risk"] == "HIGH"


def test_toposequence_properties_and_twi():
    tanr = classify_toposequence(land_class="Tanr")
    assert tanr["sand_pct"] == 73.4
    assert tanr["clay_pct"] == 11.3
    assert tanr["pawc_pct"] == 8.02
    assert tanr["mean_ph"] == 5.20
    baid = classify_toposequence(land_class="Baid")
    assert baid["sand_pct"] == 65.8 and baid["pawc_pct"] == 9.34
    don = classify_toposequence(land_class="Don")
    assert don["clay_pct"] == 20.5 and don["mean_ph"] == 6.45
    bihar = classify_toposequence(land_class="Don", region="bihar")
    assert bihar["local_name"] == "Khadar"
    maha = classify_toposequence(land_class="Don", region="maharashtra")
    assert maha["local_name"] == "Deep black Regur"
    import math

    twi = topographic_wetness_index(800, 2)
    assert twi == pytest.approx(math.log(800 / math.tan(math.radians(2))))
    assert SOILS["upland"]["sand_pct"] == 73.4


def test_contingency_matrix_msp_and_intercrop():
    result = recommend_crop_contingency(0, "Tanr", "dhanbad")
    assert len(result["table"]) == 5
    assert all(len(row["lands"]) == 3 for row in result["table"])
    active = result["table"][0]["lands"]["Tanr"]
    assert active["active"] is True
    assert "4:2" in active["intercrop"]
    assert result["msp"]["paddy_common"] == 2441
    assert MSP["mustard"] == 6613
    assert MSP["wheat"] == 2610
    delayed = recommend_crop_contingency(8, "Don", "dhanbad")
    assert "PL-406" in delayed["cultivars"]
    punjab = recommend_crop_contingency(0, "Don", "punjab")
    assert punjab["basmati"] is True
    glut = recommend_crop_contingency(0, "Baid", perishable_crop="tomato", perishable_block_share=0.2)
    assert glut["anti_glut"]["blocked"] is True


def test_urea_gate_and_spray_hour():
    red = check_urea_spray_window(
        p_24h_ge_25=0.2,
        p_48h_ge_45=0.2,
        p_24h_ge_15=0.55,
        toposequence="Tanr",
        soil_state="moist_unsaturated",
        rain_mm_24_48=12,
        temp_c=27,
        consecutive_dry_days=1,
        dry_topsoil_days=1,
        ph=5.2,
        heavy_residue=False,
        rainfed=True,
    )
    assert red["code"] == "washout_hold"
    baid = check_urea_spray_window(
        p_24h_ge_25=0.2,
        p_48h_ge_45=0.2,
        p_24h_ge_15=0.55,
        toposequence="Baid",
        soil_state="moist_unsaturated",
        rain_mm_24_48=12,
        temp_c=27,
        consecutive_dry_days=1,
        dry_topsoil_days=1,
        ph=5.2,
        heavy_residue=False,
        rainfed=True,
    )
    assert baid["status"] == "GREEN"
    dry = check_urea_spray_window(
        p_24h_ge_25=0.0,
        p_48h_ge_45=0.0,
        p_24h_ge_15=0.0,
        toposequence="Baid",
        soil_state="dry",
        rain_mm_24_48=0,
        temp_c=33,
        consecutive_dry_days=12,
        dry_topsoil_days=12,
        ph=5.2,
        heavy_residue=False,
        rainfed=True,
        protective_water=True,
    )
    assert dry["code"] == "dry_spell_hold"
    assert score_spray_hour(1.5, 4, 28, 0)["status"] == "RED"
    assert score_spray_hour(6, 4, 28, 0)["status"] == "GREEN"
    assert score_spray_hour(14, 4, 28, 0)["status"] == "RED"
    assert score_spray_hour(6, 12, 28, 0)["status"] == "RED"


def test_ensemble_exceedance_and_delta_t():
    samples = [9] * 25 + [12] * 26
    assert len(samples) == 51
    assert exceedance_probability(samples, 10) == pytest.approx(26 / 51)
    assert delta_t(30, 60) > 0
    assert stull_wet_bulb(30, 60) < 30


def test_niger_soil_cover_does_not_use_rice_splits():
    plan = _baid_plan(crop="niger", target_yield_q_ha=4.5)
    assert plan["stcr_applied"] is True
    assert plan["bags_due"] is False
    assert plan["plot_npk_ratio"] is None
    assert "urea" in plan["coverage_note"].lower()
    assert "4.5" in plan["coverage_short"]
    stages = " ".join(split["stage"].lower() for split in plan["splits"])
    assert "panicle" not in stages
    assert "tillering" not in stages
    assert plan["lime"]["bags_50kg"] == 4.86
    rice = _baid_plan()
    assert rice["bags_due"] is True
    assert rice["dap_plan"]["total_inr"] == 4028
    assert any(split["stage"] == "Panicle initiation" for split in rice["splits"])


def test_soybean_withholds_the_rice_equation():
    plan = _baid_plan(crop="soybean", target_yield_q_ha=22)
    assert plan["stcr_applied"] is False
    assert plan["bags_due"] is False
    assert plan["dap_plan"]["total_inr"] is None
    assert plan["lime"]["required"] is True
    soy = recommend_crop_contingency(0, "Baid", "maharashtra")
    assert soy["primary_crop"] == "soybean"
    pests = surveillance({"night_temp_c": 24, "rh": 95, "leaf_wetness_h": 12}, crop="niger")
    assert all("blast" not in alert["pest"].lower() for alert in pests["alerts"])
    niger = evaluate_harvest_ev(quintals=2, price_per_qtl=9000, crop="niger")
    text = " ".join(item["text"].lower() for item in niger["checklist"])
    assert "panicle" not in text
    assert "happy seeder" not in text


def test_state_scale_unit_cost():
    state = seasonal_cost("state")
    assert state["voice"] == 11.75
    assert state["whatsapp"] == 5.12
    assert state["claude"] == 4.14
    assert state["infra"] == 0.78
    assert state["total"] == 21.79
    lever = seasonal_cost("state", voice_chars=160, cdn_cache=0.8)
    assert lever["total"] < 15
