"""Board configuration: data class, JSON loading and validation."""

from __future__ import annotations

import json
from collections import deque
from dataclasses import dataclass
from pathlib import Path

Point = tuple[int, int]

PROJECT_ROOT = Path(__file__).resolve().parent.parent
BOARDS_DIR = PROJECT_ROOT / "boards"
DEFAULT_BOARD = BOARDS_DIR / "default.json"

MIN_SIZE = 8
MAX_SIZE = 50
INITIAL_LENGTH = 3


class ConfigError(ValueError):
    """Raised when a board description is missing, malformed or inconsistent."""


@dataclass(frozen=True)
class BoardConfig:
    width: int
    height: int
    obstacles: frozenset[Point] = frozenset()
    name: str = "Custom"

    def in_bounds(self, p: Point) -> bool:
        return 0 <= p[0] < self.width and 0 <= p[1] < self.height

    def start_snake(self) -> list[Point]:
        """Initial snake, head first, heading right from the board centre."""
        cx, cy = self.width // 2, self.height // 2
        return [(cx - i, cy) for i in range(INITIAL_LENGTH)]


def validate_board(config: BoardConfig) -> None:
    """Raise ConfigError if the board cannot be played."""
    if not (MIN_SIZE <= config.width <= MAX_SIZE and MIN_SIZE <= config.height <= MAX_SIZE):
        raise ConfigError(
            f"board size must be between {MIN_SIZE} and {MAX_SIZE} cells per side "
            f"(got {config.width}x{config.height})"
        )
    for p in sorted(config.obstacles):
        if not config.in_bounds(p):
            raise ConfigError(f"obstacle {list(p)} is outside the board")
    snake = config.start_snake()
    if any(p in config.obstacles for p in snake):
        raise ConfigError("an obstacle overlaps the snake's starting position")
    cx, cy = snake[0]
    if any((cx + i, cy) in config.obstacles for i in range(1, 4)):
        raise ConfigError("obstacles block the snake's starting runway")
    if len(config.obstacles) > 0.4 * config.width * config.height:
        raise ConfigError("too many obstacles (at most 40% of the board)")
    _check_connected(config, snake[0])


def _check_connected(config: BoardConfig, start: Point) -> None:
    """Every free cell must be reachable, otherwise food could spawn in a sealed pocket."""
    free = config.width * config.height - len(config.obstacles)
    seen = {start}
    queue = deque([start])
    while queue:
        x, y = queue.popleft()
        for nxt in ((x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)):
            if config.in_bounds(nxt) and nxt not in config.obstacles and nxt not in seen:
                seen.add(nxt)
                queue.append(nxt)
    if len(seen) != free:
        raise ConfigError(f"{free - len(seen)} free cells are unreachable (sealed-off area)")


def parse_board(data: object, default_name: str = "Custom") -> BoardConfig:
    """Build a validated BoardConfig from decoded JSON."""
    if not isinstance(data, dict):
        raise ConfigError("the JSON root must be an object")
    try:
        width, height = int(data["width"]), int(data["height"])
    except KeyError as exc:
        raise ConfigError(f"missing key {exc.args[0]!r}") from exc
    except (TypeError, ValueError) as exc:
        raise ConfigError("'width' and 'height' must be integers") from exc

    raw = data.get("obstacles", [])
    if not isinstance(raw, list):
        raise ConfigError("'obstacles' must be a list of [x, y] pairs")
    obstacles: set[Point] = set()
    for item in raw:
        if (
            not isinstance(item, (list, tuple))
            or len(item) != 2
            or not all(isinstance(v, int) and not isinstance(v, bool) for v in item)
        ):
            raise ConfigError(f"invalid obstacle {item!r}, expected [x, y]")
        point = (item[0], item[1])
        if point in obstacles:
            raise ConfigError(f"duplicate obstacle {list(point)}")
        obstacles.add(point)

    name = str(data.get("name", default_name)).strip() or default_name
    config = BoardConfig(width, height, frozenset(obstacles), name)
    validate_board(config)
    return config


def load_board(path: str | Path) -> BoardConfig:
    """Read and validate a board JSON file."""
    path = Path(path)
    try:
        with path.open(encoding="utf-8") as fh:
            data = json.load(fh)
    except OSError as exc:
        raise ConfigError(f"cannot read {path}: {exc.strerror or exc}") from exc
    except json.JSONDecodeError as exc:
        raise ConfigError(f"{path.name}: invalid JSON ({exc})") from exc
    try:
        return parse_board(data, default_name=path.stem.replace("_", " ").title())
    except ConfigError as exc:
        raise ConfigError(f"{path.name}: {exc}") from exc


def discover_boards(directory: str | Path = BOARDS_DIR) -> list[BoardConfig]:
    """All valid boards in a directory (invalid files are skipped), sorted by file name."""
    boards: list[BoardConfig] = []
    names: set[str] = set()
    for path in sorted(Path(directory).glob("*.json")):
        try:
            board = load_board(path)
        except ConfigError:
            continue
        if board.name not in names:
            names.add(board.name)
            boards.append(board)
    return boards
