"""Astronomy over Makkah, calculated locally with PyEphem (no AI, no internet)."""

from datetime import date, datetime, timedelta

import ephem
from hijridate import Gregorian

from . import config

PLANETS = {
    "Mercury": ("عطارد", ephem.Mercury),
    "Venus": ("الزهرة", ephem.Venus),
    "Mars": ("المريخ", ephem.Mars),
    "Jupiter": ("المشتري", ephem.Jupiter),
    "Saturn": ("زحل", ephem.Saturn),
}


def _observer() -> ephem.Observer:
    o = ephem.Observer()
    o.lat, o.lon = str(config.LAT), str(config.LON)
    o.elevation = config.ELEVATION_M
    return o


def _local(d: ephem.Date) -> datetime:
    return d.datetime() + timedelta(hours=config.UTC_OFFSET_HOURS)


def _utc_for_local(day: date, hour: int) -> datetime:
    return datetime(day.year, day.month, day.day, hour) - timedelta(hours=config.UTC_OFFSET_HOURS)


def _moon_phase_name(age_days: float) -> tuple[str, str]:
    stages = [
        (1.0, "محاق", "New moon"),
        (6.4, "هلال متزايد", "Waxing crescent"),
        (8.4, "تربيع أول", "First quarter"),
        (13.8, "أحدب متزايد", "Waxing gibbous"),
        (15.8, "بدر", "Full moon"),
        (21.1, "أحدب متناقص", "Waning gibbous"),
        (23.1, "تربيع أخير", "Last quarter"),
        (28.5, "هلال متناقص", "Waning crescent"),
        (30.0, "محاق", "New moon"),
    ]
    for limit, ar, en in stages:
        if age_days < limit:
            return ar, en
    return "محاق", "New moon"


def kaaba_zenith_days(year: int) -> list[dict]:
    """The two days a year when the noon sun stands almost straight above the Kaaba."""
    obs = _observer()
    obs.pressure = 0  # no refraction: pure geometry
    sun = ephem.Sun()
    rows = []
    day = date(year, 1, 1)
    while day.year == year:
        obs.date = _utc_for_local(day, 0)
        transit = obs.next_transit(sun)
        obs.date = transit
        sun.compute(obs)
        rows.append((day, _local(transit), float(sun.alt) * 180 / 3.141592653589793))
        day += timedelta(days=1)
    peaks = []
    for i in range(1, len(rows) - 1):
        d, t, alt = rows[i]
        if alt > 89.0 and alt >= rows[i - 1][2] and alt >= rows[i + 1][2]:
            peaks.append({"date": d.isoformat(), "time_local": t.strftime("%H:%M"), "sun_altitude_deg": round(alt, 2)})
    return peaks


def next_kaaba_zenith(today: date) -> dict | None:
    for year in (today.year, today.year + 1):
        for p in kaaba_zenith_days(year):
            if date.fromisoformat(p["date"]) >= today:
                p["days_left"] = (date.fromisoformat(p["date"]) - today).days
                return p
    return None


def shadow_to_makkah_next(today: date) -> dict | None:
    """Next moment the sun stands over the point on Earth opposite Makkah (twice a year).
    Then the shadow of anything the sun shines on points toward Makkah."""
    obs = ephem.Observer()
    obs.lat, obs.lon = str(-config.LAT), str(config.LON - 180)
    obs.pressure = 0
    sun = ephem.Sun()
    start = ephem.Date(_utc_for_local(today, 0))
    rows = []
    for i in range(-1, 400):
        obs.date = start + i
        t = obs.next_transit(sun)
        obs.date = t
        sun.compute(obs)
        rows.append((t, float(sun.alt) * 180 / 3.141592653589793))
    for i in range(1, len(rows) - 1):
        t, alt = rows[i]
        if alt > 89.0 and alt >= rows[i - 1][1] and alt >= rows[i + 1][1]:
            local = _local(t)
            if local.date() < today:
                continue
            return {"utc": t.datetime().strftime("%Y-%m-%dT%H:%MZ"), "date_makkah": local.date().isoformat(),
                    "time_makkah": local.strftime("%H:%M"), "days_left": (local.date() - today).days}
    return None


def get_sky(today: date) -> dict:
    obs = _observer()

    # Moon tonight
    obs.date = _utc_for_local(today, 21)
    moon = ephem.Moon(obs)
    prev_new = ephem.previous_new_moon(obs.date)
    age = float(obs.date - prev_new)
    phase_ar, phase_en = _moon_phase_name(age)

    # Planets above 10 degrees at 20:00 local time
    obs.date = _utc_for_local(today, 20)
    visible = []
    for en_name, (ar_name, cls) in PLANETS.items():
        body = cls(obs)
        alt = float(body.alt) * 180 / 3.141592653589793
        if alt > 10:
            visible.append({"en": en_name, "ar": ar_name, "altitude_deg": round(alt), "magnitude": round(float(body.mag), 1)})
    visible.sort(key=lambda p: p["magnitude"])

    h = Gregorian(today.year, today.month, today.day).to_hijri()

    return {
        "date": today.isoformat(),
        "weekday_en": today.strftime("%A"),
        "hijri": {
            "day": h.day,
            "month": h.month,
            "year": h.year,
            "month_name_ar": h.month_name("ar"),
            "month_name_en": h.month_name("en"),
            "calendar": "Umm al-Qura (calculated)",
        },
        "moon": {
            "illumination_pct": round(moon.phase),
            "age_days": round(age, 1),
            "phase_ar": phase_ar,
            "phase_en": phase_en,
            "next_full_moon": _local(ephem.next_full_moon(obs.date)).date().isoformat(),
            "next_conjunction": _local(ephem.next_new_moon(obs.date)).date().isoformat(),
        },
        "planets_visible_8pm": visible,
        "kaaba_zenith_next": next_kaaba_zenith(today),
        "shadow_to_makkah_next": shadow_to_makkah_next(today),
    }
