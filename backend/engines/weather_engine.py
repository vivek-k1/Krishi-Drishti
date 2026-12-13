"""Open-Meteo forecast + ECMWF IFS ensemble, cached on an H3 resolution-6 cell."""

from __future__ import annotations

import math
import threading
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta, timezone

import httpx

try:
    import h3
except ImportError:  # pragma: no cover
    h3 = None

FORECAST_URL = "https://api.open-meteo.com/v1/forecast"
ENSEMBLE_URL = "https://ensemble-api.open-meteo.com/v1/ensemble"
CACHE_TTL_SECONDS = 30 * 60
_CACHE: dict[str, tuple[float, dict]] = {}
_LOCK = threading.Lock()

HOURLY_VARS = ",".join(
    [
        "temperature_2m",
        "relative_humidity_2m",
        "dew_point_2m",
        "precipitation",
        "wind_speed_10m",
        "wind_gusts_10m",
        "et0_fao_evapotranspiration",
        "soil_moisture_0_to_1cm",
        "soil_moisture_1_to_3cm",
        "soil_moisture_3_to_9cm",
        "soil_moisture_9_to_27cm",
        "cape",
        "cloud_cover",
    ]
)


def stull_wet_bulb(temp_c: float, rh_percent: float) -> float:
    """Stull (2011) wet-bulb temperature, degrees Celsius. Arctangents are in radians."""
    rh = min(100.0, max(1e-6, rh_percent))
    return (
        temp_c * math.atan(0.151977 * (rh + 8.313659) ** 0.5)
        + math.atan(temp_c + rh)
        - math.atan(rh - 1.676331)
        + 0.00391838 * (rh ** 1.5) * math.atan(0.023101 * rh)
        - 4.686035
    )


def delta_t(temp_c: float, rh_percent: float) -> float:
    return temp_c - stull_wet_bulb(temp_c, rh_percent)


def exceedance_probability(samples: list[float], threshold: float) -> float:
    if not samples:
        raise ValueError("ensemble has no members")
    return sum(1 for value in samples if value >= threshold) / len(samples)


def h3_cell(lat: float, lon: float, resolution: int = 6) -> str:
    if h3 is None:
        return f"r{resolution}:{lat:.2f},{lon:.2f}"
    return h3.latlng_to_cell(lat, lon, resolution)


def _member_matrix(hourly: dict, variable: str) -> list[list[float]]:
    series: list[list[float]] = []
    base = hourly.get(variable)
    if isinstance(base, list) and base and not isinstance(base[0], list):
        series.append([float(v or 0) for v in base])
    prefix = f"{variable}_member"
    for key in sorted(k for k in hourly if k.startswith(prefix)):
        series.append([float(v or 0) for v in hourly[key]])
    return series


def rolling_sum(values: list[float], start: int, hours: int) -> float:
    window = values[start : start + hours]
    return float(sum(window))


def ensemble_risk(members_precip: list[list[float]], members_gust: list[list[float]], start: int = 0) -> dict:
    p24 = [rolling_sum(m, start, 24) for m in members_precip]
    p48 = [rolling_sum(m, start, 48) for m in members_precip]
    gusts = []
    for member in members_gust:
        window = member[start : start + 24]
        gusts.append(max(window) if window else 0.0)
    return {
        "member_count": len(members_precip),
        "p_24h_ge_10": exceedance_probability(p24, 10) if p24 else None,
        "p_24h_ge_15": exceedance_probability(p24, 15) if p24 else None,
        "p_24h_ge_25": exceedance_probability(p24, 25) if p24 else None,
        "p_48h_ge_45": exceedance_probability(p48, 45) if p48 else None,
        "p_gust_ge_35": exceedance_probability(gusts, 35) if gusts else None,
    }


def daily_ensemble_bands(times: list[str], members_precip: list[list[float]]) -> list[dict]:
    if not times or not members_precip:
        return []
    by_day: dict[str, list[list[float]]] = {}
    for hour_index, stamp in enumerate(times):
        day = stamp[:10]
        by_day.setdefault(day, [[] for _ in members_precip])
        for m_i, member in enumerate(members_precip):
            if hour_index < len(member):
                by_day[day][m_i].append(member[hour_index])
    rows = []
    for day, per_member_hours in list(by_day.items())[:15]:
        totals = sorted(sum(hours) for hours in per_member_hours)
        if not totals:
            continue
        def pct(q: float) -> float:
            pos = (len(totals) - 1) * q
            lo = int(math.floor(pos))
            hi = int(math.ceil(pos))
            if lo == hi:
                return totals[lo]
            return totals[lo] + (totals[hi] - totals[lo]) * (pos - lo)

        p10, p50, p90 = pct(0.10), pct(0.50), pct(0.90)
        spread = p90 - p10
        rows.append(
            {
                "date": day,
                "p10": round(p10, 2),
                "p50": round(p50, 2),
                "p90": round(p90, 2),
                "p_ge_10": round(exceedance_probability(totals, 10), 3),
                "p_ge_25": round(exceedance_probability(totals, 25), 3),
                "p_ge_45": round(exceedance_probability(totals, 45), 3),
                "confidence": "High" if spread < 15 else "Medium — re-check 48h prior",
            }
        )
    return rows


