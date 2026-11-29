"""Təmizləmə funksiyalarının vahid testləri. İşə salmaq: python -m unittest discover tests"""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

from cleaning import CATEGORY_MAP, CITY_MAP, map_value, normalize_key, parse_date, parse_price


class TestParseDate(unittest.TestCase):
    def test_iso_t(self):
        self.assertEqual(parse_date("2026-10-28T03:29:40"), "2026-10-28 03:29:40")

    def test_iso_space(self):
        self.assertEqual(parse_date("2026-08-07 18:59:00"), "2026-08-07 18:59:00")

    def test_dotted_is_day_first(self):
        self.assertEqual(parse_date("05.10.2026 22:15"), "2026-10-05 22:15:00")

    def test_slash_date_only(self):
        self.assertEqual(parse_date("14/03/2025"), "2025-03-14 00:00:00")

    def test_garbage_returns_none(self):
        self.assertIsNone(parse_date("not a date"))


class TestParsePrice(unittest.TestCase):
    def test_variants(self):
        self.assertEqual(parse_price("22 AZN"), 22.0)
        self.assertEqual(parse_price("25,00"), 25.0)
        self.assertEqual(parse_price("12.5 AZN"), 12.5)

    def test_empty_is_none(self):
        self.assertIsNone(parse_price(""))


class TestNormalizing(unittest.TestCase):
    def test_turkic_dotted_I(self):
        self.assertEqual(normalize_key("BƏDİİ"), "bədii")

    def test_strip_and_lower(self):
        self.assertEqual(normalize_key("  baku "), "baku")

    def test_all_city_spellings_map_to_five_cities(self):
        raw = [" Bakı", "Bakı", "Baki", "BAKU", "baku ", "Sumqayıt", "Gence", "Sumqayit",
               "Gəncə", "GANJA", "Şəki", "SUMGAIT", "Sheki", "Lənkəran", "Lenkeran"]
        warnings = []
        result = {map_value(r, CITY_MAP, "şəhər", warnings) for r in raw}
        self.assertEqual(result, {"Bakı", "Sumqayıt", "Gəncə", "Şəki", "Lənkəran"})
        self.assertEqual(warnings, [])

    def test_all_category_spellings_map_to_five_categories(self):
        raw = ["Biznes", "Tarix", "Uşaq kitabları", "texnologiya", "TARIX", "IT", "biznes ",
               "usaq kitablari", "bədii ədəbiyyat", "BƏDİİ", "Texnologiya"]
        warnings = []
        result = {map_value(r, CATEGORY_MAP, "kateqoriya", warnings) for r in raw}
        self.assertEqual(len(result), 5)
        self.assertEqual(warnings, [])

    def test_unknown_value_warns_instead_of_silently_passing(self):
        warnings = []
        map_value("Paris", CITY_MAP, "şəhər", warnings)
        self.assertEqual(len(warnings), 1)


if __name__ == "__main__":
    unittest.main()
