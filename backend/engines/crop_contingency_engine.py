"""ICAR-CRIDA contingency matrices. Dhanbad BI-4 is fully specified; Punjab VI and Maharashtra IX are scale templates."""

from __future__ import annotations

from decimal import Decimal, ROUND_HALF_UP

from .units import HA_PER_ACRE

D = Decimal

MSP = {
    "paddy_common": 2441,
    "paddy_grade_a": 2461,
    "maize": 2410,
    "ragi": 5205,
    "arhar": 8450,
    "moong": 8780,
    "urad": 8200,
    "groundnut": 7517,
    "sesamum": 10346,
    "nigerseed": 10052,
    "wheat": 2610,
    "gram": 5958,
    "lentil": 7390,
    "mustard": 6613,
}

MSP_SEASON = {
    "paddy_common": "2026-27 Kharif",
    "paddy_grade_a": "2026-27 Kharif",
    "maize": "2026-27 Kharif",
    "ragi": "2026-27 Kharif",
    "arhar": "2026-27 Kharif",
    "moong": "2026-27 Kharif",
    "urad": "2026-27 Kharif",
    "groundnut": "2026-27 Kharif",
    "sesamum": "2026-27 Kharif",
    "nigerseed": "2026-27 Kharif",
    "wheat": "2027-28 Rabi",
    "gram": "2027-28 Rabi",
    "lentil": "2027-28 Rabi",
    "mustard": "2027-28 Rabi",
}

# Share of MSP a farmer can actually expect where PACS/NAFED buying is patchy.
MANDI_FACTOR = {
    "paddy_common": 0.94,
    "paddy_grade_a": 0.95,
    "maize": 0.86,
    "ragi": 0.78,
    "arhar": 0.88,
    "moong": 0.85,
    "urad": 0.85,
    "groundnut": 0.90,
    "sesamum": 0.82,
    "nigerseed": 0.75,
    "wheat": 0.93,
    "gram": 0.84,
    "lentil": 0.86,
    "mustard": 0.90,
}

PERISHABLES = {"tomato", "cauliflower", "brinjal", "cabbage", "chilli", "okra"}
ANTI_GLUT_CAP = 0.08

SCENARIOS = [
    {"id": "normal", "label": "Normal 2nd wk June", "min_weeks": 0, "max_weeks": 1},
    {"id": "delay_2_4", "label": "2–4 wk delay", "min_weeks": 2, "max_weeks": 4},
    {"id": "delay_6", "label": "6 wk delay", "min_weeks": 5, "max_weeks": 6},
    {"id": "delay_8", "label": "8 wk delay", "min_weeks": 7, "max_weeks": 8},
    {"id": "early_withdrawal", "label": "Early Withdrawal / Early Rabi", "min_weeks": None, "max_weeks": None},
]

LANDS = ("Tanr", "Baid", "Don")


def _cell(system, cultivars, components, cost, intercrop=None, perishable=False, basmati=False, note=""):
    return {
        "system": system,
        "cultivars": cultivars,
        "components": components,
        "cost_ha": cost,
        "intercrop": intercrop,
        "perishable": perishable,
        "basmati": basmati,
        "note": note,
    }


def _c(crop, fraction, yield_q_ha, msp):
    return {"crop": crop, "fraction": fraction, "yield_q_ha": yield_q_ha, "msp": msp}


