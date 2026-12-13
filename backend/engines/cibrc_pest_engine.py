"""CIBRC / DPPQ&S legal block. October 31, 2026 registry snapshot.

A match is a hard block. IPM is returned first on every call, including allowed products.
"""

from __future__ import annotations

import re

REGISTRY_DATE = "2026-10-31"

NATIONAL_BANNED = {
    "endosulfan": "Insecticides Act, 1968 — national ban (DPPQ&S registry 31 Oct 2026)",
    "phorate": "Insecticides Act, 1968 — national ban on phorate (DPPQ&S registry 31 Oct 2026)",
    "dichlorvos": "Insecticides Act, 1968 — national ban on dichlorvos (DPPQ&S registry 31 Oct 2026)",
    "dicofol": "Insecticides Act, 1968 — national ban on dicofol (DPPQ&S registry 31 Oct 2026)",
    "methomyl": "Insecticides Act, 1968 — national ban on methomyl (DPPQ&S registry 31 Oct 2026)",
    "carbofuran": "Insecticides Act, 1968 — Carbofuran 50% SP banned (DPPQ&S registry 31 Oct 2026)",
    "monocrotophos": "Insecticides Act, 1968 — Monocrotophos 36% SL banned (DPPQ&S registry 31 Oct 2026)",
}

CROP_BANS = {
    "chlorpyriphos": {"ber", "citrus", "tobacco", "orange", "lemon", "lime", "mandarin"},
}

# Export-sensitive molecules refused on notified basmati in Punjab and Uttar Pradesh.
BASMATI_STATE_BANS = {
    "tricyclazole",
    "acephate",
    "carbendazim",
    "buprofezin",
    "thiamethoxam",
    "clothianidin",
    "isoprothiolane",
    "propiconazole",
}
BASMATI_STATES = {"punjab", "uttar pradesh", "up"}

# Kerala additional restrictions carried in the same registry snapshot.
KERALA_BANS = {
    "acephate",
    "carbaryl",
    "benfuracarb",
    "triazophos",
    "methyl parathion",
    "quinalphos",
    "profenofos",
    "chlorpyriphos",
}

PHI_DAYS = {
    "tricyclazole": 30,
    "chlorpyriphos": 21,
    "cartap": 7,
    "chlorantraniliprole": 5,
    "hexaconazole": 21,
    "tebuconazole": 21,
    "mancozeb": 7,
    "pymetrozine": 14,
    "copper hydroxide": 7,
}

IPM = {
    "rice_blast": [
        "Prefer Sahbhagi or another blast-tolerant cultivar and do not over-apply nitrogen.",
        "Keep the canopy from staying wet: drain standing water when leaf wetness exceeds 10 hours.",
        "If a spray is still required and the molecule is legal for this state and grain type, use a labeled triazole and honor the PHI.",
    ],
    "bph": [
        "Stop extra nitrogen. Drain the field for 2–3 days so the base of the hill dries.",
        "Leave spider and mirid refuge on the bund.",
        "A labeled pymetrozine or buprofezin is a last step, and only where that molecule is legal.",
    ],
    "yellow_rust": [
        "Use a rust-tolerant wheat such as DBW-173 where it fits the sowing window.",
        "Scout at tillering. A labeled triazole is the chemical step, subject to state and basmati rules.",
    ],
    "late_blight": [
        "Follow Indo-Blightcast: if the 18-hour humid spell breaks, delay the spray.",
        "Remove infected haulms. A labeled mancozeb or cymoxanil mix is the chemical step, with the PHI kept.",
    ],
    "general": [
        "Start with the cultural step for this pest. A chemical is the third move, not the first.",
        "Read the current label. This registry blocks known bans; it does not replace the label.",
    ],
}


def _norm(text: str) -> str:
    cleaned = text.lower().replace("methyl parathion", "methylparathion")
    cleaned = cleaned.replace("monocrotophos", "monocrotophos")
    return re.sub(r"[^a-z0-9]+", " ", cleaned).strip()


def _mentions(normalized: str, molecule: str) -> bool:
    token = molecule.replace(" ", "")
    compact = normalized.replace(" ", "")
    return token in compact


