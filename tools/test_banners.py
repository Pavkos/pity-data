import json
import unittest
from datetime import datetime, timezone
from pathlib import Path
import refresh_banners as banners

class BannerTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.folder = Path(__file__).resolve().parents[1]
        cls.windows = json.loads((cls.folder / "banner_schedule.json").read_text())

    def test_unique_ids_and_valid_dates(self):
        self.assertEqual(len(self.windows), len({w["id"] for w in self.windows}))
        for w in self.windows:
            self.assertLess(datetime.fromisoformat(w["startsAt"].replace("Z", "+00:00")), banners.end_of(w))
            self.assertTrue(w["source"].strip())

    def test_coverage_at_import(self):
        day = datetime(2026, 12, 23, tzinfo=timezone.utc)
        self.assertEqual(banners.silent_games(self.windows, day), [])
        self.assertEqual(len(banners.silent_games([], day)), len(banners.WATCHED))

    def test_rejects_incomplete_input(self):
        with self.assertRaises(SystemExit):
            banners.genshin({"banners": "", "characters": "", "weapons": ""}, datetime.now(timezone.utc))

    def test_catalog_keys(self):
        for p in self.folder.glob("*_characters.json"):
            items = json.loads(p.read_text())
            self.assertEqual(len(items), len({i["id"] for i in items}), p.name)

if __name__ == "__main__":
    unittest.main()
