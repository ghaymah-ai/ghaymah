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


def write_note(data: dict, feedback: list[str] | None = None) -> tuple[dict, dict]:
    """Return (note, usage). usage has input/output tokens and cost in USD."""
    if os.environ.get("GHAYMAH_MOCK_AI"):
        return _mock(data), {"input_tokens": 0, "output_tokens": 0, "cost_usd": 0.0}

    import anthropic

    user = "Today's data (JSON):\n" + json.dumps(data, ensure_ascii=False, indent=1)
    if feedback:
        user += "\n\nYour previous draft was rejected by the safety check for these reasons. Fix them:\n- " + "\n- ".join(feedback)

    client = anthropic.Anthropic()  # reads ANTHROPIC_API_KEY from the environment
    msg = client.messages.create(
        model=config.MODEL,
        max_tokens=4000,  # Haiku 5.5 may think before answering; thinking uses this budget too
        system=SYSTEM,
        messages=[{"role": "user", "content": user}],
    )
    text = "".join(b.text for b in msg.content if b.type == "text")
    cost = (msg.usage.input_tokens * config.PRICE_IN_PER_MTOK + msg.usage.output_tokens * config.PRICE_OUT_PER_MTOK) / 1_000_000
    usage = {"input_tokens": msg.usage.input_tokens, "output_tokens": msg.usage.output_tokens, "cost_usd": round(cost, 6)}
    try:
        return _parse(text), usage
    except Exception as exc:
        kinds = ",".join(b.type for b in msg.content) or "none"
        raise DraftError(f"{exc} (stop_reason={msg.stop_reason}, blocks={kinds}, text={text[:80]!r})", usage) from exc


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