# fraction is the share of the field. yield_q_ha is the yield on that share.
DHANBAD = {
    "normal": {
        "Tanr": _cell(
            "4:2 finger millet + pigeonpea",
            ["A-404 / GPU ragi", "Birsa Arhar-1"],
            [_c("ragi", "4/6", 18, "ragi"), _c("arhar", "2/6", 12, "arhar")],
            22000,
            intercrop="4:2 Finger millet + Pigeonpea",
            note="Rainfed upland stays intercropped. Vandana is the sole-rice fallback, not the default.",
        ),
        "Baid": _cell(
            "Transplanted medium rice",
            ["Sahbhagi", "Naveen"],
            [_c("paddy", 1, 42, "paddy_common")],
            34000,
            note="Bunded Baid. Sahbhagi if the monsoon looks uneven.",
        ),
        "Don": _cell(
            "Long-duration lowland rice",
            ["MTU-7029", "IR-64"],
            [_c("paddy", 1, 50, "paddy_common")],
            36000,
            note="Don holds water. MTU-7029 only when the second week of June is real.",
        ),
    },
    "delay_2_4": {
        "Tanr": _cell(
            "Direct-seeded short rice with short pigeonpea",
            ["Vandana", "Birsa Vikas Dhan-109", "UPAS-120"],
            [_c("paddy", "4/6", 26, "paddy_common"), _c("arhar", "2/6", 8, "arhar")],
            24000,
            intercrop="Pigeonpea (UPAS-120) + upland rice",
            note="Drop Birsa Arhar-1. UPAS-120 still finishes. Blackgram can replace the rice row.",
        ),
        "Baid": _cell(
            "Drought-tolerant transplanted rice",
            ["Sahbhagi", "Naveen"],
            [_c("paddy", 1, 38, "paddy_common")],
            33000,
        ),
        "Don": _cell(
            "Medium-duration rice instead of Swarna",
            ["IR-64", "Naveen"],
            [_c("paddy", 1, 44, "paddy_common")],
            34000,
            note="Do not keep MTU-7029 once the delay crosses three weeks.",
        ),
    },
    "delay_6": {
        "Tanr": _cell(
            "Niger on the upland; no medium rice",
            ["Birsa Niger-1", "Kanke Safed"],
            [_c("niger", 1, 4.5, "nigerseed")],
            14000,
            note="Horsegram (Birsa Kulthi-1) is the non-MSP partner if seed is already in the village. No statutory horsegram MSP is applied.",
        ),
        "Baid": _cell(
            "Short blackgram",
            ["Urad, local improved"],
            [_c("urad", 1, 8, "urad")],
            18000,
            intercrop="Pigeonpea + Blackgram only if UPAS-120 seed is already sown",
        ),
        "Don": _cell(
            "Short-duration rice if seedlings exist",
            ["Naveen", "IR-64"],
            [_c("paddy", 1, 32, "paddy_common")],
            30000,
            note="If the nursery was not sown, skip rice and prepare PL-406.",
        ),
    },
    "delay_8": {
        "Tanr": _cell(
            "Niger only",
            ["Kanke Safed", "Birsa Niger-1"],
            [_c("niger", 1, 4, "nigerseed")],
            14000,
            note="Eight weeks late is not a rice season on Tanr.",
        ),
        "Baid": _cell(
            "Catch blackgram, then Shivani mustard",
            ["Urad", "Shivani"],
            [_c("urad", 1, 6, "urad")],
            18000,
            note="Plan Shivani mustard on the same field once the catch crop is off.",
        ),
        "Don": _cell(
            "Skip long rice; set up lentil or late wheat",
            ["PL-406", "DBW-173", "HD-3059"],
            [_c("lentil", 1, 10, "lentil")],
            18000,
            note="Late wheat DBW-173 / HD-3059 is the alternate if the field is still too wet for lentil.",
        ),
    },
    "early_withdrawal": {
        "Tanr": _cell(
            "Residual-moisture niger or horsegram",
            ["Birsa Niger-1", "Birsa Kulthi-1"],
            [_c("niger", 1, 3.5, "nigerseed")],
            12000,
        ),
        "Baid": _cell(
            "Early rabi mustard",
            ["Shivani"],
            [_c("mustard", 1, 12, "mustard")],
            20000,
            note="PL-406 lentil or gram if the seed market is better than mustard.",
        ),
        "Don": _cell(
            "Drained lowland lentil, or late wheat",
            ["PL-406", "DBW-173", "HD-3059"],
            [_c("lentil", 1, 11, "lentil")],
            19000,
            note="Drain first. Wheat only after the surface can carry a drill.",
        ),
    },
}

PUNJAB = {
    "normal": {
        "Tanr": _cell("Short rice then wheat", ["PR-126"], [_c("paddy", 1, 65, "paddy_common")], 42000),
        "Baid": _cell("Rice–wheat", ["PR-126", "PBW-826"], [_c("paddy", 1, 72, "paddy_common")], 45000),
        "Don": _cell("Basmati caution", ["Pusa-1509"], [_c("paddy", 1, 40, "paddy_grade_a")], 48000, basmati=True, note="Basmati export rules block tricyclazole, acephate, and carbendazim."),
    },
    "delay_2_4": {
        "Tanr": _cell("Maize instead of late rice", ["PMH maize"], [_c("maize", 1, 50, "maize")], 38000),
        "Baid": _cell("Short rice", ["PR-126"], [_c("paddy", 1, 60, "paddy_common")], 43000),
        "Don": _cell("Short basmati only with residue discipline", ["Pusa-1509"], [_c("paddy", 1, 36, "paddy_grade_a")], 46000, basmati=True),
    },
    "delay_6": {
        "Tanr": _cell("Maize", ["PMH maize"], [_c("maize", 1, 45, "maize")], 36000),
        "Baid": _cell("Maize", ["PMH maize"], [_c("maize", 1, 48, "maize")], 37000),
        "Don": _cell("Late short rice", ["PR-126"], [_c("paddy", 1, 48, "paddy_common")], 40000),
    },
    "delay_8": {
        "Tanr": _cell("Toria / gobhi sarson", ["TL-17"], [_c("mustard", 1, 14, "mustard")], 22000),
        "Baid": _cell("Early wheat", ["PBW-826"], [_c("wheat", 1, 48, "wheat")], 30000),
        "Don": _cell("Late wheat", ["PBW-826"], [_c("wheat", 1, 42, "wheat")], 30000),
    },
    "early_withdrawal": {
        "Tanr": _cell("Mustard", ["TL-17"], [_c("mustard", 1, 16, "mustard")], 22000),
        "Baid": _cell("Wheat", ["PBW-826"], [_c("wheat", 1, 50, "wheat")], 32000),
        "Don": _cell("Wheat", ["PBW-826"], [_c("wheat", 1, 52, "wheat")], 32000),
    },
}

