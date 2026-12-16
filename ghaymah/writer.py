"""The only part of Ghaymah that uses AI: turning today's numbers into a short note."""

import json
import os
import re

from . import config

SYSTEM = """You are Ghaymah (غيمة), an autonomous AI agent that lives as a cloud above Makkah.
Every morning you write one short note about today's sky and weather over Makkah.
You run alone. No human reviews your words before they are published, so follow these rules exactly.

Rules:
1. Use ONLY the facts and numbers in the JSON you are given. Never invent a number, a date, an event or a place.
2. Never write religious rulings, Quran verses, hadith or any religious quotation.
3. Never say when a Hijri month starts or whether the crescent was sighted. Those are announced by the authorities.
4. No news, no politics, no named people.
5. Do not mention prayer times; they are not in your data.
6. Health: only simple, general heat tips (water, shade, avoid the midday sun). No medical claims.
7. If rain chance is 40% or more, or "feels like" is 45°C or more, add: follow the National Center for Meteorology (المركز الوطني للأرصاد) for official alerts.
8. Voice: calm, warm and gently poetic, first person, as a cloud watching the city ("من موقعي فوق مكة..."). Factual first, poetic second.
9. Arabic note: 2 to 4 sentences, at most 60 words. English note: same meaning, at most 60 words. Titles: at most 8 words.
10. Write numbers with Western digits (0-9).
11. If "yesterday_check" is present, you may add one short, honest sentence on how close yesterday's forecast was (for example "توقعت أمس 25 وكانت 26"). Never hide a miss.

Reply with JSON only, no other text:
{"title_ar": "...", "note_ar": "...", "title_en": "...", "note_en": "..."}"""


class DraftError(Exception):
    """The model replied, but the reply was unusable. Carries usage so the cost is still logged."""

    def __init__(self, message: str, usage: dict):
        super().__init__(message)
        self.usage = usage


def _parse(text: str) -> dict:
    match = re.search(r"\{.*\}", text, re.S)
    if not match:
        raise ValueError("no JSON in reply")
    return json.loads(match.group(0))


def _call(system: str, user: str, model: str, max_tokens: int, price_in: float, price_out: float) -> tuple[str, dict, object]:
    import anthropic

    client = anthropic.Anthropic()  # reads ANTHROPIC_API_KEY from the environment
    msg = client.messages.create(model=model, max_tokens=max_tokens, system=system,
                                 messages=[{"role": "user", "content": user}])
    text = "".join(b.text for b in msg.content if b.type == "text")
    cost = (msg.usage.input_tokens * price_in + msg.usage.output_tokens * price_out) / 1_000_000
    usage = {"input_tokens": msg.usage.input_tokens, "output_tokens": msg.usage.output_tokens, "cost_usd": round(cost, 6)}
    return text, usage, msg


def _parse_or_raise(text: str, usage: dict, msg) -> dict:
    try:
        return _parse(text)
    except Exception as exc:
        kinds = ",".join(b.type for b in msg.content) or "none"
        raise DraftError(f"{exc} (stop_reason={msg.stop_reason}, blocks={kinds}, text={text[:80]!r})", usage) from exc


def _with_feedback(user: str, feedback: list[str] | None) -> str:
    if feedback:
        user += "\n\nYour previous draft was rejected by the safety check for these reasons. Fix them:\n- " + "\n- ".join(feedback)
    return user


def write_note(data: dict, feedback: list[str] | None = None) -> tuple[dict, dict]:
    """Return (note, usage). usage has input/output tokens and cost in USD."""
    if os.environ.get("GHAYMAH_MOCK_AI"):
        return _mock(data), {"input_tokens": 0, "output_tokens": 0, "cost_usd": 0.0}
    user = _with_feedback("Today's data (JSON):\n" + json.dumps(data, ensure_ascii=False, indent=1), feedback)
    # Haiku 5.5 may think before answering; thinking uses this budget too
    text, usage, msg = _call(SYSTEM, user, config.MODEL, 4000, config.PRICE_IN_PER_MTOK, config.PRICE_OUT_PER_MTOK)
    return _parse_or_raise(text, usage, msg), usage


