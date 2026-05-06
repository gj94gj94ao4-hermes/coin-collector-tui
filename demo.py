#!/usr/bin/env python3
"""Headless demo — renders the game as plain text, no curses required."""

from coin_collector.entities import Arena
from coin_collector.game import Game
from coin_collector.constants import WALL_CHAR, COIN_CHAR, PLAYER_CHARS, EMPTY_CHAR

import time


def render_text(game: Game) -> str:
    """Render the game state as a plain text string."""
    lines = []
    remaining = game.time_remaining()
    mins = int(remaining) // 60
    secs = int(remaining) % 60
    lines.append(f"  COIN COLLECTOR  |  Timer: {mins}:{secs:02d}  |  Coins: {len(game.coins)}/{game.max_coins}")
    for i, p in enumerate(game.players):
        ch = PLAYER_CHARS[i] if i < len(PLAYER_CHARS) else "?"
        lines.append(f"  {ch} {p.name}: {p.score} coins  (pos: {p.x},{p.y})")
    lines.append("  " + "─" * game.arena.width)

    for y in range(game.arena.height):
        row = ""
        for x in range(game.arena.width):
            cell = game.cell_at(x, y)
            if cell == "wall":
                row += WALL_CHAR
            elif cell.startswith("player_"):
                idx = int(cell.split("_")[1])
                row += PLAYER_CHARS[idx] if idx < len(PLAYER_CHARS) else "?"
            elif cell == "coin":
                row += COIN_CHAR
            else:
                row += EMPTY_CHAR
        lines.append("  " + row)

    lines.append("  " + "─" * game.arena.width)
    return "\n".join(lines)


def main():
    print("\n=== COIN COLLECTOR — Headless Demo ===\n")
    arena = Arena.with_border(40, 15)
    game = Game.new(arena=arena, player_names=["Alice", "Bob"], round_duration=30.0)

    # Simulate a short game
    ai_dir = [(1, 0), (0, 1), (-1, 0), (0, -1)]  # AI walks in circles
    for step in range(300):  # 30 seconds of gameplay at ~10 steps/sec
        game.tick(0.1)

        # Alice moves right/east
        if step % 3 == 0:
            game.move_player(0, 1, 0)
        elif step % 3 == 1:
            game.move_player(0, 0, 1)

        # Bob moves in a pattern
        dx, dy = ai_dir[(step // 10) % len(ai_dir)]
        game.move_player(1, dx, dy)

        if game.round_over:
            break

    print(render_text(game))
    print()
    for p in game.players:
        print(f"  {p.name}: {p.score} coins")
    winner = game.winner()
    print(f"\n  🏆 Winner: {winner.name} with {winner.score} coins!\n")


if __name__ == "__main__":
    main()