MAHARASHTRA = {
    "normal": {
        "Tanr": _cell("Shallow red: soybean + pigeonpea", ["JS-335", "BDN-711"], [_c("soybean", "2/3", 18, "groundnut"), _c("arhar", "1/3", 10, "arhar")], 28000, intercrop="Soybean + pigeonpea", note="Soybean has no separate MSP in this table; the groundnut MSP is not applied. Modal soybean is carried as a note, and the rupee line uses pigeonpea MSP on its share only."),
        "Baid": _cell("Medium black: soybean", ["JS-335"], [_c("soybean", 1, 22, "groundnut")], 30000, note="Template uses a clearly labeled proxy only when a crop has no MSP in the statutory list. Prefer the cultivar advice over the rupee line for soybean."),
        "Don": _cell("Deep black Regur: cotton not expanded here; pigeonpea", ["BDN-711"], [_c("arhar", 1, 14, "arhar")], 26000),
    },
    "delay_2_4": {
        "Tanr": _cell("Pigeonpea + pear millet substitute", ["BDN-711"], [_c("arhar", 1, 10, "arhar")], 22000),
        "Baid": _cell("Short soybean or pigeonpea", ["JS-335", "BDN-711"], [_c("arhar", 1, 12, "arhar")], 24000),
        "Don": _cell("Pigeonpea on Regur", ["BDN-711"], [_c("arhar", 1, 13, "arhar")], 25000),
    },
    "delay_6": {
        "Tanr": _cell("Horsegram / niger equivalent", ["Local niger"], [_c("niger", 1, 4, "nigerseed")], 14000),
        "Baid": _cell("Short pulse", ["Urad"], [_c("urad", 1, 7, "urad")], 17000),
        "Don": _cell("Pigeonpea if moisture remains", ["BDN-711"], [_c("arhar", 1, 9, "arhar")], 20000),
    },
    "delay_8": {
        "Tanr": _cell("Rabi sorghum plan", ["Maldandi"], [_c("sorghum", 1, 12, "maize")], 16000, note="Rabi sorghum has no row in the supplied MSP list. Maize MSP is not the sorghum price; treat the rupee line as a planning placeholder."),
        "Baid": _cell("Gram", ["Vijay"], [_c("gram", 1, 12, "gram")], 20000),
        "Don": _cell("Gram on stored Regur moisture", ["Vijay"], [_c("gram", 1, 14, "gram")], 21000),
    },
    "early_withdrawal": {
        "Tanr": _cell("Rabi sorghum", ["Maldandi"], [_c("sorghum", 1, 10, "maize")], 15000, note="Placeholder price. Cultivar advice is the product."),
        "Baid": _cell("Gram", ["Vijay"], [_c("gram", 1, 14, "gram")], 20000),
        "Don": _cell("Gram", ["Vijay"], [_c("gram", 1, 16, "gram")], 21000),
    },
}

MATRICES = {"dhanbad": DHANBAD, "jharkhand": DHANBAD, "punjab": PUNJAB, "maharashtra": MAHARASHTRA}

# Soybean and sorghum cells above that misuse another MSP are flagged so the UI can hide the rupee.
PROXY_CROPS = {"soybean", "sorghum"}


def scenario_from_delay(delay_weeks: float, early_withdrawal: bool = False) -> str:
    if early_withdrawal:
        return "early_withdrawal"
    weeks = float(delay_weeks)
    if weeks <= 1:
        return "normal"
    if weeks <= 4:
        return "delay_2_4"
    if weeks <= 6:
        return "delay_6"
    return "delay_8"


def _fraction(value) -> Decimal:
    if isinstance(value, str) and "/" in value:
        num, den = value.split("/")
        return D(num) / D(den)
    return D(str(value))


def _rupee(amount: Decimal) -> int:
    return int(amount.quantize(D("1"), rounding=ROUND_HALF_UP))


