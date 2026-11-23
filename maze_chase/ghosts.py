from maze_chase.lcg import LCG
from maze_chase.modes import CHASE, EATEN, ENTERING, FRIGHTENED, HOUSE, LEAVING, SCATTER
from maze_chase.pathfinding import bfs_distances, bfs_path, dijkstra_path
from maze_chase.player import DIRECTIONS, OPPOSITE, direction_to, is_free, next_tile

TIE_ORDER = ["up", "left", "down", "right"]

FRIGHTENED_SPEED = 0.5
EYES_SPEED = 1.0
HOUSE_SPEED = 0.5
REGEN_TICKS = 20

rng = LCG()


class Ghost:
    """Base class for the ghosts.

    The mode decides how the ghost moves:
    house, leaving, scatter (greedy), chase (different for each ghost),
    frightened (random), eaten and entering (follow BFS maps).
    """

    NAME = "ghost"
    SPEED = 0.75
    CORNER = "top_left"

    def __init__(self, start, house_tile, routes):
        self.start = start
        self.house_tile = house_tile
        self.routes = routes
        self.reset()

    @property
    def starts_inside(self):
        return self.start == self.house_tile

    def reset(self):
        """Back to the start tile."""
        self.pos = self.start
        self.direction: str | None = None
        self.facing = "left"
        self.progress = 0.0
        self.must_reverse = False
        self.wait_ticks = 0
        self.mode = HOUSE if self.starts_inside else SCATTER

    def set_mode(self, mode, reverse=True):
        """Changes the mode. By default the ghost turns around."""
        if mode != self.mode and reverse:
            self.must_reverse = True
        self.mode = mode

    @property
    def is_active(self):
        """True if the ghost can catch the player."""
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
        """Moves the ghost one tick. Returns True if it changed tile.
        After being eaten it waits REGEN_TICKS (3 s) in the house before leaving."""
        if self.wait_ticks > 0:
            self.wait_ticks -= 1
            if self.wait_ticks == 0:
                self.mode = LEAVING
        self.progress += self.speed
        cost = maze.cost(self.pos)
        if self.progress < cost:
            return False
        self.progress -= cost

        if self.mode == EATEN and self.pos == self.routes.door:
            self.mode = ENTERING
        if self.mode == ENTERING and self.pos == self.house_tile:
            self.mode = HOUSE
            self.wait_ticks = REGEN_TICKS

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
        """Opposite direction if the ghost has to turn around, otherwise None."""
        if not self.must_reverse:
            return None
        self.must_reverse = False
        if self.direction is None:
            return None
        back = OPPOSITE[self.direction]
        return back if is_free(maze, next_tile(maze, self.pos, back)) else None

    def options(self, maze):
        """Directions the ghost can take without turning back."""
        free = [d for d in DIRECTIONS if is_free(maze, next_tile(maze, self.pos, d))]
        forward = [
            d for d in free if self.direction is None or d != OPPOSITE[self.direction]
        ]
        return forward or free

    def greedy_direction(self, maze, target):
        """Picks the direction that gets closest to the target (greedy)."""
        best, best_distance = None, None
        for direction in TIE_ORDER:
            if direction not in self.options(maze):
                continue
            row, col = next_tile(maze, self.pos, direction)
            distance = (row - target[0]) ** 2 + (col - target[1]) ** 2
            if best_distance is None or distance < best_distance:
                best, best_distance = direction, distance
        return best

    def random_direction(self, maze):
        """Picks a random direction with the LCG."""
        options = self.options(maze)
        return rng.choice(options) if options else None

    def follow(self, maze, distances):
        """Moves to the neighbour with the smallest distance in a BFS map."""
        best, best_distance = None, None
        for neighbour in maze.graph[self.pos]:
            distance = distances.get(neighbour)
            if distance is not None and (
                best_distance is None or distance < best_distance
            ):
                best, best_distance = neighbour, distance
        return direction_to(maze, self.pos, best) if best else None

    def bob(self, maze):
        """Moves up and down inside the house."""
        if self.direction not in ("up", "down"):
            self.direction = "up"
        if next_tile(maze, self.pos, self.direction) not in maze.house:
            self.direction = OPPOSITE[self.direction]
        if next_tile(maze, self.pos, self.direction) not in maze.house:
            return None
        return self.direction

    def corner_target(self, maze):
        """A tile outside the map near the ghost's corner."""
        row = -2 if self.CORNER.startswith("top") else maze.rows + 1
        col = 0 if self.CORNER.endswith("left") else maze.cols - 1
        return row, col

    def chase_direction(self, maze, player):
        raise NotImplementedError


class Hound(Ghost):
    """Follows the player's trail."""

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
        """Tile the player went to after the hound's tile, or None."""
        for i in range(len(trail) - 2, -1, -1):
            if trail[i] == self.pos:
                return trail[i + 1]
        return None


class Tracker(Ghost):
    """Chases the player using the shortest path (BFS)."""

    NAME = "tracker"
    SPEED = 0.75
    CORNER = "top_right"

    def chase_direction(self, maze, player):
        path = bfs_path(maze, self.pos, player.pos)
        if len(path) < 2:
            return self.random_direction(maze)
        return direction_to(maze, self.pos, path[1])


class Strategist(Ghost):
    """Chases the player using the cheapest path (Dijkstra), so it avoids mud."""

    NAME = "strategist"
    SPEED = 0.75
    CORNER = "bottom_left"

    def chase_direction(self, maze, player):
        path, _ = dijkstra_path(maze, self.pos, player.pos)
        if len(path) < 2:
            return self.random_direction(maze)
        return direction_to(maze, self.pos, path[1])


class Trapper(Ghost):
    """Tries to cut off the player at an intersection it reaches first."""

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
        """Intersection the trapper reaches before the player, closest to the player."""
        from_player = bfs_distances(maze, player.pos)
        from_trapper = bfs_distances(maze, self.pos)

        best, best_distance = None, None
        for tile in maze.intersections:
            if tile not in from_player or tile not in from_trapper:
                continue
            if from_trapper[tile] < from_player[tile]:
                if best_distance is None or from_player[tile] < best_distance:
                    best, best_distance = tile, from_player[tile]

        if best is None or best == self.pos:
            return player.pos
        return best
