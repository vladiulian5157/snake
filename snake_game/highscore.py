"""Persistent per-board high scores stored in a small JSON file."""

from __future__ import annotations

import json
from pathlib import Path


class HighScores:
    def __init__(self, path: str | Path) -> None:
        self.path = Path(path)
        self._scores: dict[str, int] = {}
        self.load()

    def load(self) -> None:
        """Read the file; a missing or corrupt file just means 'no scores yet'."""
        self._scores = {}
        try:
            data = json.loads(self.path.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            return
        if isinstance(data, dict):
            self._scores = {
                str(name): value
                for name, value in data.items()
                if isinstance(value, int) and not isinstance(value, bool) and value >= 0
            }

    def get(self, board: str) -> int:
        return self._scores.get(board, 0)

    def submit(self, board: str, score: int) -> bool:
        """Store the score if it beats the board's record. Returns True on a new record."""
        if score <= self.get(board):
            return False
        self._scores[board] = score
        self.save()
        return True

    def save(self) -> bool:
        tmp = self.path.with_suffix(".tmp")
        try:
            tmp.write_text(json.dumps(self._scores, indent=2, sort_keys=True), encoding="utf-8")
            tmp.replace(self.path)  # atomic: never leaves a half-written file behind
        except OSError:
            return False
        return True
