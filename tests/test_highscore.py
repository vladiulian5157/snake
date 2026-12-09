import json
import tempfile
import unittest
from pathlib import Path

from snake_game.highscore import HighScores


class HighScoreTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.path = Path(self.tmp.name) / "hs.json"

    def tearDown(self):
        self.tmp.cleanup()

    def test_missing_file(self):
        self.assertEqual(HighScores(self.path).get("A"), 0)

    def test_submit_persists(self):
        hs = HighScores(self.path)
        self.assertTrue(hs.submit("A", 40))
        self.assertFalse(hs.submit("A", 40))
        self.assertFalse(hs.submit("A", 10))
        self.assertTrue(hs.submit("A", 70))
        self.assertEqual(HighScores(self.path).get("A"), 70)

    def test_scores_are_per_board(self):
        hs = HighScores(self.path)
        hs.submit("A", 40)
        self.assertEqual(HighScores(self.path).get("B"), 0)

    def test_corrupt_file_is_ignored(self):
        self.path.write_text("{{{")
        self.assertEqual(HighScores(self.path).get("A"), 0)

    def test_invalid_entries_are_dropped(self):
        self.path.write_text(json.dumps({"A": 5, "B": "x", "C": -3, "D": True}))
        hs = HighScores(self.path)
        self.assertEqual((hs.get("A"), hs.get("B"), hs.get("C"), hs.get("D")), (5, 0, 0, 0))
