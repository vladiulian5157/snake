"""Canvas rendering of the board with smooth (interpolated) snake movement."""

from __future__ import annotations

import math
import tkinter as tk

from .config import BoardConfig, Point
from .model import GameState, Status

BG_A, BG_B = "#2c4a2c", "#294629"
OBSTACLE_FILL, OBSTACLE_EDGE, OBSTACLE_CORE = "#8a8f9a", "#4f535c", "#a4a9b3"
FOOD_COLOR, FOOD_SHINE = "#ef4444", "#fecaca"
BODY_COLOR, HEAD_COLOR = "#3fb950", "#7ee787"
CRASH_COLOR = "#ff2d2d"
FONT = "Helvetica"
EFFECT_SECONDS = 0.35


def ease(t: float) -> float:
    """Smoothstep easing: starts and ends slowly."""
    t = max(0.0, min(1.0, t))
    return t * t * (3 - 2 * t)


def lerp(a: float, b: float, t: float) -> float:
    return a + (b - a) * t


class BoardRenderer:
    """Draws a GameState on a canvas. Static items (grid, obstacles) are drawn once."""

    def __init__(self, canvas: tk.Canvas, config: BoardConfig, cell: int = 32) -> None:
        self.canvas = canvas
        self._effects: list[tuple[Point, float]] = []
        self.configure(config, cell)

    @property
    def width_px(self) -> int:
        return self.config.width * self.cell

    @property
    def height_px(self) -> int:
        return self.config.height * self.cell

    def configure(self, config: BoardConfig, cell: int) -> None:
        """(Re)size the canvas for a board / cell size and redraw the static layer."""
        self.config = config
        self.cell = cell
        self.canvas.config(width=self.width_px, height=self.height_px)
        self.draw_static()

    # ----------------------------------------------------------------- static
    def _box(self, p: Point, inset: float = 0) -> tuple[float, float, float, float]:
        c = self.cell
        return (p[0] * c + inset, p[1] * c + inset, (p[0] + 1) * c - inset, (p[1] + 1) * c - inset)

    def draw_static(self) -> None:
        c = self.canvas
        c.delete("static")
        for y in range(self.config.height):
            for x in range(self.config.width):
                color = BG_A if (x + y) % 2 == 0 else BG_B
                c.create_rectangle(*self._box((x, y)), fill=color, outline="", tags="static")
        for p in self.config.obstacles:
            c.create_rectangle(
                *self._box(p, 1), fill=OBSTACLE_FILL, outline=OBSTACLE_EDGE, width=2, tags="static"
            )
            c.create_rectangle(
                *self._box(p, 1 + self.cell * 0.2), fill=OBSTACLE_CORE, outline="", tags="static"
            )
        c.tag_lower("static")

    # ---------------------------------------------------------------- dynamic
    def draw(
        self,
        state: GameState,
        prev_snake: list[Point],
        progress: float,
        now: float,
        eaten: Point | None = None,
    ) -> None:
        """Draw food and snake. `progress` (0..1) is how far the snake has glided from
        `prev_snake` to its current cells; `eaten` is food that was just swallowed."""
        self.canvas.delete("dyn")
        t = ease(progress)
        if eaten is not None:
            self._draw_food(eaten, 1 - t, now)
        if state.food is not None:
            self._draw_food(state.food, t if eaten is not None else 1.0, now)
        self._draw_snake(state, prev_snake, t)
        self._draw_effects(now)
        if state.status not in (Status.RUNNING, Status.WON):
            self._draw_collision(state, now)

    def _draw_food(self, p: Point, scale: float, now: float) -> None:
        if scale <= 0.02:
            return
        cell = self.cell
        cx, cy = (p[0] + 0.5) * cell, (p[1] + 0.5) * cell
        scale *= 1 + 0.07 * math.sin(now * 6)  # gentle pulsing
        r = cell * 0.34 * scale
        self.canvas.create_oval(cx - r, cy - r, cx + r, cy + r, fill=FOOD_COLOR, outline="", tags="dyn")
        s = r * 0.4
        self.canvas.create_oval(
            cx - r * 0.55, cy - r * 0.6, cx - r * 0.55 + s, cy - r * 0.6 + s,
            fill=FOOD_SHINE, outline="", tags="dyn",
        )

    def _draw_snake(self, state: GameState, prev: list[Point], t: float) -> None:
        cell = self.cell
        points = []
        for i, (x, y) in enumerate(state.snake):
            px, py = prev[i] if i < len(prev) else (prev[-1] if prev else (x, y))
            points.append(((lerp(px, x, t) + 0.5) * cell, (lerp(py, y, t) + 0.5) * cell))
        flat = [coord for pt in points for coord in pt]
        self.canvas.create_line(
            *flat, width=cell * 0.7, fill=BODY_COLOR, capstyle=tk.ROUND, joinstyle=tk.ROUND, tags="dyn"
        )
        hx, hy = points[0]
        r = cell * 0.42
        dead = state.status not in (Status.RUNNING, Status.WON)
        self.canvas.create_oval(
            hx - r, hy - r, hx + r, hy + r,
            fill="#ff8a8a" if dead else HEAD_COLOR, outline="", tags="dyn",
        )
        fx, fy = state.direction.value  # forward
        sx, sy = -fy, fx  # sideways
        for side in (-1, 1):
            ex = hx + fx * cell * 0.16 + sx * side * cell * 0.17
            ey = hy + fy * cell * 0.16 + sy * side * cell * 0.17
            er = cell * 0.1
            self.canvas.create_oval(ex - er, ey - er, ex + er, ey + er, fill="white", outline="", tags="dyn")
            pr = er * 0.5
            px_, py_ = ex + fx * er * 0.4, ey + fy * er * 0.4
            self.canvas.create_oval(px_ - pr, py_ - pr, px_ + pr, py_ + pr, fill="#111", outline="", tags="dyn")

    def _draw_collision(self, state: GameState, now: float) -> None:
        """Pulsing red highlight on whatever the snake crashed into."""
        pulse = 0.5 + 0.5 * math.sin(now * 9)
        c, cell = self.canvas, self.cell
        hx, hy = state.snake[0]
        r = cell * (0.5 + 0.08 * pulse)
        cx, cy = (hx + 0.5) * cell, (hy + 0.5) * cell
        c.create_oval(cx - r, cy - r, cx + r, cy + r, outline=CRASH_COLOR, width=3, tags="dyn")
        if state.status is Status.HIT_WALL:
            dx, dy = state.direction.value
            if dx:
                x = min(max((hx + (1 if dx > 0 else 0)) * cell, 3), self.width_px - 3)
                c.create_line(x, hy * cell, x, (hy + 1) * cell, fill=CRASH_COLOR, width=6 + 4 * pulse, tags="dyn")
            else:
                y = min(max((hy + (1 if dy > 0 else 0)) * cell, 3), self.height_px - 3)
                c.create_line(hx * cell, y, (hx + 1) * cell, y, fill=CRASH_COLOR, width=6 + 4 * pulse, tags="dyn")
        elif state.collision is not None:  # obstacle or own body
            x0, y0, x1, y1 = self._box(state.collision, 2)
            width = 3 + 2 * pulse
            c.create_rectangle(x0, y0, x1, y1, outline=CRASH_COLOR, width=width, tags="dyn")
            c.create_line(x0, y0, x1, y1, fill=CRASH_COLOR, width=width, tags="dyn")
            c.create_line(x0, y1, x1, y0, fill=CRASH_COLOR, width=width, tags="dyn")

    def draw_overlay(self, lines: list[str], anchor: str = "center") -> None:
        """Message panel: first line is the title, the rest are smaller text lines."""
        if not lines:
            return
        c = self.canvas
        w, h = self.width_px, self.height_px
        panel_w = min(w - 16, 520)
        chars = max(10, int((panel_w - 24) / 7.5))
        body = lines[1:]
        wraps = [max(1, math.ceil(len(line) / chars)) for line in body]
        panel_h = 56 + 20 * sum(wraps) + 14
        cy = h / 2 if anchor == "center" else h - panel_h / 2 - 8
        x0, x1 = (w - panel_w) / 2, (w + panel_w) / 2
        y0 = cy - panel_h / 2
        c.create_rectangle(x0, y0, x1, y0 + panel_h, fill="#101418", outline="#e5e7eb", width=2, tags="dyn")
        c.create_text(w / 2, y0 + 28, text=lines[0], fill="white", font=(FONT, 20, "bold"),
                      width=panel_w - 24, tags="dyn")
        y = y0 + 54
        for line, n in zip(body, wraps):
            c.create_text(w / 2, y, text=line, fill="#d1d5db", font=(FONT, 12), anchor="n",
                          width=panel_w - 24, justify="center", tags="dyn")
            y += 20 * n

    # ---------------------------------------------------------------- effects
    def add_eat_effect(self, p: Point, now: float) -> None:
        self._effects.append((p, now))

    def _draw_effects(self, now: float) -> None:
        alive = []
        for p, t0 in self._effects:
            age = (now - t0) / EFFECT_SECONDS
            if age >= 1:
                continue
            alive.append((p, t0))
            cx, cy = (p[0] + 0.5) * self.cell, (p[1] + 0.5) * self.cell
            r = self.cell * (0.3 + 0.8 * age)
            self.canvas.create_oval(cx - r, cy - r, cx + r, cy + r, outline=FOOD_COLOR,
                                    width=max(1, 4 * (1 - age)), tags="dyn")
        self._effects = alive
