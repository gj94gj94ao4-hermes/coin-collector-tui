"""Entry point for the Coin Collector TUI game."""

import curses
import sys
from coin_collector.entities import Arena
from coin_collector.game import Game
from coin_collector.renderer import game_loop
from coin_collector.constants import ROUND_DURATION


def main():
    """Launch the game. Usage: coin-collector [player1] [player2]"""
    player_names = sys.argv[1:] if len(sys.argv) > 1 else ["Player 1"]
    if len(player_names) > 2:
        print("Maximum 2 players supported.")
        sys.exit(1)

    arena = Arena.with_border(width=40, height=20)
    game = Game.new(arena=arena, player_names=player_names, round_duration=ROUND_DURATION)

    try:
        curses.wrapper(lambda stdscr: _run(stdscr, game))
    except KeyboardInterrupt:
        pass

    # Show final scores
    print("\n=== FINAL SCORES ===")
    for p in game.players:
        print(f"  {p.name}: {p.score} coins")
    winner = game.winner()
    if winner:
        print(f"\n🏆 {winner.name} WINS with {winner.score} coins!")
    else:
        print("\nNo players!")


def _run(stdscr, game):
    game_loop(stdscr, game)


if __name__ == "__main__":
    main()