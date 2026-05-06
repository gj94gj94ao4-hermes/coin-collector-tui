"""Curses-based renderer — all terminal I/O lives here."""

from __future__ import annotations
import curses
import time
from coin_collector.game import Game
from coin_collector.constants import *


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


def render(stdscr: curses.window, game: Game, pickup_flashes: list[tuple[int, int, float]]) -> None:
    """Draw the full game frame."""
    stdscr.clear()

    max_y, max_x = stdscr.getmaxyx()
    hud_height = 3 + len(game.players) * 2

    # ── HUD ───────────────────────────────────────────────────
    remaining = game.time_remaining()
    mins = int(remaining) // 60
    secs = int(remaining) % 60

    if remaining < 10:
        timer_color = curses.color_pair(COLOR_TIMER_CRITICAL) | curses.A_BOLD
    elif remaining < 30:
        timer_color = curses.color_pair(COLOR_TIMER_URGENT) | curses.A_BOLD
    else:
        timer_color = curses.color_pair(COLOR_SCORE)

    # Top border
    stdscr.addstr(0, 0, " COIN COLLECTOR ".center(max_x, "█"), curses.color_pair(COLOR_BORDER) | curses.A_BOLD)

    # Timer
    stdscr.addstr(1, 0, f"  ⏱ ", curses.color_pair(COLOR_SCORE))
    timer_str = f"{mins}:{secs:02d}"
    stdscr.addstr(1, 5, timer_str, timer_color)
    stdscr.addstr(1, 5 + len(timer_str) + 2, f"  Coins: {len(game.coins)}/{game.max_coins}", curses.color_pair(COLOR_SCORE))

    # Scores
    for i, p in enumerate(game.players):
        color = curses.color_pair(PLAYER_COLORS[i % len(PLAYER_COLORS)]) | curses.A_BOLD
        label = f"  {PLAYER_CHARS[i]} {p.name}: {p.score}"
        stdscr.addstr(2 + i, 0, label, color)

    # Arena origin (offset by HUD)
    arena_y_offset = hud_height

    # ── Arena ──────────────────────────────────────────────────
    pickup_set = {(x, y) for x, y, _ in pickup_flashes}
    pickup_time = {(x, y): t for x, y, t in pickup_flashes}

    for y in range(game.arena.height):
        if arena_y_offset + y >= max_y - 1:
            break
        row = ""
        for x in range(game.arena.width):
            if x >= max_x - 1:
                break
            cell = game.cell_at(x, y)
            if cell == "wall":
                stdscr.addstr(arena_y_offset + y, x, WALL_CHAR, curses.color_pair(COLOR_WALL))
            elif cell.startswith("player_"):
                idx = int(cell.split("_")[1])
                stdscr.addstr(arena_y_offset + y, x, PLAYER_CHARS[idx],
                              curses.color_pair(PLAYER_COLORS[idx % len(PLAYER_COLORS)]) | curses.A_BOLD)
            elif cell == "coin":
                stdscr.addstr(arena_y_offset + y, x, COIN_CHAR, curses.color_pair(COLOR_COIN) | curses.A_BOLD)
            elif (x, y) in pickup_set:
                stdscr.addstr(arena_y_offset + y, x, PICKUP_EFFECT_CHAR, curses.color_pair(COLOR_PICKUP) | curses.A_BOLD)
            else:
                stdscr.addstr(arena_y_offset + y, x, EMPTY_CHAR, curses.color_pair(COLOR_FLOOR))

    # ── Round over overlay ─────────────────────────────────────
    if game.round_over:
        winner = game.winner()
        msg = f"  {winner.name} WINS with {winner.score} coins!  " if winner else "  NO WINNER  "
        cy = arena_y_offset + game.arena.height // 2 - 1
        cx = max_x // 2 - len(msg) // 2
        if 0 <= cy < max_y and 0 <= cx < max_x:
            stdscr.addstr(cy, cx, msg, curses.color_pair(COLOR_TIMER_CRITICAL) | curses.A_BOLD)

    stdscr.refresh()


PLAYER_CHARS = ["@@", "&&"]  # 2-char wide symbols for players in arena


def game_loop(stdscr: curses.window, game: Game) -> None:
    """Main game loop — runs until round over or quit."""
    _init_colors(stdscr)
    stdscr.nodelay(True)
    curses.curs_set(0)
    stdscr.timeout(50)  # 50ms tick → ~20 FPS

    pickup_flashes: list[tuple[int, int, float]] = []
    last_time = time.time()

    while True:
        now = time.time()
        dt = now - last_time
        last_time = now

        # ── Input ──────────────────────────────────────────────
        try:
            key = stdscr.getch()
        except curses.error:
            key = -1

        if key == ord('q') or key == ord('Q') or key == 27:  # q/Q/Esc
            return

        # Player movement
        for pidx, keymap in enumerate(KEYMAPS):
            if key in keymap and pidx < len(game.players):
                dx, dy = keymap[key]
                collected = game.move_player(pidx, dx, dy)
                for coin in collected:
                    pickup_flashes.append((coin.x, coin.y, now))

        # ── Update ─────────────────────────────────────────────
        game.tick(dt)

        # Expire pickup flashes after 0.4 seconds
        pickup_flashes = [(x, y, t) for x, y, t in pickup_flashes if now - t < 0.4]

        # ── Render ─────────────────────────────────────────────
        render(stdscr, game, pickup_flashes)

        if game.round_over:
            time.sleep(3)
            return