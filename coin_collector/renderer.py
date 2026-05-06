"""Curses-based renderer — all terminal I/O lives here."""

from __future__ import annotations
import curses
import time
from coin_collector.game import Game
from coin_collector.constants import *

# 30 FPS — smooth and flicker-free
RENDER_INTERVAL = 1.0 / 30
# Seconds between repeated moves when holding a key
MOVE_REPEAT_DELAY = 0.08


def _init_colors(stdscr: curses.window) -> None:
    curses.init_pair(COLOR_COIN, curses.COLOR_YELLOW, curses.COLOR_BLACK)
    curses.init_pair(COLOR_PLAYER, curses.COLOR_CYAN, curses.COLOR_BLACK)
    curses.init_pair(COLOR_WALL, curses.COLOR_WHITE, curses.COLOR_BLUE)
    curses.init_pair(COLOR_SCORE, curses.COLOR_GREEN, curses.COLOR_BLACK)
    curses.init_pair(COLOR_TIMER_URGENT, curses.COLOR_YELLOW, curses.COLOR_BLACK)
    curses.init_pair(COLOR_TIMER_CRITICAL, curses.COLOR_RED, curses.COLOR_BLACK)
    curses.init_pair(COLOR_PICKUP, curses.COLOR_MAGENTA, curses.COLOR_BLACK)
    curses.init_pair(COLOR_FLOOR, curses.COLOR_BLACK, curses.COLOR_BLACK)
    curses.init_pair(COLOR_BORDER, curses.COLOR_CYAN, curses.COLOR_BLACK)


# Key bindings — player 0: WASD, player 1: arrow keys
KEYMAPS: list[dict[int, tuple[int, int]]] = [
    {ord('w'): (0, -1), ord('s'): (0, 1), ord('a'): (-1, 0), ord('d'): (1, 0),
     ord('W'): (0, -1), ord('S'): (0, 1), ord('A'): (-1, 0), ord('D'): (1, 0)},
    {curses.KEY_UP: (0, -1), curses.KEY_DOWN: (0, 1),
     curses.KEY_LEFT: (-1, 0), curses.KEY_RIGHT: (1, 0)},
]

PLAYER_COLORS = [COLOR_PLAYER, COLOR_SCORE]


def _render_frame(stdscr: curses.window, game: Game,
                  pickup_flashes: list[tuple[int, int, float]],
                  prev_cells: dict[tuple[int, int], str] | None) -> dict[tuple[int, int], str]:
    """Render one frame. Returns cell map for dirty-checking next frame.
    If prev_cells is None, force-draw everything."""
    max_y, max_x = stdscr.getmaxyx()
    hud_height = 3 + len(game.players)
    current_cells: dict[tuple[int, int], str] = {}

    # ── HUD (always redraw — small and changes often) ──────────
    remaining = game.time_remaining()
    mins = int(remaining) // 60
    secs = int(remaining) % 60

    if remaining < 10:
        timer_color = curses.color_pair(COLOR_TIMER_CRITICAL) | curses.A_BOLD
    elif remaining < 30:
        timer_color = curses.color_pair(COLOR_TIMER_URGENT) | curses.A_BOLD
    else:
        timer_color = curses.color_pair(COLOR_SCORE)

    title = " COIN COLLECTOR ".center(max_x, "█")
    stdscr.addstr(0, 0, title, curses.color_pair(COLOR_BORDER) | curses.A_BOLD)

    stdscr.addstr(1, 0, "  Time: ", curses.color_pair(COLOR_SCORE))
    timer_str = f"{mins}:{secs:02d}"
    stdscr.addstr(1, 8, timer_str, timer_color)
    coin_info = f"  Coins: {len(game.coins)}/{game.max_coins}"
    stdscr.addstr(1, 8 + len(timer_str) + 1, coin_info, curses.color_pair(COLOR_SCORE))

    for i, p in enumerate(game.players):
        color = curses.color_pair(PLAYER_COLORS[i % len(PLAYER_COLORS)]) | curses.A_BOLD
        label = f"  {PLAYER_CHARS[i]} {p.name}: {p.score}"
        stdscr.addstr(2 + i, 0, label, color)

    arena_y_offset = hud_height

    # ── Arena — only redraw changed cells ───────────────────────
    pickup_set = {(x, y) for x, y, _ in pickup_flashes}

    for y in range(game.arena.height):
        if arena_y_offset + y >= max_y - 1:
            break
        for x in range(game.arena.width):
            if x >= max_x - 1:
                break

            cell = game.cell_at(x, y)
            if (x, y) in pickup_set and cell == "empty":
                cell = "pickup"
            current_cells[(x, y)] = cell

            # Skip if unchanged from last frame
            if prev_cells is not None and prev_cells.get((x, y)) == cell:
                continue

            if cell == "wall":
                stdscr.addstr(arena_y_offset + y, x, WALL_CHAR, curses.color_pair(COLOR_WALL))
            elif cell.startswith("player_"):
                idx = int(cell.split("_")[1])
                ch = PLAYER_CHARS[idx] if idx < len(PLAYER_CHARS) else "?"
                stdscr.addstr(arena_y_offset + y, x, ch,
                              curses.color_pair(PLAYER_COLORS[idx % len(PLAYER_COLORS)]) | curses.A_BOLD)
            elif cell == "coin":
                stdscr.addstr(arena_y_offset + y, x, COIN_CHAR, curses.color_pair(COLOR_COIN) | curses.A_BOLD)
            elif cell == "pickup":
                stdscr.addstr(arena_y_offset + y, x, PICKUP_EFFECT_CHAR, curses.color_pair(COLOR_PICKUP) | curses.A_BOLD)
            else:
                stdscr.addstr(arena_y_offset + y, x, EMPTY_CHAR, curses.color_pair(COLOR_FLOOR))

    # ── Round over overlay ─────────────────────────────────────
    if game.round_over:
        winner = game.winner()
        msg = f"  {winner.name} WINS with {winner.score} coins!  " if winner else "  NO WINNER  "
        cy = arena_y_offset + game.arena.height // 2 - 1
        cx = max_x // 2 - len(msg) // 2
        if 0 <= cy < max_y - 1 and 0 <= cx and cx + len(msg) < max_x:
            stdscr.addstr(cy, cx, msg, curses.color_pair(COLOR_TIMER_CRITICAL) | curses.A_BOLD)

    stdscr.refresh()
    return current_cells


