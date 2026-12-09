import json
import tempfile
import unittest
from pathlib import Path

from snake_game.config import (
    BOARDS_DIR, DEFAULT_BOARD, ConfigError, load_board, parse_board,
)


class ParseTests(unittest.TestCase):
    def test_valid(self):
        cfg = parse_board({"name": "T", "width": 10, "height": 9, "obstacles": [[1, 1], [2, 3]]})
        self.assertEqual((cfg.name, cfg.width, cfg.height), ("T", 10, 9))
        self.assertEqual(cfg.obstacles, frozenset({(1, 1), (2, 3)}))

    def test_missing_key(self):
        with self.assertRaises(ConfigError):
            parse_board({"width": 10})

    def test_bad_types(self):
        for data in ([], {"width": "x", "height": 10}, {"width": 10, "height": 10, "obstacles": 5},
                     {"width": 10, "height": 10, "obstacles": [[1]]},
                     {"width": 10, "height": 10, "obstacles": [["a", 1]]}):
            with self.assertRaises(ConfigError, msg=str(data)):
                parse_board(data)

    def test_size_limits(self):
        for size in (3, 7, 51):
            with self.assertRaises(ConfigError):
                parse_board({"width": size, "height": 10})

    def test_obstacle_outside_board(self):
        with self.assertRaises(ConfigError):
            parse_board({"width": 10, "height": 10, "obstacles": [[10, 0]]})

    def test_obstacle_on_snake_start(self):
        with self.assertRaises(ConfigError):
            parse_board({"width": 10, "height": 10, "obstacles": [[4, 5]]})


class LoadTests(unittest.TestCase):
    def test_default_board_loads(self):
        cfg = load_board(DEFAULT_BOARD)
        self.assertGreater(len(cfg.obstacles), 0)

    def test_invalid_json_and_missing_file(self):
        with tempfile.TemporaryDirectory() as tmp:
            bad = Path(tmp) / "bad.json"
            bad.write_text("{not json")
            with self.assertRaises(ConfigError):
                load_board(bad)
            with self.assertRaises(ConfigError):
                load_board(Path(tmp) / "missing.json")

    def test_name_defaults_to_file_name(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "my_board.json"
            path.write_text(json.dumps({"width": 10, "height": 10}))
            self.assertEqual(load_board(path).name, "My Board")


if __name__ == "__main__":
    unittest.main()
