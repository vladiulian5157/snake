# Snake

A Snake game in Python (standard library only: `tkinter` for the GUI, `unittest` for tests).
Requires Python 3.10+.

## Run

```bash
python main.py            # GUI
python main.py --text     # terminal version (w/a/s/d + Enter)
python main.py --board boards/default.json
python -m unittest        # run the tests
```
Controls: arrow keys / WASD steer, Space or P pause, R restart.

## Project layout

| Path | Purpose |
|------|---------|
| `snake_game/config.py` | `BoardConfig`, JSON parsing and validation |
| `snake_game/model.py` | game rules: movement, food, collisions |
| `snake_game/textview.py` | text rendering + terminal game loop |
| `snake_game/renderer.py` | canvas drawing and smooth movement animation |
| `snake_game/app.py` | window, input, game loop |
| `snake_game/session.py` | multi-round session and cumulative scores |
| `snake_game/highscore.py` | persistent per-board high scores (`highscores.json`) |
| `snake_game/settings.py` | saved settings (`settings.json`) |
| `snake_game/audio.py` | optional sound effects |
| `boards/*.json` | board layouts |
| `tests/` | unit tests |

## Board format

```json
{ "name": "Pillars", "width": 20, "height": 15, "obstacles": [[4, 3], [5, 3]] }
```

`x` grows to the right, `y` grows downwards, both starting at 0.
The snake starts with 3 cells in the middle of the board, heading right.
A board is rejected if it is smaller than 8 or larger than 50 cells per side, has duplicate or
out-of-range obstacles, blocks the snake's start or runway, covers more than 40% of the cells,
or splits the free cells into unreachable pockets. `python main.py --list-boards` shows the valid ones.

## Rules

- The snake moves one cell per tick and cannot reverse onto itself.
- Hitting a wall, an obstacle or its own body ends the round. Moving into the tail cell is allowed.
- Eating food grows the snake; new food appears on a random free cell.
- Filling the whole board wins the round.
- Each food is worth 10 points.

## Sessions

After each round you can start the next one (Enter) or end the session (Esc). The HUD shows the
round number, the session best and the cumulative total; the end-of-session screen summarises it.

## High scores

The best score of every board is saved in `highscores.json` (ignored by git) and loaded at startup.
A corrupt file is ignored instead of crashing the game.

## Undo, settings and polish

- `U` / `Ctrl+Z` undoes the last move (limited per round, pauses the game). Not available after a crash.
- `O` / `F2` opens the settings: speed, cell size, undos per round, board, sound. `M` toggles sound.
- Eased movement, food pulsing, an "eaten" ring effect and short status messages.

## Development phases

1. Board model, snake, food and obstacles
2. Minimal GUI rendering and animation
3. Single game session mechanics and scoring
4. Multi-round session and session flow
5. High score persistence and JSON integration
6. Undo, settings, polish and final UI enhancements
