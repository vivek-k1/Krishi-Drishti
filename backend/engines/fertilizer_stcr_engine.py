"""ICAR-AICRP STCR-IPNS target-yield fertilizer math and FCO bag conversion.

Rice coefficients are the BI-4 / Ranchi-series linear form used for the worked
1.5-acre Dhanbad Baid paddy case. Other crops use the same equation shape with
their own coefficients. Nitrogen, phosphate and potash are never estimated by a model.
"""

from __future__ import annotations

from decimal import Decimal, ROUND_HALF_UP

from .units import convert_area, to_hectares

D = Decimal

UREA_BAG_KG = D("45")
UREA_N = D("0.46")
OTHER_BAG_KG = D("50")
DAP_N = D("0.18")
DAP_P = D("0.46")
SSP_P = D("0.16")
SSP_S = D("0.11")
SSP_CA = D("0.19")
MOP_K = D("0.60")
BORAX_B = D("0.105")

PRICE = {
    "urea": D("266.50"),
    "dap": D("1350"),
    "ssp": D("480"),
    "mop": D("1700"),
}

# FN = a*T - b*SN - c*ON, T in q/ha, soil and FYM nutrients in kg/ha.
EQUATIONS = {
    "rice": {"n": (D("4.00"), D("0.40"), D("0.65")), "p": (D("1.55"), D("1.05"), D("0.45")), "k": (D("2.00"), D("0.25"), D("0.48"))},
    "wheat": {"n": (D("3.20"), D("0.35"), D("0.50")), "p": (D("1.80"), D("1.10"), D("0.40")), "k": (D("2.20"), D("0.22"), D("0.40"))},
    "maize": {"n": (D("4.20"), D("0.38"), D("0.55")), "p": (D("1.70"), D("1.00"), D("0.40")), "k": (D("2.10"), D("0.24"), D("0.42"))},
    "ragi": {"n": (D("2.40"), D("0.30"), D("0.40")), "p": (D("1.10"), D("0.80"), D("0.30")), "k": (D("1.40"), D("0.18"), D("0.30"))},
    "pigeonpea": {"n": (D("2.10"), D("0.28"), D("0.35")), "p": (D("1.60"), D("0.90"), D("0.35")), "k": (D("1.80"), D("0.20"), D("0.35"))},
    "urad": {"n": (D("1.60"), D("0.22"), D("0.30")), "p": (D("1.40"), D("0.85"), D("0.30")), "k": (D("1.20"), D("0.16"), D("0.25"))},
    "moong": {"n": (D("1.60"), D("0.22"), D("0.30")), "p": (D("1.40"), D("0.85"), D("0.30")), "k": (D("1.20"), D("0.16"), D("0.25"))},
    "niger": {"n": (D("1.80"), D("0.25"), D("0.30")), "p": (D("1.20"), D("0.70"), D("0.25")), "k": (D("1.00"), D("0.15"), D("0.20"))},
    "mustard": {"n": (D("3.40"), D("0.32"), D("0.45")), "p": (D("1.70"), D("0.95"), D("0.35")), "k": (D("2.40"), D("0.22"), D("0.40"))},
    "lentil": {"n": (D("1.70"), D("0.24"), D("0.30")), "p": (D("1.50"), D("0.90"), D("0.30")), "k": (D("1.30"), D("0.16"), D("0.25"))},
    "gram": {"n": (D("1.80"), D("0.24"), D("0.30")), "p": (D("1.60"), D("0.90"), D("0.30")), "k": (D("1.40"), D("0.16"), D("0.25"))},
    "horsegram": {"n": (D("1.20"), D("0.18"), D("0.20")), "p": (D("1.00"), D("0.60"), D("0.20")), "k": (D("0.80"), D("0.12"), D("0.15"))},
}

RICE_N_CAP = {"Tanr": D("60"), "Baid": D("100"), "Don": D("120")}
OILSEEDS_PULSES = {"pigeonpea", "urad", "moong", "niger", "mustard", "lentil", "gram", "horsegram", "groundnut", "sesamum"}

NATIONAL_NPK_SKEW = {"n": 11.8, "p2o5": 4.6, "k2o": 1.0, "label": "11.8 : 4.6 : 1"}


def sample_dhanbad_shc() -> dict:
    """Worked Baid plot. P and K are the soil tests that close the STCR case."""
    return {
        "ph": 5.20,
        "ec": 0.22,
        "oc": 0.45,
        "n": 200.0,
        "p": 21.70,
        "k": 160.36,
        "s": 8.4,
        "zn": 0.80,
        "b": 0.32,
        "fe": 12.0,
        "mn": 6.4,
        "cu": 0.80,
        "source": "sample_dhanbad_baid",
    }


