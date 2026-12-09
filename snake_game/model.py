"""Game model: snake movement, food spawning and collision rules (no UI code)."""

from __future__ import annotations

import random
from collections import deque
from dataclasses import dataclass
from enum import Enum

from .config import BoardConfig, Point

POINTS_PER_FOOD = 10
UNDO_DEPTH = 10


class Direction(Enum):
    UP = (0, -1)
    DOWN = (0, 1)
    LEFT = (-1, 0)
    RIGHT = (1, 0)

    @property
    def opposite(self) -> "Direction":
        dx, dy = self.value
        return Direction((-dx, -dy))


class Status(Enum):
    RUNNING = "running"
    HIT_WALL = "hit_wall"
    HIT_OBSTACLE = "hit_obstacle"
    HIT_SELF = "hit_self"
    WON = "won"  # the snake fills the whole board


class StepResult(Enum):
    MOVED = "moved"
    ATE = "ate"
    DIED = "died"
    WON = "won"


@dataclass(frozen=True)
class Snapshot:
    """Everything needed to rewind the game by one move."""

    snake: tuple[Point, ...]
    direction: Direction
    pending: tuple[Direction, ...]
    food: Point | None
    score: int
    foods_eaten: int


class GameState:
    """One round of Snake on a given board. The snake list is ordered head first."""

    MAX_QUEUED_TURNS = 2

    def __init__(self, config: BoardConfig, rng: random.Random | None = None) -> None:
        self.config = config
        self.rng = rng or random.Random()
        self.snake: list[Point] = config.start_snake()
        self.direction = Direction.RIGHT
        self._pending: deque[Direction] = deque()
        self.status = Status.RUNNING
        self.collision: Point | None = None  # cell the head tried to enter when it died
        self.score = 0
        self.foods_eaten = 0
        self._history: deque[Snapshot] = deque(maxlen=UNDO_DEPTH)
        self.food: Point | None = self._spawn_food()

    # ------------------------------------------------------------------ queries
    @property
    def is_over(self) -> bool:
        return self.status is not Status.RUNNING

    def free_cells(self) -> list[Point]:
        taken = set(self.snake) | self.config.obstacles
        return [
            (x, y)
            for y in range(self.config.height)
            for x in range(self.config.width)
            if (x, y) not in taken
        ]

    # ----------------------------------------------------------------- commands
    def turn(self, direction: Direction) -> bool:
        """Queue a turn. Reversing onto itself or repeating the heading is ignored."""
        last = self._pending[-1] if self._pending else self.direction
        if direction in (last, last.opposite) or len(self._pending) >= self.MAX_QUEUED_TURNS:
            return False
        self._pending.append(direction)
        return True

    def step(self) -> StepResult:
        """Advance the game by one cell."""
        if self.is_over:
            return StepResult.WON if self.status is Status.WON else StepResult.DIED
        self._history.append(self.snapshot())
        if self._pending:
            self.direction = self._pending.popleft()
        dx, dy = self.direction.value
        hx, hy = self.snake[0]
        new_head = (hx + dx, hy + dy)
        grows = new_head == self.food

        if not self.config.in_bounds(new_head):
            return self._die(Status.HIT_WALL, new_head)
        if new_head in self.config.obstacles:
            return self._die(Status.HIT_OBSTACLE, new_head)
        # The tail cell is vacated this tick (unless we grow), so moving into it is legal.
        body = self.snake if grows else self.snake[:-1]
        if new_head in body:
            return self._die(Status.HIT_SELF, new_head)

        self.snake.insert(0, new_head)
        if not grows:
            self.snake.pop()
            return StepResult.MOVED
        self.score += POINTS_PER_FOOD
        self.foods_eaten += 1
        self.food = self._spawn_food()
        if self.food is None:
            self.status = Status.WON
            return StepResult.WON
        return StepResult.ATE

    # ---------------------------------------------------------------- internals
    def _die(self, status: Status, cell: Point) -> StepResult:
        self.status = status
        self.collision = cell
        return StepResult.DIED

    def _spawn_food(self) -> Point | None:
        cells = self.free_cells()
        return self.rng.choice(cells) if cells else None

    # --------------------------------------------------------------------- undo
    def snapshot(self) -> Snapshot:
        return Snapshot(
            tuple(self.snake),
            self.direction,
            tuple(self._pending),
            self.food,
            self.score,
            self.foods_eaten,
        )

    @property
    def can_undo(self) -> bool:
        return bool(self._history)

    def undo(self) -> bool:
        """Rewind the last move (also reverts a fatal one). Returns False if no history."""
        if not self._history:
            return False
        snap = self._history.pop()
        self.snake = list(snap.snake)
        self.direction = snap.direction
        self._pending = deque(snap.pending)
        self.food = snap.food
        self.score = snap.score
        self.foods_eaten = snap.foods_eaten
        self.status = Status.RUNNING
        self.collision = None
        return True
