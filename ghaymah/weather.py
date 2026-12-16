"""Today's weather for Makkah from Open-Meteo (free for non-commercial use, no API key)."""

import json
import os
import urllib.request

from . import config


def _fetch_raw() -> dict:
    fixture = os.environ.get("GHAYMAH_WEATHER_FIXTURE")
    if fixture:
        with open(fixture, encoding="utf-8") as f:
            return json.load(f)
    req = urllib.request.Request(config.WEATHER_URL, headers={"User-Agent": "ghaymah-ai (makkahcloud.com)"})
    with urllib.request.urlopen(req, timeout=30) as resp:
        return json.loads(resp.read().decode("utf-8"))


def _hhmm(value: str) -> str:
    """'2026-12-15T06:51' -> '06:51'"""
    return value.split("T")[-1][:5]


def get_weather() -> dict:
    raw = _fetch_raw()
    d = raw["daily"]
    hourly = raw.get("hourly", {})
    temps = hourly.get("apparent_temperature") or []
    times = hourly.get("time") or []

    feels_max = round(d["apparent_temperature_max"][0])
    # Hottest window: hours within 2 degrees of today's peak "feels like" temperature
    hot_hours = [int(_hhmm(t)[:2]) for t, v in zip(times, temps) if v is not None and v >= feels_max - 2]
    hot_window = f"{min(hot_hours):02d}:00-{max(hot_hours) + 1:02d}:00" if hot_hours else None

    return {
        "temp_max_c": round(d["temperature_2m_max"][0]),
        "temp_min_c": round(d["temperature_2m_min"][0]),
        "feels_like_max_c": feels_max,
        "hottest_window": hot_window,
        "uv_index_max": round(d["uv_index_max"][0]),
        "rain_chance_pct": int(d["precipitation_probability_max"][0] or 0),
        "wind_max_kmh": round(d["wind_speed_10m_max"][0]),
        "sunrise": _hhmm(d["sunrise"][0]),
        "sunset": _hhmm(d["sunset"][0]),
        "hourly_feels_like_c": [round(v) for v in temps if v is not None][:24],
    }