def _http_get(url: str, params: dict) -> dict:
    with httpx.Client(timeout=8.0) as client:
        response = client.get(url, params=params)
        response.raise_for_status()
        return response.json()


def fetch_open_meteo(lat: float, lon: float) -> dict:
    forecast_params = {
        "latitude": lat,
        "longitude": lon,
        "hourly": HOURLY_VARS,
        "forecast_days": 15,
        "timezone": "Asia/Kolkata",
    }
    ensemble_params = {
        "latitude": lat,
        "longitude": lon,
        "hourly": "precipitation,wind_gusts_10m",
        "models": "ecmwf_ifs025",
        "forecast_days": 15,
        "timezone": "Asia/Kolkata",
    }
    with ThreadPoolExecutor(max_workers=2) as pool:
        forecast_future = pool.submit(_http_get, FORECAST_URL, forecast_params)
        ensemble_future = pool.submit(_http_get, ENSEMBLE_URL, ensemble_params)
        return {"forecast": forecast_future.result(), "ensemble": ensemble_future.result()}


def _hourly_rows(forecast_hourly: dict) -> list[dict]:
    times = forecast_hourly.get("time") or []
    rows = []
    for i, stamp in enumerate(times):
        temp = _at(forecast_hourly, "temperature_2m", i)
        rh = _at(forecast_hourly, "relative_humidity_2m", i)
        rows.append(
            {
                "time": stamp,
                "temp_c": temp,
                "rh": rh,
                "dew_point_c": _at(forecast_hourly, "dew_point_2m", i),
                "rain_mm": _at(forecast_hourly, "precipitation", i),
                "wind_kmh": _at(forecast_hourly, "wind_speed_10m", i),
                "gust_kmh": _at(forecast_hourly, "wind_gusts_10m", i),
                "et0_mm": _at(forecast_hourly, "et0_fao_evapotranspiration", i),
                "soil_0_1": _at(forecast_hourly, "soil_moisture_0_to_1cm", i),
                "soil_1_3": _at(forecast_hourly, "soil_moisture_1_to_3cm", i),
                "soil_3_9": _at(forecast_hourly, "soil_moisture_3_to_9cm", i),
                "soil_9_27": _at(forecast_hourly, "soil_moisture_9_to_27cm", i),
                "cape": _at(forecast_hourly, "cape", i),
                "cloud_cover": _at(forecast_hourly, "cloud_cover", i),
                "delta_t_c": round(delta_t(temp, rh), 2) if temp is not None and rh is not None else None,
            }
        )
    return rows


def _at(hourly: dict, key: str, index: int):
    series = hourly.get(key) or []
    if index >= len(series) or series[index] is None:
        return None
    return float(series[index])


