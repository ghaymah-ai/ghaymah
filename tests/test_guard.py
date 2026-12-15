import unittest

from ghaymah import guard

DATA = {"weather": {"temp_max_c": 31, "temp_min_c": 20, "sunrise": "06:51"}, "sky": {"date": "2026-12-16"}}


def note(ar="من موقعي فوق مكة أرى 31 درجة.", en="From above Makkah I see 31°C."):
    return {"title_ar": "صباح دافئ", "note_ar": ar, "title_en": "Warm morning", "note_en": en}


class GuardTest(unittest.TestCase):
    def test_clean_note_passes(self):
        self.assertEqual(guard.check(note(), DATA), [])

    def test_invented_number_fails(self):
        self.assertTrue(guard.check(note(ar="الحرارة 44 درجة"), DATA))

    def test_arabic_digits_are_checked(self):
        self.assertEqual(guard.check(note(ar="الحرارة ٣١ درجة"), DATA), [])
        self.assertTrue(guard.check(note(ar="الحرارة ٤٤ درجة"), DATA))

    def test_banned_topic_fails(self):
        self.assertTrue(guard.check(note(ar="هذه فتوى عن الطقس"), DATA))
        self.assertTrue(guard.check(note(en="A hadith says"), DATA))

    def test_haram_mosque_is_allowed(self):
        self.assertEqual(guard.check(note(ar="الغيم فوق المسجد الحرام والحرارة 31 درجة"), DATA), [])

    def test_links_and_markup_fail(self):
        self.assertTrue(guard.check(note(en="see https://x.com"), DATA))
        self.assertTrue(guard.check(note(en="<script>"), DATA))

    def test_missing_field_fails(self):
        self.assertTrue(guard.check({"title_ar": "x"}, DATA))


if __name__ == "__main__":
    unittest.main()