def game_loop(stdscr: curses.window, game: Game) -> None:
    """Main game loop — 30 FPS, held-key movement, dirty-cell rendering."""
    _init_colors(stdscr)

    # Terminal setup
    curses.noecho()        # don't echo keypresses to screen
    curses.cbreak()        # instant key reads (no line buffering)
    curses.curs_set(0)     # hide cursor
    stdscr.nodelay(True)   # getch() returns immediately
    stdscr.keypad(True)    # interpret arrow keys as KEY_UP etc.

    pickup_flashes: list[tuple[int, int, float]] = []
    prev_cells: dict[tuple[int, int], str] | None = None
    last_time = time.time()
    last_render = 0.0
    move_timers: list[float] = [0.0] * max(len(game.players), 2)

    while True:
        now = time.time()
        dt = min(now - last_time, 0.1)  # cap dt to avoid jumps on lag
        last_time = now

        # ── Input: drain all queued keypresses ──────────────────
        # Track which direction keys are currently held this frame
        held_directions: dict[int, tuple[int, int]] = {}  # player_index -> (dx, dy)

        while True:
            try:
                key = stdscr.getch()
            except curses.error:
                key = -1
            if key == -1:
                break

            # Quit
            if key == ord('q') or key == ord('Q') or key == 27:
                return

            # Check if key maps to a player direction
            for pidx, keymap in enumerate(KEYMAPS):
                if pidx >= len(game.players):
                    continue
                if key in keymap:
                    held_directions[pidx] = keymap[key]

        # ── Apply movement with cooldown (hold to keep moving) ──
        for pidx, direction in held_directions.items():
            move_timers[pidx] -= dt
            if move_timers[pidx] <= 0:
                dx, dy = direction
                collected = game.move_player(pidx, dx, dy)
                for coin in collected:
                    pickup_flashes.append((coin.x, coin.y, now))
                move_timers[pidx] = MOVE_REPEAT_DELAY

        # If player released all keys, reset their cooldown immediately
        # so the next tap responds instantly
        for pidx in range(len(game.players)):
            if pidx not in held_directions:
                move_timers[pidx] = 0.0

        # ── Game tick ────────────────────────────────────────────
        game.tick(dt)

        # Expire pickup flashes
        pickup_flashes = [(x, y, t) for x, y, t in pickup_flashes if now - t < 0.4]

        # ── Render at capped frame rate ─────────────────────────
        if now - last_render >= RENDER_INTERVAL:
            prev_cells = _render_frame(stdscr, game, pickup_flashes, prev_cells)
            last_render = now

        if game.round_over:
            _render_frame(stdscr, game, pickup_flashes, None)
            time.sleep(3)
            return