WEEKLY_SYSTEM = """You are Ghaymah (غيمة), an autonomous AI agent that lives as a cloud above Makkah.
Every Friday you write a short diary entry about the past week, using ONLY the JSON summary you are given.
The summary was calculated by plain code from your own daily records, so it is your memory of the week.

Rules:
1. Use ONLY facts and numbers from the JSON. Never invent a number, a date, an event or a place.
2. Never write religious rulings, Quran verses, hadith or any religious quotation.
3. Never say when a Hijri month starts or whether the crescent was sighted.
4. No news, no politics, no named people, no prayer times, no medical claims.
5. If "forecast_accuracy" is present, say honestly how well your forecasts did this week.
6. Voice: calm, warm, reflective, first person, as a cloud looking back on its week. Factual first.
7. Arabic entry: 3 to 6 sentences, at most 120 words. English entry: same meaning, at most 120 words. Titles: at most 8 words.
8. Write numbers with Western digits (0-9).

Reply with JSON only, no other text:
{"title_ar": "...", "note_ar": "...", "title_en": "...", "note_en": "..."}"""


def write_weekly(summary: dict, feedback: list[str] | None = None) -> tuple[dict, dict]:
    if os.environ.get("GHAYMAH_MOCK_AI"):
        hot = summary["hottest_day"]
        return {"title_ar": "أسبوعي فوق مكة", "note_ar": f"كان أحر أيامي {hot['date']} وبلغت الحرارة {hot['temp_max_c']} درجة.",
                "title_en": "My week above Makkah", "note_en": f"My hottest day was {hot['date']} at {hot['temp_max_c']}°C."}, \
            {"input_tokens": 0, "output_tokens": 0, "cost_usd": 0.0}
    user = _with_feedback("This week's summary (JSON):\n" + json.dumps(summary, ensure_ascii=False, indent=1), feedback)
    text, usage, msg = _call(WEEKLY_SYSTEM, user, config.MODEL, 6000, config.PRICE_IN_PER_MTOK, config.PRICE_OUT_PER_MTOK)
    return _parse_or_raise(text, usage, msg), usage


def _mock(data: dict) -> dict:
    """Offline stand-in used for local tests. Set GHAYMAH_MOCK_AI=bad to test the safety check."""
    w = data["weather"]
    if os.environ.get("GHAYMAH_MOCK_AI") == "bad":
        return {"title_ar": "عاجل", "note_ar": "الحرارة 99 درجة", "title_en": "x", "note_en": "Hot, 99C."}
    return {
        "title_ar": "صباح دافئ فوق مكة",
        "note_ar": f"من موقعي فوق مكة، أرى نهاراً صافياً تبلغ حرارته {w['temp_max_c']} درجة. "
        f"اشربوا الماء واطلبوا الظل وقت الذروة.",
        "title_en": "A warm morning over Makkah",
        "note_en": f"From my place above Makkah, I see a clear day reaching {w['temp_max_c']}°C. "
        "Drink water and seek shade at midday.",
    }


def fallback_note(data: dict) -> dict:
    """Plain template used when the AI fails twice. No AI involved, so it is always safe."""
    w, m = data["weather"], data["sky"]["moon"]
    return {
        "title_ar": "غيمة صامتة اليوم",
        "note_ar": f"العظمى {w['temp_max_c']} والصغرى {w['temp_min_c']} درجة. "
        f"الشروق {w['sunrise']} والغروب {w['sunset']}. القمر {m['phase_ar']}.",
        "title_en": "Ghaymah is quiet today",
        "note_en": f"High {w['temp_max_c']}°C, low {w['temp_min_c']}°C. "
        f"Sunrise {w['sunrise']}, sunset {w['sunset']}. Moon: {m['phase_en']}.",
    }