def _rupee(amount: Decimal) -> int:
    return int(amount.quantize(D("1"), rounding=ROUND_HALF_UP))


def _dec(amount: Decimal, places: str) -> float:
    return float(amount.quantize(D(places), rounding=ROUND_HALF_UP))


def _nutrient(coeff: tuple[Decimal, Decimal, Decimal], target_q_ha: Decimal, soil: Decimal, organic: Decimal) -> Decimal:
    a, b, c = coeff
    return a * target_q_ha - b * soil - c * organic


def _splits(crop_key: str, bags_due: bool) -> list[dict]:
    if not bags_due:
        return [
            {
                "stage": "No nitrogen split",
                "dat": 0,
                "n_fraction": 0,
                "also": "The soil test covers this target, so nitrogen is not staged.",
            }
        ]
    if crop_key == "wheat":
        return [
            {"stage": "Basal", "dat": 0, "n_fraction": 0.50, "also": "Full P2O5 and K2O"},
            {"stage": "Crown-root initiation", "dat": 21, "n_fraction": 0.25, "also": "Weather-gate this topdressing"},
            {"stage": "Late tillering", "dat": 45, "n_fraction": 0.25, "also": "Weather-gate this topdressing"},
        ]
    if crop_key == "maize":
        return [
            {"stage": "Basal", "dat": 0, "n_fraction": 0.33, "also": "Full P2O5 and K2O"},
            {"stage": "Knee high", "dat": 25, "n_fraction": 0.33, "also": "Weather-gate this topdressing"},
            {"stage": "Tasseling", "dat": 45, "n_fraction": 0.34, "also": "Weather-gate this topdressing"},
        ]
    if crop_key in {"pigeonpea", "urad", "moong", "lentil", "gram", "horsegram"}:
        return [
            {"stage": "Basal", "dat": 0, "n_fraction": 1.0, "also": "Starter nitrogen with full P2O5 and K2O at sowing."},
        ]
    if crop_key in {"niger", "mustard"}:
        return [
            {"stage": "Basal", "dat": 0, "n_fraction": 0.50, "also": "Full P2O5 and K2O"},
            {"stage": "Flowering", "dat": 30, "n_fraction": 0.50, "also": "Weather-gate this topdressing"},
        ]
    if crop_key == "rice":
        return [
            {"stage": "Basal", "dat": 0, "n_fraction": 0.50, "also": "Full P2O5 and K2O"},
            {"stage": "Active tillering", "dat": 25, "n_fraction": 0.25, "also": "Weather-gate this topdressing"},
            {"stage": "Panicle initiation", "dat": 50, "n_fraction": 0.25, "also": "Weather-gate this topdressing"},
        ]
    return [{"stage": "Basal", "dat": 0, "n_fraction": 1.0, "also": "Full dose at sowing."}]


def _lime_and_boron(shc: dict, area_ha: Decimal) -> tuple[dict, dict]:
    ph = D(str(shc["ph"]))
    lime = ph <= D("5.5")
    lime_kg = (D("400") * area_ha) if lime else D("0")
    lime_bags = lime_kg / OTHER_BAG_KG
    boron = D(str(shc.get("b", 1)))
    if boron < D("0.30"):
        b_rate = D("1.5")
    elif boron < D("0.50"):
        b_rate = D("1.0")
    else:
        b_rate = D("0")
    borax_kg = (b_rate / BORAX_B) * area_ha if b_rate else D("0")
    lime_row = {
        "required": lime,
        "source": "soil_card",
        "placement": "BAU Ranchi furrow lime, 4.0 q/ha in the seed furrow at sowing",
        "q_per_ha": 4.0 if lime else 0,
        "bags_50kg": _dec(lime_bags, "0.01"),
        "kg": _dec(lime_kg, "0.1"),
    }
    boron_row = {
        "required": b_rate > 0,
        "source": "soil_card",
        "b_kg_ha": float(b_rate),
        "borax_kg": _dec(borax_kg, "0.1"),
        "note": "Borax at 10.5% B" if b_rate else "Soil boron is at or above 0.50 mg/kg",
    }
    return lime_row, boron_row


