"""'Was I right yesterday?' Plain code compares yesterday's forecast with Open-Meteo's later estimate. No AI."""


def compare(prev: dict | None, actual: dict | None) -> dict | None:
    """prev is yesterday's saved record; actual comes from weather.get_yesterday_actual()."""
    if not prev or not actual or prev.get("date") != actual["date"]:
        return None
    w = prev["data"]["weather"]
    err_max = actual["temp_max_c"] - w["temp_max_c"]
    err_min = actual["temp_min_c"] - w["temp_min_c"]
    worst = max(abs(err_max), abs(err_min))
    if worst <= 1:
        verdict = ("صدقت", "Spot on", "hit")
    elif worst <= 2:
        verdict = ("قريبة", "Close", "near")
    else:
        verdict = ("أخطأت", "Missed", "miss")
    return {
        "date": actual["date"],
        "forecast_max_c": w["temp_max_c"], "actual_max_c": actual["temp_max_c"], "error_max_c": err_max,
        "forecast_min_c": w["temp_min_c"], "actual_min_c": actual["temp_min_c"], "error_min_c": err_min,
        "forecast_rain_pct": w["rain_chance_pct"], "actual_rain_mm": actual["rain_mm"],
        "verdict_ar": verdict[0], "verdict_en": verdict[1], "grade": verdict[2],
    }


def stats(records: list[dict]) -> dict:
    checks = [r["data"]["yesterday_check"] for r in records if r.get("data", {}).get("yesterday_check")]
    if not checks:
        return {"days": 0}
    within2 = sum(1 for c in checks if max(abs(c["error_max_c"]), abs(c["error_min_c"])) <= 2)
    mae = sum(abs(c["error_max_c"]) for c in checks) / len(checks)
    return {"days": len(checks), "within_2c": within2, "within_2c_pct": round(100 * within2 / len(checks)),
            "mean_error_max_c": round(mae, 1)}