def surveillance(weather: dict, crop: str, excess_n: bool = False, stagnant_water: bool = False) -> dict:
    night = float(weather.get("night_temp_c", weather.get("temp_c", 25)))
    rh = float(weather.get("rh", 70))
    leaf_wet_h = float(weather.get("leaf_wetness_h", 0))
    humid_hours = float(weather.get("humid_hours_rh80", leaf_wet_h))
    alerts = []
    rice = crop in {"rice", "paddy", "basmati"}
    if rice:
        blast = 20 <= night <= 26 and rh > 90 and leaf_wet_h > 10
        alerts.append(
            {
                "pest": "Rice blast",
                "risk": "HIGH" if blast else "LOW",
                "rule": "Night 20–26°C, RH above 90%, leaf wetness above 10 h",
                "ipm": IPM["rice_blast"],
            }
        )
        bph = 27 <= night <= 33 and rh >= 80 and stagnant_water and excess_n
        alerts.append(
            {
                "pest": "Brown planthopper",
                "risk": "HIGH" if bph else "LOW",
                "rule": "27–33°C, high RH, stagnant water, and excess nitrogen",
                "ipm": IPM["bph"],
            }
        )
    elif crop == "wheat":
        rust = 10 <= night <= 15 and rh >= 85
        alerts.append(
            {
                "pest": "Wheat yellow rust",
                "risk": "HIGH" if rust else "LOW",
                "rule": "10–15°C and night RH 85–100%",
                "ipm": IPM["yellow_rust"],
            }
        )
    elif crop in {"potato", "tomato"}:
        blight = 10 <= night <= 20 and rh >= 80 and humid_hours >= 18
        alerts.append(
            {
                "pest": "Potato/tomato late blight",
                "risk": "HIGH" if blight else "LOW",
                "rule": "Indo-Blightcast: 10–20°C and RH at least 80% for at least 18 h",
                "ipm": IPM["late_blight"],
            }
        )
    else:
        alerts.append(
            {
                "pest": f"No named rule for {crop}",
                "risk": "LOW",
                "rule": "Rice blast, brown planthopper, wheat rust, and late blight are not scored for this crop.",
                "ipm": IPM["general"],
            }
        )
    return {"alerts": alerts, "highest": next((a for a in alerts if a["risk"] == "HIGH"), alerts[0])}


def verify_cibrc_chemical(
    query: str,
    crop: str = "rice",
    state: str = "Jharkhand",
    basmati: bool = False,
) -> dict:
    normalized = _norm(query)
    crop_l = crop.strip().lower()
    state_l = state.strip().lower()
    is_basmati = basmati or "basmati" in crop_l or "basmati" in normalized
    blocks: list[dict] = []

    for molecule, citation in NATIONAL_BANNED.items():
        if _mentions(normalized, molecule):
            blocks.append({"molecule": molecule, "scope": "national", "citation": citation})

    if _mentions(normalized, "chlorpyriphos") and crop_l in CROP_BANS["chlorpyriphos"]:
        blocks.append(
            {
                "molecule": "chlorpyriphos",
                "scope": "crop",
                "citation": f"Chlorpyriphos is not permitted on {crop_l} (crop-specific ban, registry {REGISTRY_DATE}).",
            }
        )

    if is_basmati and state_l in BASMATI_STATES:
        for molecule in BASMATI_STATE_BANS:
            if _mentions(normalized, molecule):
                blocks.append(
                    {
                        "molecule": molecule,
                        "scope": "state_basmati",
                        "citation": f"{state} refuses {molecule} on basmati (export-residue restriction, registry {REGISTRY_DATE}).",
                    }
                )

    if state_l == "kerala":
        for molecule in KERALA_BANS:
            if _mentions(normalized, molecule):
                blocks.append(
                    {
                        "molecule": molecule,
                        "scope": "kerala",
                        "citation": f"Kerala state restriction on {molecule} (registry {REGISTRY_DATE}).",
                    }
                )

    pest_key = "general"
    if any(word in normalized for word in ("blast", "jhulsa")):
        pest_key = "rice_blast"
    elif "bph" in normalized or "planthopper" in normalized:
        pest_key = "bph"
    elif "rust" in normalized:
        pest_key = "yellow_rust"
    elif "blight" in normalized:
        pest_key = "late_blight"

    phi = None
    for molecule, days in PHI_DAYS.items():
        if _mentions(normalized, molecule):
            phi = {"molecule": molecule, "days": days}

    allowed = not blocks
    return {
        "query": query,
        "allowed": allowed,
        "registry_date": REGISTRY_DATE,
        "blocks": blocks,
        "citation": blocks[0]["citation"] if blocks else f"No matching ban in the {REGISTRY_DATE} registry for this crop and state.",
        "ipm_first": IPM[pest_key],
        "phi_days": phi,
        "label_warning": "Confirm the product label, the crop, and the pre-harvest interval before purchase. A shop recommendation is not a registration.",
        "verdict": "BLOCKED" if blocks else "NOT_BLOCKED",
    }
