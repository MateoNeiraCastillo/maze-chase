from maze_chase.lcg import LCG
from maze_chase.modes import CHASE, EATEN, ENTERING, FRIGHTENED, HOUSE, LEAVING, SCATTER
from maze_chase.pathfinding import bfs_distances, bfs_path, dijkstra_path
from maze_chase.player import DIRECTIONS, OPPOSITE, direction_to, is_free, next_tile

# Order used to break ties when two directions are equally good
# (the same order as in the original Pac-Man).
TIE_ORDER = ["up", "left", "down", "right"]

FRIGHTENED_SPEED = 0.5
EYES_SPEED = 1.0
HOUSE_SPEED = 0.5

# Our own pseudo-random generator, shared by all ghosts.
rng = LCG()


class Ghost:
    """Base class for all ghosts.

    Every ghost moves like the player (speed accumulator, one tile at a
    time) and never turns back unless it is in a dead end or its mode
    changes. What it does depends on its mode (a state machine):

      house      -> waits inside the house, moving up and down
      leaving    -> walks out of the house through the door
      scatter    -> patrols its corner (greedy, as in the original Pac-Man)
      chase      -> depends on the ghost: each subclass has `chase_direction`
      frightened -> moves at random (with our LCG) and can be eaten
      eaten      -> only its eyes are left, which go back to the door (BFS)
      entering   -> the eyes walk into the house, regenerate and leave again
    """

    NAME = "ghost"  # used for the sprite names, e.g. "hound_left"
    SPEED = 0.75
    CORNER = "top_left"  # corner patrolled in scatter mode

    def __init__(self, start, house_tile, routes):
        self.start = start  # where it is at the start of a life
        self.house_tile = house_tile  # where it regenerates inside the house
        self.routes = routes  # BFS maps to move to / from the house
        self.reset()

    @property
    def starts_inside(self):
        return self.start == self.house_tile

    def reset(self):
        """Puts the ghost back at its start tile."""
        self.pos = self.start
        self.direction: str | None = None
        self.facing = "left"
        self.progress = 0.0
        self.must_reverse = False
        self.mode = HOUSE if self.starts_inside else SCATTER

    def set_mode(self, mode, reverse=True):
        """Changes the mode. By default the ghost turns back, which shows
        the player that the mode has changed."""
        if mode != self.mode and reverse:
            self.must_reverse = True
        self.mode = mode

    @property
    def is_active(self):
        """True while it chases or scatters (it can catch the player)."""
        return self.mode in (CHASE, SCATTER)

    @property
    def is_eyes(self):
        return self.mode in (EATEN, ENTERING)

    @property
    def speed(self):
        if self.mode == FRIGHTENED:
            return FRIGHTENED_SPEED
        if self.is_eyes:
            return EYES_SPEED
        if self.mode in (HOUSE, LEAVING):
            return HOUSE_SPEED
        return self.SPEED

    def update(self, maze, player):
        """Advances the ghost one tick. Returns True if it changed tile.

        Moving out of a tile needs `maze.cost(tile)` of progress, so ghosts
        are slower while they are on mud.
        """
        self.progress += self.speed
        cost = maze.cost(self.pos)
        if self.progress < cost:
            return False
        self.progress -= cost

        # The eyes reached the door: they go into the house.
        if self.mode == EATEN and self.pos == self.routes.door:
            self.mode = ENTERING
        # The eyes reached their tile in the house: regenerated, they leave.
        if self.mode == ENTERING and self.pos == self.house_tile:
            self.mode = LEAVING

        direction = self._reverse_direction(maze)
        if direction is None:
            direction = self._choose_direction(maze, player)
        if direction is None:
            return False

        self.direction = direction
        self.facing = direction
        self.pos = next_tile(maze, self.pos, direction)
        return True

    def _choose_direction(self, maze, player):
        if self.mode == SCATTER:
            return self.greedy_direction(maze, self.corner_target(maze))
        if self.mode == CHASE:
            return self.chase_direction(maze, player)
        if self.mode == FRIGHTENED:
            return self.random_direction(maze)
        if self.mode == EATEN:
            return self.follow(maze, self.routes.to_door)
        if self.mode == ENTERING:
            return self.follow(maze, self.routes.into_house(self.house_tile))
        if self.mode == LEAVING:
            return self.follow(maze, self.routes.out_of_house)
        return self.bob(maze)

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

    def follow(self, maze, distances):
        """Moves to the neighbour with the smallest distance in a BFS
        distance map, so it always follows a shortest path to the map's
        start. O(1) per step."""
        best, best_distance = None, None
        for neighbour in maze.graph[self.pos]:
            distance = distances.get(neighbour)
            if distance is not None and (
                best_distance is None or distance < best_distance
            ):
                best, best_distance = neighbour, distance
        return direction_to(maze, self.pos, best) if best else None

    def bob(self, maze):
        """Inside the house: moves up and down, turning at the house walls."""
        if self.direction not in ("up", "down"):
            self.direction = "up"
        if next_tile(maze, self.pos, self.direction) not in maze.house:
            self.direction = OPPOSITE[self.direction]
        if next_tile(maze, self.pos, self.direction) not in maze.house:
            return None
        return self.direction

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


class Tracker(Ghost):
    """Takes the real shortest path to the player, found with BFS every time
    it moves. Unlike the other ghosts it may turn back, because the shortest
    path sometimes starts behind it."""

    NAME = "tracker"
    SPEED = 0.75
    CORNER = "top_right"

    def chase_direction(self, maze, player):
        path = bfs_path(maze, self.pos, player.pos)
        if len(path) < 2:
            return self.random_direction(maze)
        return direction_to(maze, self.pos, path[1])


class Strategist(Ghost):
    """Takes the cheapest path to the player, found with Dijkstra: mud tiles
    cost more, so it goes around them when the detour is cheaper. Like the
    Tracker, it may turn back."""

    NAME = "strategist"
    SPEED = 0.75
    CORNER = "bottom_left"

    def chase_direction(self, maze, player):
        path, _ = dijkstra_path(maze, self.pos, player.pos)
        if len(path) < 2:
            return self.random_direction(maze)
        return direction_to(maze, self.pos, path[1])


class Trapper(Ghost):
    """Cuts off the player's escape. It computes two BFS distance maps, one
    from the player and one from itself, and goes to the intersection it can
    reach before the player that is closest to the player. If there is none,
    it chases the player directly with BFS."""

    NAME = "trapper"
    SPEED = 0.75
    CORNER = "bottom_right"

    def chase_direction(self, maze, player):
        target = self.interception_tile(maze, player)
        path = bfs_path(maze, self.pos, target)
        if len(path) < 2:
            return self.random_direction(maze)
        return direction_to(maze, self.pos, path[1])

    def interception_tile(self, maze, player):
        """The intersection x with d_trapper(x) < d_player(x) that has the
        smallest d_player(x), or the player's tile if there is none."""
        from_player = bfs_distances(maze, player.pos)
        from_trapper = bfs_distances(maze, self.pos)

        best, best_distance = None, None
        for tile in maze.intersections:
            if tile not in from_player or tile not in from_trapper:
                continue
            if from_trapper[tile] < from_player[tile]:
                if best_distance is None or from_player[tile] < best_distance:
                    best, best_distance = tile, from_player[tile]

        # Already standing on the best intersection, or none found: go for
        # the player.
        if best is None or best == self.pos:
            return player.pos
        return best
