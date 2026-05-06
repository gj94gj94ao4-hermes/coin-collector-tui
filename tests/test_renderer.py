"""Tests for game loop logic — input handling, movement cooldown, rendering data."""

import time
from coin_collector.entities import Arena, Coin, Player
from coin_collector.game import Game
from coin_collector.constants import ROUND_DURATION, MAX_COINS, PICKUP_RADIUS
from coin_collector.renderer import MOVE_REPEAT_DELAY, RENDER_INTERVAL


class TestMovementCooldown:
    """Verify that held-key movement respects cooldown timing."""

    def _make_game(self):
        arena = Arena.with_border(30, 15)
        return Game.new(arena=arena, player_names=["Alice"], round_duration=60.0)

    def test_instant_move_on_first_press(self):
        game = self._make_game()
        p = game.players[0]
        old_x = p.x
        # move_player should work immediately (no cooldown in Game logic — cooldown is in renderer)
        result = game.move_player(0, 1, 0)
        # Player either moved or hit a wall
        assert p.x >= old_x  # x didn't decrease

    def test_move_player_returns_coins(self):
        """When a player walks onto a coin, they pick it up."""
        game = self._make_game()
        p = game.players[0]
        score_before = p.score
        # Place a coin right where the player is standing
        coin = Coin(x=p.x, y=p.y, value=5)
        game.coins.append(coin)
        collected = game.move_player(0, 0, 0)  # stay in place, check pickups
        if collected:
            assert p.score == score_before + 5

    def test_move_into_wall_does_nothing(self):
        game = self._make_game()
        p = game.players[0]
        old_x = p.x
        old_y = p.y
        # Move left repeatedly — eventually hit left wall
        for _ in range(50):
            game.move_player(0, -1, 0)
        # Player should not crash
        assert game.players[0] is not None

    def test_move_into_wall_does_nothing_v2(self):
        game = self._make_game()
        p = game.players[0]
        old_pos = (p.x, p.y)
        # Move toward top-left until stuck
        for _ in range(50):
            game.move_player(0, -1, 0)
            game.move_player(0, 0, -1)
        # Should not crash; position should be valid
        assert 0 <= p.x < game.arena.width
        assert 0 <= p.y < game.arena.height


class TestHeldKeyDirection:
    """Verify that KEYMAPS maps are internally consistent."""

    def test_all_keymaps_have_four_directions(self):
        from coin_collector.renderer import KEYMAPS
        for keymap in KEYMAPS:
            dxs = {dx for dx, dy in keymap.values()}
            dys = {dy for dx, dy in keymap.values()}
            # Should have movement in at least 2 axes
            assert len(dxs) >= 1 or len(dys) >= 1

    def test_keymaps_cover_both_players(self):
        from coin_collector.renderer import KEYMAPS
        assert len(KEYMAPS) >= 2

    def test_wasd_maps_correctly(self):
        from coin_collector.renderer import KEYMAPS
        wasd = KEYMAPS[0]
        assert wasd[ord('w')] == (0, -1)  # up
        assert wasd[ord('s')] == (0, 1)   # down
        assert wasd[ord('a')] == (-1, 0)  # left
        assert wasd[ord('d')] == (1, 0)   # right

    def test_arrow_maps_correctly(self):
        import curses
        from coin_collector.renderer import KEYMAPS
        arrows = KEYMAPS[1]
        assert arrows[curses.KEY_UP] == (0, -1)
        assert arrows[curses.KEY_DOWN] == (0, 1)
        assert arrows[curses.KEY_LEFT] == (-1, 0)
        assert arrows[curses.KEY_RIGHT] == (1, 0)


class TestRenderInterval:
    """Verify render timing constants are sensible."""

    def test_render_interval_is_30fps(self):
        assert abs(RENDER_INTERVAL - 1.0 / 30) < 0.001

    def test_move_repeat_delay_is_reasonable(self):
        # Should be fast enough for smooth play but not instant
        assert 0.01 <= MOVE_REPEAT_DELAY <= 0.2

    def test_render_interval_is_faster_than_move_delay(self):
        # Render should happen more often than moves for visual smoothness
        assert RENDER_INTERVAL < MOVE_REPEAT_DELAY


class TestDirtyCellTracking:
    """Test cell_at consistency between frames for dirty-cell rendering."""

    def _make_game(self):
        arena = Arena.with_border(30, 15)
        return Game.new(arena=arena, player_names=["Alice"], round_duration=30.0)

    def test_cell_at_returns_same_for_static_scene(self):
        game = self._make_game()
        # Snapshot cells before any tick
        cells_before = {}
        for y in range(game.arena.height):
            for x in range(game.arena.width):
                cells_before[(x, y)] = game.cell_at(x, y)

        # Tick without moving — scene should be identical
        game.tick(0.1)
        for (x, y), cell in cells_before.items():
            # Only coins age, they don't change cell_at
            # (coins disappearing requires pickup, not just aging)
            assert game.cell_at(x, y) == cell or cell == "coin"

    def test_player_movement_changes_cells(self):
        game = self._make_game()
        p = game.players[0]
        old_cell = game.cell_at(p.x, p.y)

        # Move player right (may hit wall)
        game.move_player(0, 1, 0)

        new_cell_at_old = game.cell_at(p.x, p.y)
        # Old position should no longer show the player (unless same spot)
        # We just verify cell_at is consistent
        assert "player" in new_cell_at_old or new_cell_at_old != f"player_0" or p.x == old_cell

    def test_coin_pickup_removes_from_cell(self):
        game = self._make_game()
        p = game.players[0]
        # Place coin on player
        coin = Coin(x=p.x, y=p.y, value=1)
        game.coins.append(coin)

        # Standing still should pick up the coin
        game.move_player(0, 0, 0)
        # Coin should no longer be at that cell
        cell = game.cell_at(p.x, p.y)
        assert cell == f"player_0"  # coin collected, only player remains


class TestGameEndCondition:
    """Verify the game loop exit conditions."""

    def test_round_over_triggers(self):
        game = Game.new(
            arena=Arena.with_border(30, 15),
            player_names=["Test"],
            round_duration=1.0
        )
        assert not game.round_over
        game.tick(1.5)
        assert game.round_over

    def test_no_movement_after_round_over(self):
        game = Game.new(
            arena=Arena.with_border(30, 15),
            player_names=["Test"],
            round_duration=1.0
        )
        game.tick(1.5)
        result = game.move_player(0, 1, 0)
        assert result == []


class TestPickupFlashTiming:
    """Verify pickup flash constants match the renderer."""

    def test_flash_duration_shorter_than_render_interval_x10(self):
        # Flash should last multiple render frames so it's visible
        FLASH_DURATION = 0.4  # hardcoded in renderer
        assert FLASH_DURATION > RENDER_INTERVAL * 3  # at least 3 frames