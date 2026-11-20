import random

from maze_chase.player import DIRECTIONS, OPPOSITE, is_free, next_tile


class Chaser:
    """Base class for all chasers.

    Every chaser moves like the player (speed accumulator, one tile at a
    time) and never turns back unless it is in a dead end. Subclasses only
    decide which direction to take, in `choose_direction`.
    """

    NAME = "chaser"  # used for the sprite names, e.g. "hound_left"
    SPEED = 0.75

    def __init__(self, start):
        self.start = start
        self.reset()

    def reset(self):
        """Puts the chaser back at its start tile."""
        self.pos = self.start
        self.direction: str | None = None
        self.facing = "left"
        self.progress = 0.0

    def update(self, maze, player):
        """Advances the chaser one tick. Returns True if it changed tile."""
        self.progress += self.SPEED
        if self.progress < 1:
            return False
        self.progress -= 1

        direction = self.choose_direction(maze, player)
        if direction is None:
            return False

        self.direction = direction
        self.facing = direction
        self.pos = next_tile(maze, self.pos, direction)
        return True

    def options(self, maze):
        """Directions the chaser can take: free tiles, without turning back.
        Turning back is only allowed in a dead end."""
        free = [d for d in DIRECTIONS if is_free(maze, next_tile(maze, self.pos, d))]
        forward = [
            d for d in free if self.direction is None or d != OPPOSITE[self.direction]
        ]
        return forward or free

    def choose_direction(self, maze, player):
        raise NotImplementedError

    @property
    def sprite(self):
        return f"{self.NAME}_{self.facing}"


class Hound(Chaser):
    """Follows the player's trail (a bounded queue of the player's last
    tiles). While it is not on the trail, it wanders at random."""

    NAME = "hound"
    SPEED = 0.85

    def choose_direction(self, maze, player):
        target = self._next_trail_tile(player.trail)
        if target is not None:
            for direction in DIRECTIONS:
                if next_tile(maze, self.pos, direction) == target:
                    return direction

        options = self.options(maze)
        return random.choice(options) if options else None

    def _next_trail_tile(self, trail):
        """The tile the player visited right after the hound's tile, or None
        if the hound is not on the trail. If the player went through the same
        tile more than once, the most recent visit is used."""
        for i in range(len(trail) - 2, -1, -1):
            if trail[i] == self.pos:
                return trail[i + 1]
        return None
