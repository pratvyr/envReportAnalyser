import sys, unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from env_report_analyser.extraction import extract
from env_report_analyser.scoring import band_for, score_severity


class TestExtraction(unittest.TestCase):
    def test_pollutants_detected(self):
        e = extract("An oil spill and sewage entered the river.")
        self.assertIn("oil spill", e.pollutants)
        self.assertIn("sewage", e.pollutants)

    def test_media_air_water_soil(self):
        e = extract("Smoke in the air, sewage in the river water, chemicals in the soil.")
        self.assertEqual(set(e.media), {"air", "water", "soil"})

    def test_dates_multiple_formats(self):
        e = extract("Seen on 2026-12-28 and again 29 Dec 2026 and 30/12/2026.")
        self.assertIn("2026-12-28", e.dates)
        self.assertTrue(any("29" in d for d in e.dates))
        self.assertIn("30/12/2026", e.dates)

    def test_location_after_preposition(self):
        e = extract("Thick smog covered homes in Rohini today.")
        self.assertIn("Rohini", e.locations)

    def test_vulnerable_groups(self):
        e = extract("Children at the school and elderly near the hospital coughed.")
        self.assertIn("children", e.vulnerable_groups)
        self.assertIn("school", e.vulnerable_groups)

    def test_empty_and_whitespace(self):
        for t in ("", "   \n\t "):
            e = extract(t)
            self.assertEqual(e.pollutants, [])
            self.assertEqual(e.locations, [])

    def test_unicode_text(self):
        e = extract("धुआँ और smoke in Delhi — café के पास smog था।")
        self.assertIn("smoke", e.pollutants)
        self.assertIn("air", e.media)


class TestScoring(unittest.TestCase):
    def test_severe_scores_higher_than_minor(self):
        severe = "Toxic chemical leak, evacuation, workers hospitalised, hazardous fumes."
        minor = "A small minor litter pile, contained and under control."
        s1 = score_severity(extract(severe), severe)
        s2 = score_severity(extract(minor), minor)
        self.assertGreater(s1.score, s2.score)
        self.assertIn(s1.band, ("high", "critical"))

    def test_score_clamped_0_100(self):
        text = ("oil spill sewage smoke toxic hazardous severe critical emergency "
                "evacuation deaths died hospitalised dead fish widespread spreading "
                "school hospital children elderly river soil air chemical leak chlorine")
        s = score_severity(extract(text), text)
        self.assertLessEqual(s.score, 100)
        self.assertGreaterEqual(s.score, 0)

    def test_reasons_are_transparent(self):
        text = "Severe smoke near a school."
        s = score_severity(extract(text), text)
        self.assertTrue(any("severe" in r for r in s.reasons))
        self.assertTrue(any("vulnerable" in r for r in s.reasons))

    def test_empty_scores_zero(self):
        self.assertEqual(score_severity(extract(""), "").score, 0)

    def test_bands(self):
        self.assertEqual(band_for(0), "low")
        self.assertEqual(band_for(30), "moderate")
        self.assertEqual(band_for(50), "high")
        self.assertEqual(band_for(90), "critical")


if __name__ == "__main__":
    unittest.main()