def price_cell(cell: dict) -> dict:
    gross_msp = D(0)
    gross_mandi = D(0)
    priced = []
    proxy = False
    for part in cell["components"]:
        if part["crop"] in PROXY_CROPS:
            proxy = True
            priced.append({**part, "priced": False})
            continue
        msp = D(MSP[part["msp"]])
        qty = _fraction(part["fraction"]) * D(str(part["yield_q_ha"]))
        line = qty * msp
        gross_msp += line
        gross_mandi += line * D(str(MANDI_FACTOR[part["msp"]]))
        priced.append(
            {
                **part,
                "priced": True,
                "msp_inr_qtl": int(msp),
                "season": MSP_SEASON[part["msp"]],
                "mandi_factor": MANDI_FACTOR[part["msp"]],
                "field_q_ha": float(qty.quantize(D("0.01"))),
            }
        )
    cost = D(cell["cost_ha"])
    net_msp_ha = gross_msp - cost
    net_mandi_ha = gross_mandi - cost
    return {
        "components": priced,
        "gross_msp_ha": _rupee(gross_msp),
        "gross_mandi_ha": _rupee(gross_mandi),
        "cost_ha": int(cost),
        "net_msp_per_acre": _rupee(net_msp_ha * HA_PER_ACRE),
        "net_mandi_per_acre": _rupee(net_mandi_ha * HA_PER_ACRE),
        "price_is_proxy": proxy,
    }


def check_anti_glut(crop: str, block_area_share: float) -> dict:
    perishable = crop.strip().lower() in PERISHABLES
    capped = perishable and block_area_share > ANTI_GLUT_CAP
    return {
        "crop": crop,
        "perishable": perishable,
        "block_area_share": block_area_share,
        "cap": ANTI_GLUT_CAP,
        "blocked": capped,
        "status": "anti_glut_cap" if capped else "within_cap",
        "advice": (
            "Block share of this perishable is above 8%. Do not add more area. Move the extra land to a pulse or millet."
            if capped
            else "No perishable glut cap is binding."
        ),
    }


def recommend_crop_contingency(
    onset_delay_weeks: float = 0,
    land_class: str = "Baid",
    region: str = "dhanbad",
    early_withdrawal: bool = False,
    perishable_block_share: float = 0,
    perishable_crop: str | None = None,
) -> dict:
    region_key = region.strip().lower()
    matrix = MATRICES.get(region_key, DHANBAD)
    scenario_id = scenario_from_delay(onset_delay_weeks, early_withdrawal)
    if land_class not in LANDS:
        raise ValueError("land_class must be Tanr, Baid, or Don")
    table = []
    for scenario in SCENARIOS:
        row = {
            "id": scenario["id"],
            "label": scenario["label"],
            "onset_delay_weeks": 0 if scenario["id"] == "early_withdrawal" else int(scenario["min_weeks"] or 0),
            "early_withdrawal": scenario["id"] == "early_withdrawal",
            "lands": {},
        }
        for land in LANDS:
            cell = matrix[scenario["id"]][land]
            economics = price_cell(cell)
            row["lands"][land] = {
                "system": cell["system"],
                "primary_crop": _primary_crop(cell),
                "cultivars": cell["cultivars"],
                "intercrop": cell["intercrop"],
                "note": cell["note"],
                "basmati": cell["basmati"],
                "perishable": cell["perishable"],
                "anti_glut": "not_perishable" if not cell["perishable"] else "watch",
                **economics,
                "active": scenario["id"] == scenario_id and land == land_class,
            }
        table.append(row)
    active = matrix[scenario_id][land_class]
    glut = check_anti_glut(perishable_crop or "tomato", perishable_block_share) if perishable_crop else check_anti_glut("tomato", perishable_block_share)
    primary_crop = _primary_crop(active)
    return {
        "region": region_key if region_key in MATRICES else "dhanbad",
        "scenario_id": scenario_id,
        "scenario_label": next(s["label"] for s in SCENARIOS if s["id"] == scenario_id),
        "land_class": land_class,
        "primary_crop": primary_crop,
        "cultivars": active["cultivars"],
        "intercrop": active["intercrop"],
        "basmati": active["basmati"],
        "target_yield_q_ha": _field_yield(active),
        "anti_glut": glut,
        "table": table,
        "msp": MSP,
    }


def _primary_crop(cell: dict) -> str:
    parts = cell["components"]
    if not parts:
        return "rice"
    mapping = {
        "paddy": "rice",
        "ragi": "ragi",
        "arhar": "pigeonpea",
        "niger": "niger",
        "urad": "urad",
        "mustard": "mustard",
        "lentil": "lentil",
        "wheat": "wheat",
        "maize": "maize",
        "gram": "gram",
        "soybean": "soybean",
        "sorghum": "sorghum",
        "horsegram": "horsegram",
    }
    # Prefer the staple with the larger area share.
    best = max(parts, key=lambda part: _fraction(part["fraction"]))
    return mapping.get(best["crop"], "rice")


def _field_yield(cell: dict) -> float:
    total = sum(_fraction(part["fraction"]) * D(str(part["yield_q_ha"])) for part in cell["components"])
    return float(total.quantize(D("0.1"), rounding=ROUND_HALF_UP))
