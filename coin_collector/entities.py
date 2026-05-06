"""Game entities — pure logic, no curses dependency."""

from __future__ import annotations
import random
from dataclasses import dataclass, field
from coin_collector.constants import *


@dataclass
class Coin:
    """A collectible coin on the field."""
    x: int
    y: int
    value: int = COIN_VALUE
    age: float = 0.0        # seconds since spawned
    alive: bool = True

    def tick(self, dt: float) -> None:
        self.age += dt


@dataclass
class Player:
    """A player controlled by keyboard input."""
    name: str
    x: int = 0
    y: int = 0
    score: int = PLAYER_START_SCORE
    last_pickup_time: float = -999.0   # for showing pickup flash
    alive: bool = True

    def move(self, dx: int, dy: int, bounds_x: tuple[int, int], bounds_y: tuple[int, int]) -> None:
        nx = self.x + dx
        ny = self.y + dy
        if bounds_x[0] <= nx <= bounds_x[1]:
            self.x = nx
        if bounds_y[0] <= ny <= bounds_y[1]:
            self.y = ny


@dataclass
class Arena:
    """The play field — walls, floor, spawn logic."""
    width: int
    height: int
    walls: set[tuple[int, int]] = field(default_factory=set)

    def is_wall(self, x: int, y: int) -> bool:
        return (x, y) in self.walls

    def is_walkable(self, x: int, y: int) -> bool:
        if x < 0 or x >= self.width or y < 0 or y >= self.height:
            return False
        return not self.is_wall(x, y)

    def random_floor(self) -> tuple[int, int]:
        """Find a random walkable position."""
        for _ in range(200):
            x = random.randint(0, self.width - 1)
            y = random.randint(0, self.height - 1)
            if self.is_walkable(x, y):
                return x, y
        return self.width // 2, self.height // 2

    @classmethod
    def with_border(cls, width: int, height: int) -> Arena:
        """Create an arena with walls on the border and a few interior obstacles."""
        arena = cls(width=width, height=height)
        # Border walls
        for x in range(width):
            arena.walls.add((x, 0))
            arena.walls.add((x, height - 1))
        for y in range(height):
            arena.walls.add((0, y))
            arena.walls.add((width - 1, y))
        # Interior obstacles — 4 L-shaped blocks
        mid_x, mid_y = width // 2, height // 2
        for dx in range(3):
            arena.walls.add((mid_x - 10 + dx, mid_y - 3))
            arena.walls.add((mid_x + 8 + dx, mid_y + 2))
        for dy in range(3):
            arena.walls.add((mid_x - 10, mid_y - 3 + dy))
            arena.walls.add((mid_x + 10, mid_y + dy))
        # Small pillars
        for px, py in [(5, 5), (5, height - 6), (width - 6, 5), (width - 6, height - 6)]:
            if 0 <= px < width and 0 <= py < height:
                arena.walls.add((px, py))
        return arena