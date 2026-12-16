"""Today's weather for Makkah from Open-Meteo (free for non-commercial use, no API key).

The request asks for yesterday too (past_days=1). Open-Meteo fills past days with its best estimate from
newer data, which Ghaymah uses to check how close yesterday's forecast was. It is not a weather-station reading.
"""

import json
import os
import urllib.request

from . import config


def fetch_raw() -> dict:
    fixture = os.environ.get("GHAYMAH_WEATHER_FIXTURE")
    if fixture:
        with open(fixture, encoding="utf-8") as f:
            return json.load(f)
    req = urllib.request.Request(config.WEATHER_URL, headers={"User-Agent": "ghaymah-ai (ghaymah.makkahcloud.com)"})
    with urllib.request.urlopen(req, timeout=30) as resp:
        return json.loads(resp.read().decode("utf-8"))


def _hhmm(value: str) -> str:
    """'2026-12-15T06:51' -> '06:51'"""
    return value.split("T")[-1][:5]


def get_weather(raw: dict | None = None) -> dict:
    raw = raw if raw is not None else fetch_raw()
    d = raw["daily"]
    i = len(d["time"]) - 1  # today is the last day in the reply
    day = d["time"][i]
    hourly = raw.get("hourly", {})
    pairs = [(t, v) for t, v in zip(hourly.get("time") or [], hourly.get("apparent_temperature") or [])
             if t.startswith(day) and v is not None]

    feels_max = round(d["apparent_temperature_max"][i])
    # Hottest window: hours within 2 degrees of today's peak "feels like" temperature
    hot_hours = [int(_hhmm(t)[:2]) for t, v in pairs if v >= feels_max - 2]
    hot_window = f"{min(hot_hours):02d}:00-{max(hot_hours) + 1:02d}:00" if hot_hours else None

    return {
        "temp_max_c": round(d["temperature_2m_max"][i]),
        "temp_min_c": round(d["temperature_2m_min"][i]),
        "feels_like_max_c": feels_max,
        "hottest_window": hot_window,
        "uv_index_max": round(d["uv_index_max"][i]),
        "rain_chance_pct": int(d["precipitation_probability_max"][i] or 0),
        "wind_max_kmh": round(d["wind_speed_10m_max"][i]),
        "sunrise": _hhmm(d["sunrise"][i]),
        "sunset": _hhmm(d["sunset"][i]),
        "hourly_feels_like_c": [round(v) for _, v in pairs][:24],
    }


def get_yesterday_actual(raw: dict) -> dict | None:
    """Open-Meteo's updated estimate for yesterday, or None if the reply has no past day."""
    d = raw["daily"]
    if len(d["time"]) < 2 or d["temperature_2m_max"][0] is None:
        return None
    rain = (d.get("precipitation_sum") or [None])[0]
    return {
        "date": d["time"][0],
        "temp_max_c": round(d["temperature_2m_max"][0]),
        "temp_min_c": round(d["temperature_2m_min"][0]),
        "rain_mm": round(rain, 1) if rain is not None else None,
    }
