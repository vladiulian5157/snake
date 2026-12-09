"""Plain-text rendering and a tiny terminal game loop (handy for debugging)."""

from __future__ import annotations

from .model import Direction, GameState, StepResult

COMMANDS = {"w": Direction.UP, "a": Direction.LEFT, "s": Direction.DOWN, "d": Direction.RIGHT}


def render(state: GameState) -> str:
    """Draw the board: '#' obstacle, '*' food, 'O' head, 'o' body, '.' empty."""
    cfg = state.config
    grid = [["." for _ in range(cfg.width)] for _ in range(cfg.height)]
    for x, y in cfg.obstacles:
        grid[y][x] = "#"
    if state.food is not None:
        fx, fy = state.food
        grid[fy][fx] = "*"
    for i, (x, y) in enumerate(state.snake):
        grid[y][x] = "O" if i == 0 else "o"
    border = "+" + "-" * cfg.width + "+"
    return "\n".join([border, *("|" + "".join(row) + "|" for row in grid), border])


def run_interactive(state: GameState) -> None:
    cfg = state.config
    print(f"Board '{cfg.name}' {cfg.width}x{cfg.height}, {len(cfg.obstacles)} obstacles")
    print("Commands: w/a/s/d = turn and move, Enter = keep going, q = quit")
    while True:
        print(render(state))
        print(f"Length: {len(state.snake)}")
        if state.is_over:
            print(f"Game over: {state.status.value} at {state.collision}")
            return
        try:
            cmd = input("> ").strip().lower()
        except EOFError:
            return
        if cmd == "q":
            return
        if cmd in COMMANDS:
            state.turn(COMMANDS[cmd])
        elif cmd:
            print("Unknown command")
            continue
        if state.step() is StepResult.ATE:
            print("Yum!")
