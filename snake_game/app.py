"""Tkinter front end: window, input handling, game loop and round flow."""

from __future__ import annotations

import time
import tkinter as tk
from tkinter import ttk

from .audio import Sound
from .config import BoardConfig
from .highscore import HighScores
from .model import Direction, GameState, Status, StepResult
from .model import POINTS_PER_FOOD
from .renderer import BoardRenderer
from .session import Session
from .settings import CELL_RANGE, SPEED_RANGE, UNDO_RANGE, Settings

READY, RUNNING, PAUSED, OVER = "ready", "running", "paused", "over"
SUMMARY = "summary"
FRAME_MS = 15  # render loop (~60 fps); game moves happen every `tick_s` seconds

KEY_DIRECTIONS = {
    "up": Direction.UP, "w": Direction.UP,
    "down": Direction.DOWN, "s": Direction.DOWN,
    "left": Direction.LEFT, "a": Direction.LEFT,
    "right": Direction.RIGHT, "d": Direction.RIGHT,
}
CRASH_TEXT = {
    Status.HIT_WALL: "You hit the wall",
    Status.HIT_OBSTACLE: "You hit an obstacle",
    Status.HIT_SELF: "You bit yourself",
}


class SnakeApp:
    def __init__(
        self,
        root: tk.Tk,
        config: BoardConfig,
        scores: HighScores,
        settings: Settings,
        boards: list[BoardConfig],
    ) -> None:
        self.root = root
        self.config = config
        self.settings = settings
        self.boards = boards
        self.sound = Sound(root, settings.sound)
        self.tick_s = 1.0 / settings.speed
        cell = settings.cell_size
        self.scores = scores
        self.session = Session()
        self.last_tick = 0.0
        self._temp_message = ""
        self._temp_job: str | None = None

        root.title("Snake")
        root.resizable(False, False)
        self.hud = ttk.Label(root, anchor="w", padding=(8, 6), font=("Helvetica", 11))
        self.hud.pack(fill="x")
        self.canvas = tk.Canvas(root, highlightthickness=0, bg="#1b261b")
        self.canvas.pack()
        self.renderer = BoardRenderer(self.canvas, config, cell)
        self.hud.config(wraplength=self.renderer.width_px)
        self.message = ttk.Label(root, anchor="center", padding=(8, 4))
        self.message.pack(fill="x")
        self.buttons = ttk.Frame(root, padding=(8, 0, 8, 8))
        self.buttons.pack(fill="x")

        root.bind("<KeyPress>", self._on_key)
        self._new_round()
        self._frame()

    # ------------------------------------------------------------ round control
    def _new_round(self) -> None:
        self.state = GameState(self.config)
        self.prev = list(self.state.snake)
        self.eaten = None
        self.mode = READY
        self.round_was_best = False
        self.new_record = False
        self.undos_left = self.settings.max_undos
        self._refresh_ui()

    def restart(self) -> None:
        self._new_round()

    def next_round(self) -> None:
        self._new_round()

    def end_session(self) -> None:
        self.mode = SUMMARY
        self._refresh_ui()

    def new_session(self) -> None:
        self.session = Session()
        self._new_round()

    def _start_or_resume(self) -> None:
        self.prev = list(self.state.snake)
        self.eaten = None
        self.last_tick = time.perf_counter()
        self.mode = RUNNING
        self._refresh_ui()

    def _toggle_pause(self) -> None:
        if self.mode == RUNNING:
            self.mode = PAUSED
            self._refresh_ui()
        elif self.mode in (READY, PAUSED):
            self._start_or_resume()

    # -------------------------------------------------------------------- input
    def _on_key(self, event: tk.Event) -> None:
        key = event.keysym.lower()
        if self.mode == SUMMARY:
            if key == "return":
                self.new_session()
            elif key == "escape":
                self.root.destroy()
            return
        direction = KEY_DIRECTIONS.get(key)
        if direction is not None:
            if self.mode in (READY, PAUSED, RUNNING):
                self.state.turn(direction)
                if self.mode != RUNNING and direction != self.state.direction.opposite:
                    self._start_or_resume()
            return
        if key in ("space", "p"):
            self._toggle_pause()
        elif key == "r":
            self.restart()
        elif key == "return" and self.mode == OVER:
            self.restart()
        elif key == "escape" and self.mode == OVER:
            self.end_session()
        elif key == "u" or (key == "z" and event.state & 0x4):
            self.undo()
        elif key == "m":
            self.settings.sound = self.sound.enabled = not self.sound.enabled
            self._flash_message("Sound on" if self.sound.enabled else "Sound off")
        elif key in ("o", "f2"):
            self.open_settings()

    # --------------------------------------------------------------- game loop
    def _frame(self) -> None:
        now = time.perf_counter()
        if self.mode == RUNNING and now - self.last_tick >= self.tick_s:
            self.last_tick += self.tick_s
            if now - self.last_tick >= self.tick_s:  # fell behind (e.g. window being dragged)
                self.last_tick = now
            self._tick(now)
        progress = 1.0
        if self.mode == RUNNING:
            progress = (now - self.last_tick) / self.tick_s
        self.renderer.draw(self.state, self.prev, progress, now, self.eaten)
        self.renderer.draw_overlay(self._overlay_lines(), "bottom" if self.mode in (READY, PAUSED) else "center")
        self.root.after(FRAME_MS, self._frame)

    def _tick(self, now: float) -> None:
        old_food = self.state.food
        self.prev = list(self.state.snake)
        result = self.state.step()
        self.eaten = old_food if result in (StepResult.ATE, StepResult.WON) else None
        if self.eaten is not None:
            self.sound.play("eat")
            self.renderer.add_eat_effect(self.eaten, now)
            self._flash_message(f"Yum! +{POINTS_PER_FOOD}")
        if self.state.is_over:
            self._finish_round()
        else:
            self._update_hud()

    def _finish_round(self) -> None:
        self.mode = OVER
        self.round_was_best = self.session.finish_round(self.state.score)
        self.new_record = self.scores.submit(self.config.name, self.state.score)
        won = self.state.status is Status.WON
        self.sound.play("record" if self.new_record else "win" if won else "die")
        self._refresh_ui()

    # ----------------------------------------------------------------------- UI
    def _refresh_ui(self) -> None:
        self._update_hud()
        self.message.config(text=self._status_text())
        for child in self.buttons.winfo_children():
            child.destroy()
        for label, command in self._button_specs():
            ttk.Button(self.buttons, text=label, command=command, takefocus=False).pack(side="left", padx=4)

    def _button_specs(self) -> list[tuple[str, object]]:
        if self.mode in (READY, RUNNING, PAUSED):
            specs = [("Start / Pause (Space)", self._toggle_pause), ("Restart (R)", self.restart)]
            specs.append((f"Undo (U): {self.undos_left}", self.undo))
        else:
            if self.mode == SUMMARY:
                return [("New session (Enter)", self.new_session), ("Quit (Esc)", self.root.destroy)]
            specs = [("Next round (Enter)", self.next_round), ("End session (Esc)", self.end_session)]
        specs.append(("Settings (O)", self.open_settings))
        return specs

    def _status_text(self) -> str:
        if self._temp_message and self.mode in (READY, RUNNING, PAUSED):
            return self._temp_message
        if self.mode == READY:
            return "Steer with the arrow keys or WASD"
        if self.mode == RUNNING:
            return "Space pauses, R restarts"
        if self.mode == PAUSED:
            return "Paused"
        if self.mode == SUMMARY:
            return "Session finished"
        if self.state.status is Status.WON:
            return "The board is full - perfect game!"
        return CRASH_TEXT.get(self.state.status, "")

    def _overlay_lines(self) -> list[str]:
        if self.mode == READY:
            return ["Ready?", "Press an arrow key or Space to start"]
        if self.mode == PAUSED:
            return ["Paused", "Press Space to resume"]
        if self.mode == SUMMARY:
            s = self.session
            lines = ["Session over", f"Rounds played: {s.rounds_played}",
                     f"Total score: {s.total_score}", f"Best round: {s.best_score}"]
            lines.append(f"High score on {self.config.name}: {self.scores.get(self.config.name)}")
            return lines + ["Enter: new session   Esc: quit"]
        if self.mode == OVER:
            won = self.state.status is Status.WON
            lines = ["You win!" if won else "Game over"]
            lines.append(f"Score: {self.state.score}")
            if not won:
                lines.append(CRASH_TEXT.get(self.state.status, ""))
            if self.new_record:
                lines.append("New high score!")
            if self.round_was_best and not self.new_record:
                lines.append("Best round of this session!")
            lines.append("Enter: next round   Esc: end session")
            return lines
        return []

    def _update_hud(self) -> None:
        playing = self.mode in (READY, RUNNING, PAUSED)
        parts = []
        rounds = self.session.round_number if playing else self.session.rounds_played
        parts.append(f"Round {rounds}")
        parts.append(f"Score {self.state.score}")
        parts.append(f"Length {len(self.state.snake)}")
        live = self.state.score if playing else 0  # the running round isn't in the session yet
        parts.append(f"Session best {max(self.session.best_score, live)}")
        parts.append(f"Total {self.session.total_score + live}")
        parts.append(f"High score {max(self.scores.get(self.config.name), self.state.score)}")
        parts.append(f"Undos {self.undos_left}")
        self.hud.config(text="   |   ".join(parts))

    # --------------------------------------------------------------------- undo
    def undo(self) -> None:
        if self.mode not in (RUNNING, PAUSED):
            return
        if self.settings.max_undos == 0:
            self._flash_message("Undo is disabled in the settings")
        elif self.undos_left <= 0:
            self._flash_message("No undos left this round")
        elif not self.state.undo():
            self._flash_message("Nothing to undo")
        else:
            self.undos_left -= 1
            self.prev = list(self.state.snake)
            self.eaten = None
            self.mode = PAUSED
            self._flash_message("Move undone - press Space to continue")
        self._refresh_ui()

    # ----------------------------------------------------------------- messages
    def _flash_message(self, text: str, ms: int = 1400) -> None:
        self._temp_message = text
        self.message.config(text=text)
        if self._temp_job is not None:
            self.root.after_cancel(self._temp_job)
        self._temp_job = self.root.after(ms, self._clear_flash)

    def _clear_flash(self) -> None:
        self._temp_message = ""
        self._temp_job = None
        self.message.config(text=self._status_text())

    # ----------------------------------------------------------------- settings
    def open_settings(self) -> None:
        if self.mode == SUMMARY:
            return
        if self.mode == RUNNING:
            self.mode = PAUSED
            self._refresh_ui()
        win = tk.Toplevel(self.root)
        win.title("Settings")
        win.transient(self.root)
        win.resizable(False, False)
        frame = ttk.Frame(win, padding=12)
        frame.pack()
        speed = tk.IntVar(value=self.settings.speed)
        cell = tk.IntVar(value=self.settings.cell_size)
        undos = tk.IntVar(value=self.settings.max_undos)
        sound = tk.BooleanVar(value=self.settings.sound)
        board = tk.StringVar(value=self.config.name)

        def add_scale(row: int, label: str, var: tk.IntVar, bounds: tuple[int, int]) -> None:
            ttk.Label(frame, text=label).grid(row=row, column=0, sticky="w", pady=4)
            tk.Scale(frame, variable=var, from_=bounds[0], to=bounds[1], orient="horizontal",
                     length=190).grid(row=row, column=1, padx=8)

        add_scale(0, "Speed (moves/s)", speed, SPEED_RANGE)
        add_scale(1, "Cell size (px)", cell, CELL_RANGE)
        add_scale(2, "Undos per round", undos, UNDO_RANGE)
        ttk.Label(frame, text="Board").grid(row=3, column=0, sticky="w", pady=4)
        ttk.Combobox(frame, textvariable=board, values=[b.name for b in self.boards],
                     state="readonly").grid(row=3, column=1, sticky="ew", padx=8)
        ttk.Checkbutton(frame, text="Sound effects", variable=sound).grid(
            row=4, column=0, columnspan=2, sticky="w", pady=4)

        def apply() -> None:
            new = Settings(speed.get(), cell.get(), undos.get(), sound.get(), board.get(),
                           path=self.settings.path)
            win.destroy()
            self._apply_settings(new)

        row = ttk.Frame(frame)
        row.grid(row=5, column=0, columnspan=2, pady=(8, 0), sticky="e")
        ttk.Button(row, text="Cancel", command=win.destroy).pack(side="right", padx=4)
        ttk.Button(row, text="Apply", command=apply).pack(side="right", padx=4)

    def _apply_settings(self, new: Settings) -> None:
        self.settings = new
        new.save()
        self.tick_s = 1.0 / new.speed
        self.sound.enabled = new.sound
        chosen = next((b for b in self.boards if b.name == new.board), self.config)
        board_changed = chosen.name != self.config.name
        self.config = chosen
        if board_changed or new.cell_size != self.renderer.cell:
            self.renderer.configure(self.config, new.cell_size)
            self.hud.config(wraplength=self.renderer.width_px)
        if board_changed:
            self._new_round()
            self._flash_message(f"Board: {chosen.name}")
        else:
            self._refresh_ui()
            self._flash_message("Settings applied (undo limit counts from the next round)")
