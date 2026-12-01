import json
from pathlib import Path
import unittest


ROOT = Path(__file__).resolve().parents[1]
QLINKS = ROOT / "plugins" / "phase" / "skins" / "Q-Links.json"
COLUMNS = ((13, 9, 5, 1), (14, 10, 6, 2), (15, 11, 7, 3), (16, 12, 8, 4))
SLOTS = {f"Q-Link {i}" for i in range(1, 17)}


class QLinkTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.qlinks = json.loads(QLINKS.read_text(encoding="utf-8"))

    def test_program_banks(self):
        links = self.qlinks["Program Mode Q-Links"]
        self.assertEqual(set(links), SLOTS)
        banks = [[links[f"Q-Link {slot}"] for slot in column] for column in COLUMNS]
        self.assertEqual(banks, [
            [5, 15, 2, 3],
            [6, 7, 8, 13],
            [9, 10, 11, 12],
            [14, 21, 23, 0],
        ])

    def test_screen_banks(self):
        screen = self.qlinks["Screen Mode Q-Links"]["map"]
        self.assertEqual([(entry["Tab"], entry["SubTab"]) for entry in screen],
                         [(1, 1), (2, 1)])
        for entry in screen:
            with self.subTest(tab=entry["Tab"]):
                links = entry["Q-Links"]
                self.assertEqual(entry["Bank Direction"], "Column")
                self.assertEqual(set(links), SLOTS)
                self.assertEqual({slot for slot, param in links.items() if param == 0},
                                 {"Q-Link 2"} if entry["Tab"] == 1 else set())
                self.assertTrue(all(0 <= param <= 31 for param in links.values()))


if __name__ == "__main__":
    unittest.main()
