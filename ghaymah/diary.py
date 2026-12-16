"""Ghaymah's weekly diary. Plain code turns the last 7 daily records into a summary (Ghaymah's memory),
then the AI writes a reflective entry from that summary only, checked by the same guard as the daily note."""

from datetime import date, timedelta

from . import accuracy, config, guard, writer


def summarize(records: list[dict], today: date, previous: dict | None = None) -> dict | None:
    start = today - timedelta(days=6)
    week = sorted((r for r in records if start.isoformat() <= r["date"] <= today.isoformat()), key=lambda r: r["date"])
    if not week:
        return None
    w = lambda r: r["data"]["weather"]
    hottest = max(week, key=lambda r: w(r)["temp_max_c"])
    coolest = min(week, key=lambda r: w(r)["temp_min_c"])
    wettest = max(week, key=lambda r: w(r)["rain_chance_pct"])
    first_moon, last_moon = week[0]["data"]["sky"]["moon"], week[-1]["data"]["sky"]["moon"]
    summary = {
        "week": f"{start.isoformat()} to {today.isoformat()}",
        "week_start": start.isoformat(), "week_end": today.isoformat(),
        "days_recorded": len(week),
        "hottest_day": {"date": hottest["date"], "temp_max_c": w(hottest)["temp_max_c"]},
        "coolest_night": {"date": coolest["date"], "temp_min_c": w(coolest)["temp_min_c"]},
        "average_max_c": round(sum(w(r)["temp_max_c"] for r in week) / len(week)),
        "highest_rain_chance": {"date": wettest["date"], "pct": w(wettest)["rain_chance_pct"]},
        "moon": {"start": {"date": week[0]["date"], "phase_en": first_moon["phase_en"], "phase_ar": first_moon["phase_ar"],
                           "illumination_pct": first_moon["illumination_pct"]},
                 "end": {"date": week[-1]["date"], "phase_en": last_moon["phase_en"], "phase_ar": last_moon["phase_ar"],
                         "illumination_pct": last_moon["illumination_pct"]},
                 "next_full_moon": last_moon["next_full_moon"]},
        "kaaba_zenith_next": week[-1]["data"]["sky"].get("kaaba_zenith_next"),
        "my_age_days": week[-1].get("day_number"),
    }
    acc = accuracy.stats(week)
    if acc["days"]:
        summary["forecast_accuracy"] = acc
    if previous:
        summary["last_week_title_en"] = previous["note"]["title_en"]
    return summary


def write(records: list[dict], today: date, previous: dict | None, run_log: dict) -> dict | None:
    """Return a diary record, or None if there is nothing to write or the AI failed the checks."""
    summary = summarize(records, today, previous)
    if not summary:
        return None
    feedback = None
    for attempt in range(1, config.MAX_ATTEMPTS + 1):
        try:
            draft, usage = writer.write_weekly(summary, feedback)
            for k in ("input_tokens", "output_tokens", "cost_usd"):
                run_log[k] += usage[k]
            problems = guard.check(draft, summary, max_words=config.DIARY_MAX_WORDS)
        except writer.DraftError as exc:
            for k in ("input_tokens", "output_tokens", "cost_usd"):
                run_log[k] += exc.usage[k]
            problems = [f"writer: {exc}"]
        except Exception as exc:
            problems = [f"writer: {exc}"]
        if not problems:
            return {"date": today.isoformat(), "summary": summary, "note": draft}
        run_log["problems"] += [f"diary try {attempt}: {p}" for p in problems]
        feedback = problems
    return None