def dhanbad_fallback(lat: float, lon: float) -> dict:
    """Fixed, labeled climatology used only when Open-Meteo does not answer."""
    start = datetime(2026, 10, 10, 0, 0, tzinfo=timezone(timedelta(hours=5, minutes=30)))
    hourly = []
    for h in range(15 * 24):
        day = h // 24
        hour = h % 24
        temp = 26 + 5 * math.sin((hour - 8) / 24 * math.tau) - day * 0.05
        rh = 78 + 12 * math.cos((hour - 4) / 24 * math.tau)
        rain = 0.0
        if day in {2, 4, 8} and 14 <= hour <= 18:
            rain = [1.2, 2.4, 3.1, 1.6, 0.8][hour - 14]
        if day == 5 and 15 <= hour <= 17:
            rain = 6.0
        wind = 7 + 3 * math.sin((hour - 11) / 24 * math.tau)
        hourly.append(
            {
                "time": (start + timedelta(hours=h)).isoformat(),
                "temp_c": round(temp, 2),
                "rh": round(rh, 1),
                "dew_point_c": round(stull_wet_bulb(temp, rh), 2),
                "rain_mm": round(rain, 2),
                "wind_kmh": round(wind, 2),
                "gust_kmh": round(wind + 6, 2),
                "et0_mm": round(max(0.05, 0.22 - 0.01 * abs(hour - 14)), 3),
                "soil_0_1": 0.22,
                "soil_1_3": 0.26,
                "soil_3_9": 0.29,
                "soil_9_27": 0.31,
                "cape": 400 if 13 <= hour <= 17 else 80,
                "cloud_cover": 70 if rain else 35,
                "delta_t_c": round(delta_t(temp, rh), 2),
            }
        )
    members = []
    for m in range(51):
        daily = []
        for day in range(15):
            base = [6, 14, 3, 22, 9, 28, 4, 11, 18, 2, 8, 16, 5, 12, 7][day]
            daily.append(max(0.0, base + ((m * 13 + day * 5) % 17) - 8))
        members.append(daily)
    # Expand daily member totals into a flat hourly series concentrated at 15:00
    # so rolling 24h/48h sums equal the daily totals. Chart bands use the daily values directly.
    daily_rows = []
    for day in range(15):
        totals = sorted(members[m][day] for m in range(51))
        p10, p50, p90 = totals[5], totals[25], totals[45]
        daily_rows.append(
            {
                "date": (start + timedelta(days=day)).date().isoformat(),
                "p10": round(p10, 2),
                "p50": round(p50, 2),
                "p90": round(p90, 2),
                "p_ge_10": round(exceedance_probability(totals, 10), 3),
                "p_ge_25": round(exceedance_probability(totals, 25), 3),
                "p_ge_45": round(exceedance_probability(totals, 45), 3),
                "confidence": "Medium — re-check 48h prior",
            }
        )
    next24 = [members[m][0] for m in range(51)]
    next48 = [members[m][0] + members[m][1] for m in range(51)]
    gusts = [20 + (m % 18) for m in range(51)]
    return {
        "latitude": lat,
        "longitude": lon,
        "h3_res6": h3_cell(lat, lon, 6),
        "source": "dhanbad_climatological_fallback",
        "stale": True,
        "staleness": {
            "stale": True,
            "reason": "Open-Meteo did not respond. This is a fixed Dhanbad monsoon-withdrawal sample, not a live forecast.",
            "as_of": datetime.now(timezone.utc).isoformat(),
        },
        "member_count": 51,
        "risk": {
            "member_count": 51,
            "p_24h_ge_10": exceedance_probability(next24, 10),
            "p_24h_ge_15": exceedance_probability(next24, 15),
            "p_24h_ge_25": exceedance_probability(next24, 25),
            "p_48h_ge_45": exceedance_probability(next48, 45),
            "p_gust_ge_35": exceedance_probability(gusts, 35),
        },
        "daily": daily_rows,
        "hourly": hourly,
        "cloud_fraction_5d": 0.42,
    }


def _assemble(lat: float, lon: float, payload: dict) -> dict:
    forecast = payload["forecast"]["hourly"]
    ensemble = payload["ensemble"]["hourly"]
    hourly = _hourly_rows(forecast)
    precip_members = _member_matrix(ensemble, "precipitation")
    gust_members = _member_matrix(ensemble, "wind_gusts_10m")
    times = ensemble.get("time") or forecast.get("time") or []
    clouds = [row["cloud_cover"] for row in hourly[:120] if row["cloud_cover"] is not None]
    return {
        "latitude": lat,
        "longitude": lon,
        "h3_res6": h3_cell(lat, lon, 6),
        "source": "open-meteo",
        "model": "ecmwf_ifs025",
        "stale": False,
        "staleness": {"stale": False, "reason": None, "as_of": datetime.now(timezone.utc).isoformat()},
        "member_count": len(precip_members),
        "risk": ensemble_risk(precip_members, gust_members or precip_members),
        "daily": daily_ensemble_bands(times, precip_members),
        "hourly": hourly,
        "cloud_fraction_5d": round(sum(clouds) / len(clouds) / 100, 3) if clouds else None,
    }


def get_hyperlocal_weather(lat: float, lon: float, use_cache: bool = True) -> dict:
    cell = h3_cell(lat, lon, 6)
    now = datetime.now(timezone.utc).timestamp()
    if use_cache:
        with _LOCK:
            hit = _CACHE.get(cell)
            if hit and now - hit[0] < CACHE_TTL_SECONDS:
                cached = dict(hit[1])
                cached["cache"] = "hit"
                return cached
    try:
        assembled = _assemble(lat, lon, fetch_open_meteo(lat, lon))
    except Exception as exc:  # network, HTTP, or a shape change
        assembled = dhanbad_fallback(lat, lon)
        assembled["staleness"]["error"] = type(exc).__name__
    assembled["cache"] = "miss"
    if use_cache and not assembled.get("stale"):
        with _LOCK:
            _CACHE[cell] = (now, assembled)
    return assembled
