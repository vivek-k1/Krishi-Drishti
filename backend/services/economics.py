"""Planning model for the scale chart. State-scale defaults reproduce ₹21.79."""

from __future__ import annotations

from decimal import Decimal, ROUND_HALF_UP

D = Decimal

SCALES = {"pilot": 1_000, "district": 25_000, "state": 250_000}
SCALE_CACHE = {"pilot": D("0.55"), "district": D("0.82"), "state": D("0.95")}


def _q(amount: Decimal) -> float:
    return float(amount.quantize(D("0.01"), rounding=ROUND_HALF_UP))


def seasonal_cost(
    scale: str = "state",
    voice_chars: int = 350,
    cdn_cache: float = 0,
    cache_hit: float | None = None,
) -> dict:
    farmers = SCALES[scale]
    hit = D(str(SCALE_CACHE[scale] if cache_hit is None else cache_hit))
    chars = D(int(voice_chars))
    cdn = D(str(cdn_cache))
    voice = D("11.75") * (chars / D(350)) * (D(1) - D("0.55") * cdn)
    whatsapp = D("5.12")
    index = D(1) - D("0.9") * hit
    ref = D(1) - D("0.9") * D("0.95")
    claude = D("4.14") * (index / ref)
    infra = D("0.78") * (D(250_000) / D(farmers)) ** D("0.25")
    total = voice + whatsapp + claude + infra
    return {
        "scale": scale,
        "farmers": farmers,
        "voice": _q(voice),
        "whatsapp": _q(whatsapp),
        "claude": _q(claude),
        "infra": _q(infra),
        "total": _q(total),
        "voice_chars": int(voice_chars),
        "cdn_cache": float(cdn),
        "cache_hit": float(hit),
    }


def economics_chart(voice_chars: int = 350, cdn_cache: float = 0) -> dict:
    rows = [seasonal_cost(scale, voice_chars, cdn_cache) for scale in ("pilot", "district", "state")]
    state = rows[-1]
    return {
        "rows": rows,
        "state_total": state["total"],
        "below_15": state["total"] < 15,
        "formula": "Voice = 11.75 × (chars/350) × (1 − 0.55 × CDN cache). Claude is ₹4.14 at a 95% cache hit and scales with the uncached share. Infra is ₹0.78 at 250k farmers.",
    }
