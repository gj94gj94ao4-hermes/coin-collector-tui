"""Game constants — tweak these to change gameplay."""

# Arena
ARENA_MIN_X = 1
ARENA_MIN_Y = 2

# Round
ROUND_DURATION = 120            # seconds
MAX_COINS = 15                  # max coins on field at once
COIN_SPAWN_INTERVAL = 2.0       # seconds between spawn attempts

# Player
PLAYER_START_SCORE = 0
PLAYER_SPEED = 1                # cells per tick
PICKUP_RADIUS = 1               # manhattan distance to collect

# Coin
COIN_VALUE = 1

# Visual
EMPTY_CHAR = "·"
COIN_CHAR = "●"
PLAYER_CHARS = ["@", "&"]
WALL_CHAR = "█"
PICKUP_EFFECT_CHAR = "✦"

# Colors (curses pair IDs)
COLOR_COIN = 1
COLOR_PLAYER = 2
COLOR_WALL = 3
COLOR_SCORE = 4
COLOR_TIMER_URGENT = 5
COLOR_TIMER_CRITICAL = 6
COLOR_PICKUP = 7
COLOR_FLOOR = 8
COLOR_BORDER = 9