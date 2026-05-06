"""Core game logic — separated from rendering for testability."""

from __future__ import annotations
import time
from dataclasses import dataclass, field
from coin_collector.entities import Arena, Coin, Player
from coin_collector.constants import *


@dataclass
class Game:
    """Pure game state — no curses, no I/O. Fully testable."""

    arena: Arena
    players: list[Player] = field(default_factory=list)
    coins: list[Coin] = field(default_factory=list)
    round_duration: float = ROUND_DURATION
    max_coins: int = MAX_COINS
    coin_spawn_interval: float = COIN_SPAWN_INTERVAL
    elapsed: float = 0.0
    coin_spawn_timer: float = 0.0
    round_over: bool = False
    started: bool = False

    # ── lifecycle ──────────────────────────────────────────────

    @classmethod
    def new(cls, arena: Arena, player_names: list[str], round_duration: float = ROUND_DURATION) -> Game:
        game = cls(arena=arena, round_duration=round_duration)
        for name in player_names:
            x, y = arena.random_floor()
            p = Player(name=name, x=x, y=y)
            game.players.append(p)
        # Spawn initial coins
        for _ in range(game.max_coins):
            game._spawn_coin()
        game.started = True
        return game

    # ── tick ───────────────────────────────────────────────────

    def tick(self, dt: float) -> None:
        """Advance game state by dt seconds."""
        if not self.started or self.round_over:
            return

        self.elapsed += dt

        # Check round end
        if self.elapsed >= self.round_duration:
            self.round_over = True
            return

        # Coin spawning
        self.coin_spawn_timer += dt
        if self.coin_spawn_timer >= self.coin_spawn_interval:
            self.coin_spawn_timer = 0.0
            if len(self.coins) < self.max_coins:
                self._spawn_coin()

        # Age coins
        for coin in self.coins:
            coin.tick(dt)

    def move_player(self, player_index: int, dx: int, dy: int) -> list[Coin]:
        """Move a player and collect any coins at their new position.
        Returns list of collected coins (empty if none)."""
        if player_index < 0 or player_index >= len(self.players):
            return []
        if self.round_over:
            return []

        player = self.players[player_index]
        nx, ny = player.x + dx, player.y + dy

        # Bounds + wall check
        if not self.arena.is_walkable(nx, ny):
            return []

        player.move(dx, dy,
                    (0, self.arena.width - 1),
                    (0, self.arena.height - 1))

        return self._check_pickups(player)

    def _check_pickups(self, player: Player) -> list[Coin]:
        """Check if player is on any coin and collect it."""
        collected = []
        for coin in self.coins[:]:
            if not coin.alive:
                continue
            dist = abs(player.x - coin.x) + abs(player.y - coin.y)
            if dist <= PICKUP_RADIUS:
                player.score += coin.value
                player.last_pickup_time = self.elapsed
                coin.alive = False
                collected.append(coin)
        # Remove dead coins
        self.coins = [c for c in self.coins if c.alive]
        return collected

    def _spawn_coin(self) -> None:
        x, y = self.arena.random_floor()
        # Don't spawn on a player
        for p in self.players:
            if p.x == x and p.y == y:
                return
        # Don't spawn on existing coin
        for c in self.coins:
            if c.x == x and c.y == y:
                return
        self.coins.append(Coin(x=x, y=y))

    # ── query helpers ──────────────────────────────────────────

    def time_remaining(self) -> float:
        return max(0.0, self.round_duration - self.elapsed)

    def winner(self) -> Player | None:
        if not self.players:
            return None
        return max(self.players, key=lambda p: p.score)

    def cell_at(self, x: int, y: int) -> str:
        """Return what's at a cell: 'wall', 'coin', 'player_N', or 'empty'."""
        if self.arena.is_wall(x, y):
            return "wall"
        for p in self.players:
            if p.x == x and p.y == y:
                return f"player_{self.players.index(p)}"
        for c in self.coins:
            if c.x == x and c.y == y:
                return "coin"
        return "empty"