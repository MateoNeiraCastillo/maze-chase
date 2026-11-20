from maze_chase.lcg import LCG
from maze_chase.modes import CHASE, EATEN, FRIGHTENED, SCATTER
from maze_chase.player import DIRECTIONS, OPPOSITE, is_free, next_tile

# Order used to break ties when two directions are equally good
# (the same order as in the original Pac-Man).
TIE_ORDER = ["up", "left", "down", "right"]

FRIGHTENED_SPEED = 0.5
EYES_SPEED = 1.0

# Our own pseudo-random generator, shared by all ghosts.
rng = LCG()


class Ghost:
    """Base class for all ghosts.

    Every ghost moves like the player (speed accumulator, one tile at a
    time) and never turns back unless it is in a dead end or its mode
    changes. What it does depends on its mode (a state machine):

      scatter    -> patrols its corner (greedy, as in the original Pac-Man)
      chase      -> depends on the ghost: each subclass has `chase_direction`
      frightened -> moves at random (with our LCG) and can be eaten
      eaten      -> only its eyes are left, which go back home with BFS
    """

    NAME = "ghost"  # used for the sprite names, e.g. "hound_left"
    SPEED = 0.75
    CORNER = "top_left"  # corner patrolled in scatter mode

    def __init__(self, start, home_map):
        self.start = start
        self.home_map = home_map  # BFS distances to the start tile
        self.mode = SCATTER
        self.reset()

    def reset(self):
        """Puts the ghost back at its start tile."""
        self.pos = self.start
        self.direction: str | None = None
        self.facing = "left"
        self.progress = 0.0
        self.must_reverse = False

    def set_mode(self, mode, reverse=True):
        """Changes the mode. By default the ghost turns back, which shows
        the player that the mode has changed."""
        if mode != self.mode and reverse:
            self.must_reverse = True
        self.mode = mode

    @property
    def speed(self):
        if self.mode == FRIGHTENED:
            return FRIGHTENED_SPEED
        if self.mode == EATEN:
            return EYES_SPEED
        return self.SPEED

    @property
    def is_home(self):
        return self.pos == self.start

    def update(self, maze, player):
        """Advances the ghost one tick. Returns True if it changed tile."""
        self.progress += self.speed
        if self.progress < 1:
            return False
        self.progress -= 1

        direction = self._reverse_direction(maze)
        if direction is None:
            if self.mode == SCATTER:
                direction = self.greedy_direction(maze, self.corner_target(maze))
            elif self.mode == CHASE:
                direction = self.chase_direction(maze, player)
            elif self.mode == FRIGHTENED:
                direction = self.random_direction(maze)
            else:
                direction = self.home_direction(maze)
        if direction is None:
            return False

        self.direction = direction
        self.facing = direction
        self.pos = next_tile(maze, self.pos, direction)
        return True

    def _reverse_direction(self, maze):
        """The opposite direction if the ghost has to turn back, else None."""
        if not self.must_reverse:
            return None
        self.must_reverse = False
        if self.direction is None:
            return None
        back = OPPOSITE[self.direction]
        return back if is_free(maze, next_tile(maze, self.pos, back)) else None

    def options(self, maze):
        """Directions the ghost can take: free tiles, without turning back.
        Turning back is only allowed in a dead end."""
        free = [d for d in DIRECTIONS if is_free(maze, next_tile(maze, self.pos, d))]
        forward = [
            d for d in free if self.direction is None or d != OPPOSITE[self.direction]
        ]
        return forward or free

    def greedy_direction(self, maze, target):
        """Greedy choice (as in the original Pac-Man): the option whose next
        tile is closest to `target` in a straight line. O(1) per decision."""
        best, best_distance = None, None
        for direction in TIE_ORDER:
            if direction not in self.options(maze):
                continue
            row, col = next_tile(maze, self.pos, direction)
            # Squared distance: same order as the real distance, no sqrt needed.
            distance = (row - target[0]) ** 2 + (col - target[1]) ** 2
            if best_distance is None or distance < best_distance:
                best, best_distance = direction, distance
        return best

    def random_direction(self, maze):
        """A pseudo-random option, chosen with our LCG."""
        options = self.options(maze)
        return rng.choice(options) if options else None

    def home_direction(self, maze):
        """The eyes go to the neighbour closest to home according to the BFS
        distance map, so they always follow a shortest path. They may turn
        back."""
        best, best_distance = None, None
        for direction in TIE_ORDER:
            tile = next_tile(maze, self.pos, direction)
            distance = self.home_map.get(tile)
            if distance is not None and (
                best_distance is None or distance < best_distance
            ):
                best, best_distance = direction, distance
        return best

    def corner_target(self, maze):
        """A tile just outside the map, next to this ghost's corner. It can
        never be reached, so the ghost keeps patrolling around its corner."""
        row = -2 if self.CORNER.startswith("top") else maze.rows + 1
        col = 0 if self.CORNER.endswith("left") else maze.cols - 1
        return row, col

    def chase_direction(self, maze, player):
        raise NotImplementedError


class Hound(Ghost):
    """Follows the player's trail (a bounded queue of the player's last
    tiles). While it is not on the trail, it wanders at random."""

    NAME = "hound"
    SPEED = 0.85
    CORNER = "top_left"

    def chase_direction(self, maze, player):
        target = self._next_trail_tile(player.trail)
        if target is not None:
            for direction in DIRECTIONS:
                if next_tile(maze, self.pos, direction) == target:
                    return direction
        return self.random_direction(maze)

    def _next_trail_tile(self, trail):
        """The tile the player visited right after the hound's tile, or None
        if the hound is not on the trail. If the player went through the same
        tile more than once, the most recent visit is used."""
        for i in range(len(trail) - 2, -1, -1):
            if trail[i] == self.pos:
                return trail[i + 1]
        return None
