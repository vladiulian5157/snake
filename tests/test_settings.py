import json
import tempfile
import unittest
from pathlib import Path

from snake_game.settings import CELL_RANGE, SPEED_RANGE, Settings


class SettingsTests(unittest.TestCase):
    def test_defaults_when_missing(self):
        with tempfile.TemporaryDirectory() as tmp:
            s = Settings.load(Path(tmp) / "none.json")
            self.assertEqual((s.speed, s.cell_size, s.max_undos, s.sound), (8, 32, 3, True))

    def test_round_trip(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "s.json"
            s = Settings.load(path)
            s.speed, s.board, s.sound = 12, "Maze", False
            self.assertTrue(s.save())
            again = Settings.load(path)
            self.assertEqual((again.speed, again.board, again.sound), (12, "Maze", False))

    def test_values_are_clamped_and_validated(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "s.json"
            path.write_text(json.dumps({"speed": 999, "cell_size": 1, "max_undos": "x", "sound": 1}))
            s = Settings.load(path)
            self.assertEqual(s.speed, SPEED_RANGE[1])
            self.assertEqual(s.cell_size, CELL_RANGE[0])
            self.assertEqual(s.max_undos, 3)
            self.assertTrue(s.sound)