def compute_stcr_fertilizer(
    area_value: float,
    area_unit: str,
    laggi: str | None,
    shc: dict,
    crop: str = "rice",
    target_yield_q_ha: float = 45,
    land_class: str = "Baid",
    rainfed: bool = True,
    fym_n_kg_ha: float = 0,
    fym_p_kg_ha: float = 0,
    fym_k_kg_ha: float = 0,
    governing_laggi: str = "6-haath",
) -> dict:
    crop_key = crop.strip().lower()
    area_ha = to_hectares(area_value, area_unit, laggi)
    area_meta = convert_area(area_value, area_unit, laggi, governing_laggi)
    lime_row, boron_row = _lime_and_boron(shc, area_ha)
    if crop_key not in EQUATIONS:
        note = (
            f"No STCR equation is loaded for {crop_key}. Urea, DAP, SSP, and MOP bags are withheld. "
            "The rice equation is not used in their place. Lime and boron still follow the soil card."
        )
        note_hi = "इस फसल का एसटीसीआर समीकरण नहीं है। यूरिया, डीएपी, एसएसपी और एमओपी की बोरियाँ नहीं दिखाई जातीं। धान का समीकरण नहीं लगाया गया। चूना और बोरॉन मिट्टी कार्ड से हैं।"
        return {
            "crop": crop_key,
            "stcr_applied": False,
            "bags_due": False,
            "coverage_note": note,
            "coverage_note_hi": note_hi,
            "coverage_short": f"No bag count for {crop_key}.",
            "coverage_short_hi": "इस फसल की बोरी नहीं दिखाई जाती।",
            "target_yield_q_ha": float(target_yield_q_ha),
            "area": area_meta,
            "nutrients_kg_ha": {"n": None, "p2o5": None, "k2o": None},
            "nutrients_kg_plot": {"n": None, "p2o5": None, "k2o": None},
            "n_cap_kg_ha": None,
            "n_was_capped": False,
            "compare_dap_ssp": False,
            "dap_plan": {"lines": [], "n_credit_from_dap_kg": 0, "total_inr": None},
            "ssp_plan": {"lines": [], "sulphur_kg": 0, "calcium_kg": 0, "total_inr": None},
            "ssp_extra_inr": None,
            "lime": lime_row,
            "boron": boron_row,
            "plot_npk_ratio": None,
            "national_npk_skew": NATIONAL_NPK_SKEW,
            "prices_inr": {"urea_45kg": 266.50, "dap_50kg": 1350, "ssp_50kg": 480, "mop_50kg": 1700, "npk_12_32_16_bag_kg": 50},
            "splits": [],
        }
    eq = EQUATIONS[crop_key]

    T = D(str(target_yield_q_ha))
    sn, sp, sk = D(str(shc["n"])), D(str(shc["p"])), D(str(shc["k"]))
    on, op, ok = D(str(fym_n_kg_ha)), D(str(fym_p_kg_ha)), D(str(fym_k_kg_ha))
    fn = max(D("0"), _nutrient(eq["n"], T, sn, on))
    fp = max(D("0"), _nutrient(eq["p"], T, sp, op))
    fk = max(D("0"), _nutrient(eq["k"], T, sk, ok))

    n_cap = None
    if crop_key == "rice" and rainfed:
        n_cap = RICE_N_CAP.get(land_class, D("100"))
        fn = min(fn, n_cap)

    n_kg = fn * area_ha
    p_kg = fp * area_ha
    k_kg = fk * area_ha

    dap_kg = p_kg / DAP_P if DAP_P else D("0")
    n_from_dap = dap_kg * DAP_N
    urea_dap_kg = max(D("0"), n_kg - n_from_dap) / UREA_N
    mop_kg = k_kg / MOP_K if MOP_K else D("0")

    ssp_kg = p_kg / SSP_P if SSP_P else D("0")
    urea_ssp_kg = n_kg / UREA_N
    sulphur_kg = ssp_kg * SSP_S
    calcium_kg = ssp_kg * SSP_CA

    def bags(kg: Decimal, bag: Decimal) -> Decimal:
        return kg / bag

    dap_cost = bags(dap_kg, OTHER_BAG_KG) * PRICE["dap"]
    ssp_cost = bags(ssp_kg, OTHER_BAG_KG) * PRICE["ssp"]
    mop_cost = bags(mop_kg, OTHER_BAG_KG) * PRICE["mop"]
    urea_cost_dap = bags(urea_dap_kg, UREA_BAG_KG) * PRICE["urea"]
    urea_cost_ssp = bags(urea_ssp_kg, UREA_BAG_KG) * PRICE["urea"]
    cost_dap = urea_cost_dap + dap_cost + mop_cost
    cost_ssp = urea_cost_ssp + ssp_cost + mop_cost

    sulphur = D(str(shc.get("s", 20)))
    compare_ssp = sulphur < D("10") or crop_key in OILSEEDS_PULSES

    def line(name: str, kg: Decimal, bag_kg: Decimal, price: Decimal) -> dict:
        n_bags = bags(kg, bag_kg)
        return {
            "product": name,
            "kg": _dec(kg, "0.01"),
            "bag_kg": int(bag_kg),
            "bags": _dec(n_bags, "0.01"),
            "bags_to_buy": int(n_bags.to_integral_value(rounding=ROUND_HALF_UP)) if n_bags > 0 else 0,
            "cost_inr": _rupee(n_bags * price),
        }

    # Purchase suggestion rounds half up for the count shown beside the exact pro-rata bags.
    # Statutory cost uses exact kilograms so the worked case stays on ₹4,028 / ₹4,209.
    bags_due = (n_kg + p_kg + k_kg) > D("0.05")
    if bags_due:
        note = ""
        note_hi = ""
        short = ""
        short_hi = ""
    else:
        note = (
            f"The {crop_key} target of {float(T)} q/ha is already covered by this soil test "
            f"(N {shc['n']}, P {shc['p']}, K {shc['k']} kg/ha). No urea, DAP, SSP, or MOP bag is due. "
            "Lime and boron below are soil-card corrections, not a crop dose."
        )
        note_hi = (
            f"{crop_key} का लक्ष्य {float(T)} क्विंटल/हेक्टेयर इस मिट्टी जाँच से पूरा है। "
            "यूरिया, डीएपी, एसएसपी या एमओपी की बोरी नहीं बनती। चूना और बोरॉन मिट्टी कार्ड से हैं, फसल की खुराक नहीं।"
        )
        short = f"No NPK bags. Soil test covers {float(T)} q/ha."
        short_hi = f"एनपीके बोरी नहीं। मिट्टी जाँच {float(T)} क्विंटल/हेक्टेयर पूरा करती है।"
    ratio_k = fk if fk > 0 else D("1")
    return {
        "crop": crop_key,
        "stcr_applied": True,
        "bags_due": bags_due,
        "coverage_note": note,
        "coverage_note_hi": note_hi,
        "coverage_short": short,
        "coverage_short_hi": short_hi,
        "target_yield_q_ha": float(T),
        "area": area_meta,
        "nutrients_kg_ha": {"n": _dec(fn, "0.01"), "p2o5": _dec(fp, "0.01"), "k2o": _dec(fk, "0.01")},
        "nutrients_kg_plot": {"n": _dec(n_kg, "0.01"), "p2o5": _dec(p_kg, "0.01"), "k2o": _dec(k_kg, "0.01")},
        "n_cap_kg_ha": None if n_cap is None else float(n_cap),
        "n_was_capped": bool(n_cap is not None and _nutrient(eq["n"], T, sn, on) > n_cap),
        "compare_dap_ssp": compare_ssp,
        "dap_plan": {
            "lines": [
                line("Neem-coated urea", urea_dap_kg, UREA_BAG_KG, PRICE["urea"]),
                line("DAP 18-46-0", dap_kg, OTHER_BAG_KG, PRICE["dap"]),
                line("MOP", mop_kg, OTHER_BAG_KG, PRICE["mop"]),
            ],
            "n_credit_from_dap_kg": _dec(n_from_dap, "0.01"),
            "total_inr": _rupee(cost_dap),
        },
        "ssp_plan": {
            "lines": [
                line("Neem-coated urea", urea_ssp_kg, UREA_BAG_KG, PRICE["urea"]),
                line("SSP 0-16-0", ssp_kg, OTHER_BAG_KG, PRICE["ssp"]),
                line("MOP", mop_kg, OTHER_BAG_KG, PRICE["mop"]),
            ],
            "sulphur_kg": _dec(sulphur_kg, "0.1"),
            "calcium_kg": _dec(calcium_kg, "0.1"),
            "total_inr": _rupee(cost_ssp),
        },
        "ssp_extra_inr": _rupee(cost_ssp) - _rupee(cost_dap),
        "lime": lime_row,
        "boron": boron_row,
        "plot_npk_ratio": None
        if not bags_due
        else {
            "n": _dec(fn / ratio_k, "0.01"),
            "p2o5": _dec(fp / ratio_k, "0.01"),
            "k2o": 1.0,
        },
        "national_npk_skew": NATIONAL_NPK_SKEW,
        "prices_inr": {"urea_45kg": 266.50, "dap_50kg": 1350, "ssp_50kg": 480, "mop_50kg": 1700, "npk_12_32_16_bag_kg": 50},
        "splits": _splits(crop_key, bags_due),
    }
