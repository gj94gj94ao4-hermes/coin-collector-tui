# 🪙 Coin Collector TUI

A multiplayer coin-collecting game that runs **entirely in your terminal**.

- **ARM64 friendly** — pure Python, zero native dependencies
- **TUI** — full-screen curses interface with colors
- **1 or 2 players** — WASD + Arrow keys
- **Tested** — 25 unit tests, headless demo, all logic verified
- **uv** — fast Python package manager

## 🎮 Gameplay

- **2-minute rounds** — collect as many coins (●) as you can!
- Coins spawn randomly on the map, walk into them to pick up.
- The player with the most coins when time runs out **wins**.
- After the round ends, scores are shown in the terminal.

### Controls

| Player | Move |
|--------|------|
| Player 1 | `W` `A` `S` `D` |
| Player 2 | `↑` `←` `↓` `→` |
| Any | `Q` / `Esc` to quit |

## 🚀 Install & Run

```bash
# Clone
git clone https://github.com/gj94gj94ao4-hermes/coin-collector-tui.git
cd coin-collector-tui

# Install dependencies and the game
uv sync

# Play (1 player)
uv run coin-collector

# Play (2 players)
uv run coin-collector Alice Bob

# Or run as a module
uv run python -m coin_collector Alice Bob
```

## 🧪 Headless Demo (no terminal required)

See the game render as plain text — works on any machine:

```bash
uv run python demo.py
```

Output:
```
  COIN COLLECTOR  |  Timer: 0:25  |  Coins: 12/15
  @ Alice: 3 coins  (pos: 15,7)
  & Bob: 2 coins  (pos: 28,10)
  ────────────────────────────────────────
  █████████████████████████████████████████
  █·····●··················●···········█
  █·····································█
  ...
```

## 🧪 Tests

```bash
uv run pytest tests/ -v
```

25 tests covering arena, player, coin, game logic, rounds, scoring, and edge cases.

## 🏗️ Architecture

```
coin_collector/
├── __init__.py      — Package init
├── __main__.py      — Entry point
├── constants.py     — Tunable gameplay constants
├── entities.py      — Coin, Player, Arena (pure dataclasses)
├── game.py          — Game state machine (logic only, no I/O)
└── renderer.py      — curses TUI rendering (all terminal I/O)
tests/
└── test_game.py     — 25 pytest unit tests
demo.py              — Headless text renderer
```

**Key design:** Game logic (`entities.py`, `game.py`) is completely separated from rendering (`renderer.py`). This makes the game **fully testable without a terminal** — all tests run headless in 0.07s.

## ⚙️ Configuration

Edit `coin_collector/constants.py`:

| Constant | Default | Description |
|----------|---------|-------------|
| `ROUND_DURATION` | 120 | Round length in seconds |
| `MAX_COINS` | 15 | Max coins on the field |
| `COIN_SPAWN_INTERVAL` | 2.0 | Seconds between spawn attempts |
| `PICKUP_RADIUS` | 1 | Manhattan distance to collect a coin |

## 🔧 Requirements

- Python 3.10+
- [uv](https://docs.astral.sh/uv/) (recommended) or pip
- `curses` (included with standard Python on Linux/macOS; on Windows install `windows-curses`)
- No other dependencies for gameplay
- `pytest` for running tests (installed via `uv sync`)

## 📝 License

MIT