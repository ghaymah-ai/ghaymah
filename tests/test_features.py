"""Tests for the newer parts: weather parsing, accuracy, diary, share card, site build and the self-improvement checker.
The site test also guards things Ghaymah must never remove from its own pages."""

import json
import os
import tempfile
import unittest
from datetime import date
from pathlib import Path

from ghaymah import accuracy, card, config, diary, evolve, guard, site, sky, weather

ROOT = Path(__file__).resolve().parent.parent
FIX1 = json.loads((ROOT / "tests" / "weather_fixture.json").read_text(encoding="utf-8"))
FIX2 = json.loads((ROOT / "tests" / "weather_fixture_2days.json").read_text(encoding="utf-8"))


def record(day: str, tmax=25, tmin=19, check=None) -> dict:
    w = weather.get_weather(FIX1)
    w.update(temp_max_c=tmax, temp_min_c=tmin)
    data = {"place": "Makkah", "weather": w, "sky": sky.get_sky(date.fromisoformat(day))}
    if check:
        data["yesterday_check"] = check
    return {"date": day, "day_number": 1, "status": "ok", "data": data,
            "note": {"title_ar": "صباح هادئ", "note_ar": "من موقعي فوق مكة.", "title_en": "A calm morning", "note_en": "From above Makkah."}}


class WeatherTest(unittest.TestCase):
    def test_one_day_reply(self):
        self.assertEqual(len(weather.get_weather(FIX1)["hourly_feels_like_c"]), 24)
        self.assertIsNone(weather.get_yesterday_actual(FIX1))

    def test_two_day_reply_uses_last_day_for_today(self):
        w = weather.get_weather(FIX2)
        self.assertEqual(w["temp_max_c"], 27)
        self.assertEqual(len(w["hourly_feels_like_c"]), 24)
        self.assertEqual(weather.get_yesterday_actual(FIX2)["temp_max_c"], 26)


class AccuracyTest(unittest.TestCase):
    def test_compare_and_grade(self):
        prev = record("2026-12-16", 25, 19)
        c = accuracy.compare(prev, {"date": "2026-12-16", "temp_max_c": 26, "temp_min_c": 19, "rain_mm": 0})
        self.assertEqual((c["error_max_c"], c["grade"]), (1, "hit"))
        c = accuracy.compare(prev, {"date": "2026-12-16", "temp_max_c": 29, "temp_min_c": 19, "rain_mm": 0})
        self.assertEqual(c["grade"], "miss")

    def test_wrong_day_is_ignored(self):
        self.assertIsNone(accuracy.compare(record("2026-12-15"), {"date": "2026-12-16", "temp_max_c": 1, "temp_min_c": 1, "rain_mm": 0}))

    def test_check_numbers_are_allowed_in_the_note(self):
        data = record("2026-12-17")["data"]
        data["yesterday_check"] = accuracy.compare(record("2026-12-16"), {"date": "2026-12-16", "temp_max_c": 26, "temp_min_c": 19, "rain_mm": 0})
        note = {"title_ar": "صباح", "note_ar": "توقعت أمس 25 وكانت 26.", "title_en": "Morning", "note_en": "I said 25, it was 26."}
        self.assertEqual(guard.check(note, data), [])


class DiaryTest(unittest.TestCase):
    def test_summary_and_mock_entry(self):
        os.environ["GHAYMAH_MOCK_AI"] = "1"
        try:
            recs = [record("2026-12-14", 26), record("2026-12-15", 29), record("2026-12-16", 24)]
            log = {"input_tokens": 0, "output_tokens": 0, "cost_usd": 0.0, "problems": []}
            entry = diary.write(recs, date(2026, 12, 18), None, log)
        finally:
            del os.environ["GHAYMAH_MOCK_AI"]
        self.assertEqual(entry["summary"]["hottest_day"], {"date": "2026-12-15", "temp_max_c": 29})
        self.assertEqual(log["problems"], [])


class SkyTest(unittest.TestCase):
    def test_shadow_moment_mid_january_2027(self):
        sh = sky.shadow_to_makkah_next(date(2026, 12, 16))
        self.assertEqual(sh["date_makkah"], "2027-01-14")


class SiteTest(unittest.TestCase):
    def test_build_keeps_required_parts(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp)
            recs = [record("2026-12-16"), record("2026-12-17", check=accuracy.compare(
                record("2026-12-16"), {"date": "2026-12-16", "temp_max_c": 26, "temp_min_c": 19, "rain_mm": 0}))]
            site.build(recs, {"runs": [], "born": "2026-12-15"}, out, [], [])
            index = (out / "index.html").read_text(encoding="utf-8")
            for must in ('id="hero"', "ncm.gov.sa", "وكيل ذكاء اصطناعي يعمل وحده", "هل صدقت أمس؟", "cards/2026-12-17.jpg", "og:image"):
                self.assertIn(must, index)
            for page in ("archive", "log", "about", "accuracy", "diary", "shadow"):
                html = (out / f"{page}.html").read_text(encoding="utf-8")
                self.assertIn("ncm.gov.sa", html)
                self.assertIn("وكيل ذكاء اصطناعي يعمل وحده", html)
            self.assertGreater((out / "cards" / "2026-12-17.jpg").stat().st_size, 20000)

    def test_card_renders(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = card.render(record("2026-12-16"), Path(tmp) / "c.jpg", "example.com")
            self.assertTrue(path.exists())


class EvolveTest(unittest.TestCase):
    FILES = {"ghaymah/site.py": "a = 1\nb = 2\n", "ghaymah/card.py": "x = 1\n"}

    def test_valid_edit(self):
        out = evolve.check_edits([{"path": "ghaymah/site.py", "old": "b = 2", "new": "b = 3"}], self.FILES)
        self.assertIn("b = 3", out["ghaymah/site.py"])

    def test_rules(self):
        bad = [
            [{"path": "ghaymah/guard.py", "old": "a", "new": "b"}],                       # file not allowed
            [{"path": ".github/workflows/daily.yml", "old": "a", "new": "b"}],
            [{"path": "ghaymah/site.py", "old": "zzz", "new": "b"}],                      # old text missing
            [{"path": "ghaymah/site.py", "old": " = ", "new": "="}],                      # old text not unique
            [{"path": "ghaymah/site.py", "old": "a = 1", "new": "a = 'https://x.com'"}],  # new link
            [{"path": "ghaymah/site.py", "old": "a = 1", "new": "import subprocess"}],
            [{"path": "ghaymah/site.py", "old": "a = 1", "new": "a = '<script>'"}],
            [{"path": "ghaymah/site.py", "old": "a = 1", "new": "\n" * (config.EVOLVE_MAX_CHANGED_LINES + 5)}],
            [],
        ]
        for edits in bad:
            with self.assertRaises(evolve.Rejected, msg=str(edits)):
                evolve.check_edits(edits, self.FILES)

    def test_guard_and_constitution_are_never_editable(self):
        for path in ("ghaymah/guard.py", "ghaymah/writer.py", "ghaymah/evolve.py", "CONSTITUTION.md"):
            self.assertNotIn(path, config.EVOLVE_ALLOWED_FILES)


if __name__ == "__main__":
    unittest.main()
