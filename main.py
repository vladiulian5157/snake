#!/usr/bin/env python3
"""Snake - run ``python main.py`` (add ``--help`` for the options)."""

from __future__ import annotations

import argparse
import random
import sys
from pathlib import Path

from snake_game import textview
from snake_game.config import DEFAULT_BOARD, ConfigError, load_board
from snake_game.config import BOARDS_DIR, PROJECT_ROOT, discover_boards
from snake_game.model import GameState


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Snake with configurable JSON boards.")
    parser.add_argument("--board", type=Path, help=f"board JSON file (default: {DEFAULT_BOARD.name})")
    parser.add_argument("--text", action="store_true", help="play in the terminal instead of the GUI")
    parser.add_argument("--seed", type=int, help="random seed (text mode)")
    parser.add_argument("--list-boards", action="store_true", help="list the boards in boards/ and exit")
    return parser


def run_text(args: argparse.Namespace) -> int:
    config = load_board(args.board or DEFAULT_BOARD)
    textview.run_interactive(GameState(config, random.Random(args.seed)))
    return 0


def run_gui(args: argparse.Namespace) -> int:
    import tkinter as tk

    from snake_game.app import SnakeApp
    from snake_game.highscore import HighScores
    from snake_game.settings import Settings

    settings = Settings.load(PROJECT_ROOT / "settings.json")
    boards = discover_boards()
    if args.board:
        config = load_board(args.board)
        if all(b.name != config.name for b in boards):
            boards.append(config)
    else:
        config = next((b for b in boards if b.name == settings.board), boards[0] if boards else None)
        if config is None:
            raise ConfigError(f"no valid board files found in {BOARDS_DIR}")
    try:
        root = tk.Tk()
    except tk.TclError as exc:
        print(f"Cannot open a window ({exc}). Try --text for the terminal version.", file=sys.stderr)
        return 1
    SnakeApp(root, config, HighScores(PROJECT_ROOT / "highscores.json"), settings, boards)
    root.mainloop()
    return 0


def list_boards() -> int:
    for board in discover_boards():
        print(f"{board.name:<12} {board.width}x{board.height}  {len(board.obstacles)} obstacles")
    return 0


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    try:
        if args.list_boards:
            return list_boards()
        if not args.text:
            return run_gui(args)
        return run_text(args)
    except ConfigError as exc:
        print(f"Board error: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
