"""One daily run of Ghaymah: gather facts -> write -> check -> save -> rebuild site."""

import json
import os
import sys
import traceback
from datetime import datetime, timedelta, timezone
from pathlib import Path

from . import accuracy, config, diary, guard, site, sky, weather, writer

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data"
DAYS = DATA / "days"
DIARY = DATA / "diary"
STATE = DATA / "state.json"


def load_state() -> dict:
    return json.loads(STATE.read_text(encoding="utf-8")) if STATE.exists() else {"runs": []}


def save_json(path: Path, obj) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(obj, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")


def run() -> int:
    now_utc = datetime.now(timezone.utc)
    today = (now_utc + timedelta(hours=config.UTC_OFFSET_HOURS)).date()
    if os.environ.get("GHAYMAH_TODAY"):  # tests only: pretend it is another day
        today = datetime.fromisoformat(os.environ["GHAYMAH_TODAY"]).date()
    state = load_state()
    state.setdefault("born", today.isoformat())
    run_log = {"run_utc": now_utc.isoformat(timespec="seconds"), "date": today.isoformat(), "model": config.MODEL,
               "attempts": 0, "input_tokens": 0, "output_tokens": 0, "cost_usd": 0.0, "problems": []}

    try:
        raw = weather.fetch_raw()
        data = {"place": "Makkah, near the Kaaba", "weather": weather.get_weather(raw), "sky": sky.get_sky(today)}
    except Exception as exc:  # no data -> publish nothing new, but log it
        run_log.update(status="error", problems=[f"data: {exc}"])
        state["runs"].append(run_log)
        save_json(STATE, state)
        traceback.print_exc()
        rebuild(state)
        return 1

    # Was I right yesterday? Plain code, no AI. Shown to the writer so it can be honest about it.
    try:
        prev_path = DAYS / f"{(today - timedelta(days=1)).isoformat()}.json"
        prev = json.loads(prev_path.read_text(encoding="utf-8")) if prev_path.exists() else None
        check = accuracy.compare(prev, weather.get_yesterday_actual(raw))
        if check:
            data["yesterday_check"] = check
    except Exception as exc:
        run_log["problems"].append(f"accuracy: {exc}")

    note, feedback = None, None
    for attempt in range(1, config.MAX_ATTEMPTS + 1):
        run_log["attempts"] = attempt
        try:
            draft, usage = writer.write_note(data, feedback)
            for k in ("input_tokens", "output_tokens", "cost_usd"):
                run_log[k] += usage[k]
            problems = guard.check(draft, data)
        except writer.DraftError as exc:
            for k in ("input_tokens", "output_tokens", "cost_usd"):
                run_log[k] += exc.usage[k]
            problems = [f"writer: {exc}"]
        except Exception as exc:
            problems = [f"writer: {exc}"]
        if not problems:
            note = draft
            break
        run_log["problems"] += [f"try {attempt}: {p}" for p in problems]
        feedback = problems

    status = "ok" if note else "fallback"
    if not note:
        note = writer.fallback_note(data)
    run_log["status"] = status
    run_log["cost_usd"] = round(run_log["cost_usd"], 6)

    day_number = (today - datetime.fromisoformat(state["born"]).date()).days + 1
    save_json(DAYS / f"{today.isoformat()}.json",
              {"date": today.isoformat(), "day_number": day_number, "status": status, "note": note, "data": data})

    # Weekly diary on Fridays (or when forced from the "Run workflow" button)
    if today.weekday() == config.DIARY_WEEKDAY or os.environ.get("GHAYMAH_FORCE_DIARY"):
        try:
            records = [json.loads(p.read_text(encoding="utf-8")) for p in sorted(DAYS.glob("*.json"))]
            olds = sorted(DIARY.glob("*.json")) if DIARY.exists() else []
            previous = next((json.loads(p.read_text(encoding="utf-8")) for p in reversed(olds) if p.stem < today.isoformat()), None)
            entry = diary.write(records, today, previous, run_log)
            if entry:
                save_json(DIARY / f"{today.isoformat()}.json", entry)
                run_log["diary"] = "ok"
            else:
                run_log["diary"] = "skipped"
        except Exception as exc:
            run_log["problems"].append(f"diary: {exc}")
            run_log["diary"] = "error"
        run_log["cost_usd"] = round(run_log["cost_usd"], 6)

    state["runs"].append(run_log)
    save_json(STATE, state)
    rebuild(state)
    print(json.dumps(run_log, ensure_ascii=False, indent=1))
    return 0


def rebuild(state: dict) -> None:
    records = [json.loads(p.read_text(encoding="utf-8")) for p in sorted(DAYS.glob("*.json"))] if DAYS.exists() else []
    diaries = [json.loads(p.read_text(encoding="utf-8")) for p in sorted(DIARY.glob("*.json"))] if DIARY.exists() else []
    evo = DATA / "evolve.json"
    evolutions = json.loads(evo.read_text(encoding="utf-8")) if evo.exists() else []
    site.build(records, state, ROOT / config.SITE_DIR, diaries, evolutions)


if __name__ == "__main__":
    sys.exit(run())
