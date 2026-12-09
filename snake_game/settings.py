"""User settings (speed, cell size, undo allowance, sound, board) saved as JSON."""

from __future__ import annotations

import json
from dataclasses import dataclass, field
from pathlib import Path

SPEED_RANGE = (3, 20)  # moves per second
CELL_RANGE = (16, 48)  # pixels
UNDO_RANGE = (0, 5)  # undos per round


def _clamp(value: object, bounds: tuple[int, int], default: int) -> int:
    if isinstance(value, int) and not isinstance(value, bool):
        return max(bounds[0], min(bounds[1], value))
    return default


@dataclass
class Settings:
    speed: int = 8
    cell_size: int = 32
    max_undos: int = 3
    sound: bool = True
    board: str = "Pillars"
    path: Path | None = field(default=None, repr=False, compare=False)

    @classmethod
    def load(cls, path: str | Path) -> "Settings":
        """Load settings; unknown, missing or invalid values fall back to defaults."""
        s = cls(path=Path(path))
        try:
            data = json.loads(s.path.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            return s
        if not isinstance(data, dict):
            return s
        s.speed = _clamp(data.get("speed"), SPEED_RANGE, s.speed)
        s.cell_size = _clamp(data.get("cell_size"), CELL_RANGE, s.cell_size)
        s.max_undos = _clamp(data.get("max_undos"), UNDO_RANGE, s.max_undos)
        if isinstance(data.get("sound"), bool):
            s.sound = data["sound"]
        if isinstance(data.get("board"), str):
            s.board = data["board"]
        return s

    def save(self) -> bool:
        if self.path is None:
            return False
        payload = {
            "speed": self.speed,
            "cell_size": self.cell_size,
            "max_undos": self.max_undos,
            "sound": self.sound,
            "board": self.board,
        }
        try:
            self.path.write_text(json.dumps(payload, indent=2), encoding="utf-8")
        except OSError:
            return False
        return True
