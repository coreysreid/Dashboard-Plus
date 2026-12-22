"""Tests for decision 0332: the Nguyen example household is in the gallery, loads cleanly, enables only modules that load, and holds no real-looking identifiers."""
import re
import tomllib
import unittest

from support import EXAMPLE_HOUSEHOLDS, ROOT
from dashboard.core import modules
import load_example
import make_demo_household
import make_screenshots

FILE = ROOT / "examples" / "households" / "nguyen.toml"


class NguyenGalleryTests(unittest.TestCase):
    def test_it_is_in_the_gallery_lists_and_has_its_own_stages(self):
        self.assertIn("nguyen", make_screenshots.HOUSEHOLDS)
        self.assertIn("nguyen", make_screenshots.LOCALES)
        self.assertIn("nguyen", make_screenshots.FEATURED)
        own = [name for name, _, _, action in make_screenshots.STAGES if action and action.get("only") == "nguyen"]
        self.assertEqual(own, ["17c-pet-weights-all", "17d-pet-timeline"])
        gallery = (ROOT / "docs" / "EXAMPLES.md").read_text(encoding="utf-8")
        self.assertIn("The Nguyen household", gallery)
        for name in own:
            self.assertIn(f"screenshots/nguyen/{name}.png", gallery)
            self.assertTrue((ROOT / "docs" / "screenshots" / "nguyen" / f"{name}.png").exists())

    def test_every_module_it_enables_loads(self):
        found, problems = modules.discover(ROOT / "modules")
        self.assertFalse(problems)
        known = {m.name for m in found}
        enabled = load_example.read("nguyen")["setup"]["modules"]
        self.assertTrue(enabled)
        self.assertLessEqual(set(enabled), known)

    def test_the_featured_records_exist(self):
        data = tomllib.loads(FILE.read_text(encoding="utf-8"))
        featured = make_screenshots.FEATURED["nguyen"]
        self.assertIn(featured["person"], data["setup"]["people"])
        self.assertIn(featured["pet"], [p["name"] for p in data["setup"]["pets"]])
        self.assertIn(featured["vehicle"], [v["name"] for v in data["vehicles"]["vehicles"]])
        self.assertIn(featured["item"], [i["name"] for i in data["stock"]["items"]])

    def test_no_real_looking_identifiers(self):
        text = FILE.read_text(encoding="utf-8")
        self.assertEqual(set(re.findall(r"[\w.+-]+@[\w.-]+", text)) - {m for m in re.findall(r"[\w.+-]+@example\.com", text)}, set())
        for phone in set(re.findall(r"\b0\d{3} \d{3} \d{3}\b", text)):
            self.assertTrue(phone.startswith("0491 57"), phone)
        self.assertNotRegex(text, r"https?://")
        self.assertNotRegex(text, r"\b\d{9,}\b")

    def test_it_is_deterministic_and_listed(self):
        self.assertIn("nguyen", EXAMPLE_HOUSEHOLDS)
        self.assertEqual(make_demo_household.build(), make_demo_household.build())


if __name__ == "__main__":
    unittest.main()
