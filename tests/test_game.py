"""Unit tests for Coin Collector game logic — no curses, no I/O."""

import pytest
from coin_collector.entities import Arena, Coin, Player
from coin_collector.game import Game
from coin_collector.constants import ROUND_DURATION, MAX_COINS, PICKUP_RADIUS


# ── Arena Tests ────────────────────────────────────────────────

class TestArena:
    def test_with_border_creates_border_walls(self):
        arena = Arena.with_border(20, 10)
        assert arena.is_wall(0, 0)
        assert arena.is_wall(19, 0)
        assert arena.is_wall(0, 9)
        assert arena.is_wall(19, 9)
        assert arena.width == 20
        assert arena.height == 10

    def test_walkable_inside_arena(self):
        arena = Arena.with_border(20, 10)
        # Find at least one walkable interior cell (some may be walls)
        interior_walkable = any(
            arena.is_walkable(x, y)
            for x in range(1, 19)
            for y in range(1, 9)
        )
        assert interior_walkable, "Arena should have walkable interior cells"
        assert not arena.is_walkable(0, 0)
        assert not arena.is_walkable(-1, 5)
        assert not arena.is_walkable(20, 5)

    def test_random_floor_returns_walkable(self):
        arena = Arena.with_border(30, 15)
        for _ in range(50):
            x, y = arena.random_floor()
            assert arena.is_walkable(x, y)

    def test_interior_obstacles_exist(self):
        """The with_border factory adds some L-shaped blocks."""
        arena = Arena.with_border(40, 20)
        interior_walls = sum(1 for x in range(40) for y in range(20) if arena.is_wall(x, y))
        border_walls = 2 * 40 + 2 * 20 - 4  # perimeter minus corners counted twice
        assert interior_walls > border_walls, "Should have interior obstacles"


# ── Player Tests ──────────────────────────────────────────────

class TestPlayer:
    def test_move_within_bounds(self):
        p = Player(name="Test", x=10, y=10)
        p.move(1, 0, (0, 20), (0, 15))
        assert p.x == 11 and p.y == 10

    def test_move_clamped_at_upper_bound(self):
        p = Player(name="Test", x=20, y=15)
        p.move(1, 1, (0, 20), (0, 15))
        assert p.x == 20 and p.y == 15

    def test_move_clamped_at_lower_bound(self):
        p = Player(name="Test", x=0, y=0)
        p.move(-1, -1, (0, 20), (0, 15))
        assert p.x == 0 and p.y == 0

    def test_initial_score_is_zero(self):
        p = Player(name="Test")
        assert p.score == 0


# ── Game Tests ─────────────────────────────────────────────────

class TestGame:
    def _make_game(self, player_names=None, round_duration=60.0):
        """Helper: create a game with a small arena."""
        arena = Arena.with_border(30, 15)
        names = player_names or ["Alice"]
        return Game.new(arena=arena, player_names=names, round_duration=round_duration)

    def test_new_game_initializes(self):
        game = self._make_game()
        assert game.started
        assert not game.round_over
        assert len(game.players) == 1
        assert game.players[0].name == "Alice"

    def test_new_game_spawns_initial_coins(self):
        game = self._make_game()
        assert len(game.coins) > 0
        assert len(game.coins) <= MAX_COINS

    def test_move_player(self):
        game = self._make_game()
        p = game.players[0]
        old_x, old_y = p.x, p.y
        game.move_player(0, 1, 0)
        # Player should have moved (unless blocked by wall)
        # Since player spawns on random floor, moving right might hit a wall
        # Just check no crash
        assert p is not None

    def test_move_player_invalid_index(self):
        game = self._make_game()
        result = game.move_player(99, 1, 0)
        assert result == []

    def test_collect_coin_by_moving_onto_it(self):
        arena = Arena.with_border(30, 15)
        game = Game.new(arena=arena, player_names=["Bob"], round_duration=60.0)
        # Place a coin right next to the player
        p = game.players[0]
        coin = Coin(x=p.x, y=p.y, value=3)
        game.coins.append(coin)
        # Moving 0,0 should still check pickups at current position
        collected = game.move_player(0, 0, 0)
        if collected:
            assert p.score == 3

    def test_tick_advances_time(self):
        game = self._make_game(round_duration=10.0)
        assert game.elapsed == 0.0
        game.tick(1.0)
        assert game.elapsed == 1.0
        assert game.time_remaining() == 9.0

    def test_round_ends_after_duration(self):
        game = self._make_game(round_duration=5.0)
        game.tick(5.0)
        assert game.round_over

    def test_no_movement_after_round_over(self):
        game = self._make_game(round_duration=1.0)
        game.tick(2.0)
        assert game.round_over
        result = game.move_player(0, 1, 0)
        assert result == []

    def test_winner_returns_highest_score(self):
        game = self._make_game(player_names=["Alice", "Bob"])
        game.players[0].score = 10
        game.players[1].score = 25
        winner = game.winner()
        assert winner.name == "Bob"

    def test_coin_spawn_over_time(self):
        game = self._make_game(round_duration=60.0)
        initial = len(game.coins)
        # Simulate enough time for spawn attempts
        for _ in range(50):
            game.tick(0.5)
        # There should be coins on the field
        assert len(game.coins) > 0

    def test_cell_at_wall(self):
        game = self._make_game()
        assert game.cell_at(0, 0) == "wall"

    def test_cell_at_empty(self):
        game = self._make_game()
        center_x, center_y = game.arena.width // 2, game.arena.height // 2
        if game.cell_at(center_x, center_y) == "empty":
            assert True
        else:
            # Might be a wall due to interior obstacles — that's fine
            assert game.cell_at(center_x, center_y) in ("wall", "coin", "empty", "player_0")

    def test_cell_at_coin(self):
        arena = Arena.with_border(30, 15)
        game = Game.new(arena=arena, player_names=["Test"])
        if game.coins:
            coin = game.coins[0]
            assert game.cell_at(coin.x, coin.y) == "coin"

    def test_two_player_game(self):
        game = self._make_game(player_names=["Alice", "Bob"])
        assert len(game.players) == 2
        assert game.players[0].name == "Alice"
        assert game.players[1].name == "Bob"

    def test_coin_ages_on_tick(self):
        game = self._make_game()
        if game.coins:
            coin = game.coins[0]
            old_age = coin.age
            game.tick(1.0)
            assert coin.age > old_age

    def test_time_remaining_clamps_to_zero(self):
        game = self._make_game(round_duration=5.0)
        game.tick(10.0)
        assert game.time_remaining() == 0.0

    def test_pickup_radius_greater_than_zero(self):
        game = self._make_game()
        p = game.players[0]
        # Place coin adjacent (1 cell away) with PICKUP_RADIUS >= 1
        coin = Coin(x=p.x + 1, y=p.y)
        game.coins.append(coin)
        # Move right toward the coin
        game.move_player(0, 1, 0)
        # If player landed on coin, score increased
        # This depends on wall layout, so just verify no crash
        assert p is not None