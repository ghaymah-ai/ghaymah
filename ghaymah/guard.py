"""Hard rules checked by plain code after the AI writes. The AI cannot talk its way past these."""

import json
import re

AR_DIGITS = str.maketrans("٠١٢٣٤٥٦٧٨٩٫", "0123456789.")

# Topics Ghaymah must never touch (see CONSTITUTION.md)
BANNED = [
    # religious rulings and quotations
    "فتوى", "فتاوى", "حلال", "حرام", "يجب شرعا", "يجب شرعاً", "قال الله", "قال تعالى", "قال رسول",
    "حديث", "آية", "سورة", "fatwa", "hadith", "verse", "surah", "quran says",
    # month starts are announced by the authorities, not by Ghaymah
    "بداية رمضان", "غرة", "ثبوت", "رؤية الهلال", "start of ramadan", "moon sighting",
    # news, politics, official warnings
    "عاجل", "breaking", "تحذير رسمي", "official warning", "إنذار",
    # prayer times are not calculated here
    "أوقات الصلاة", "موعد الأذان", "prayer time",
]

MAX_WORDS = 90


def _numbers_in(text: str) -> list[float]:
    text = text.translate(AR_DIGITS)
    return [float(n.replace(",", ".")) for n in re.findall(r"\d+(?:[.,]\d+)?", text)]


def _allowed_numbers(data: dict) -> set[float]:
    """Every number that appears anywhere in the data Ghaymah was given."""
    raw = json.dumps(data, ensure_ascii=False)
    allowed = set(_numbers_in(raw))
    allowed |= {round(n) for n in allowed}
    # dates written naturally: "28 May" -> 28, "2027-05-28" -> 5 and 28
    for part in re.findall(r"\d{4}-\d{2}-\d{2}", raw):
        y, m, d = part.split("-")
        allowed |= {float(y), float(m), float(d)}
    allowed |= {12.0}  # "12 hours" style clock talk around noon
    return allowed


def check(note: dict, data: dict, max_words: int = MAX_WORDS) -> list[str]:
    """Return a list of problems. Empty list means the note may be published."""
    problems = []
    for key in ("title_ar", "note_ar", "title_en", "note_en"):
        if not isinstance(note.get(key), str) or not note[key].strip():
            problems.append(f"missing {key}")
    if problems:
        return problems

    allowed = _allowed_numbers(data)
    for key in ("title_ar", "note_ar", "title_en", "note_en"):
        text = note[key]
        low = text.lower()
        for word in BANNED:
            # whole words only, so "المسجد الحرام" does not trip "حرام" and "universe" does not trip "verse"
            if re.search(rf"(?<!\w){re.escape(word.lower())}(?!\w)", low):
                problems.append(f"{key}: banned phrase '{word}'")
        for n in _numbers_in(text):
            if not any(abs(n - a) < 0.051 for a in allowed):
                problems.append(f"{key}: number {n:g} is not in today's data")
        if key.startswith("note") and len(text.split()) > max_words:
            problems.append(f"{key}: too long ({len(text.split())} words)")
        if "<" in text or "http" in low:
            problems.append(f"{key}: contains markup or a link")
    return problems
