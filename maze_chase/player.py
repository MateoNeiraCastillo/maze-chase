from collections import deque

# Row and column change for each direction.
DIRECTIONS = {
    "up": (-1, 0),
    "down": (1, 0),
    "left": (0, -1),
    "right": (0, 1),
}

OPPOSITE = {"up": "down", "down": "up", "left": "right", "right": "left"}

TRAIL_LENGTH = 40  # how many of the player's last tiles are remembered


class Player:
    """The player: keeps moving in its direction until it hits a wall.

    A direction chosen with the keyboard is stored in `next_direction` and
    applied as soon as it is possible (buffered turn).
    """

    SPEED = 0.8  # tiles per tick

    def __init__(self, start):
        self.start = start
        self.reset()

    def reset(self):
        """Puts the player back at its start tile, stopped."""
        self.pos = self.start
        self.direction: str | None = None  # current direction, None while stopped
        self.next_direction: str | None = None  # buffered turn
        self.facing = "left"  # direction of the sprite
        self.progress = 0.0  # speed accumulator
        # Last tiles visited, oldest first. When full, the oldest is dropped.
        self.trail = deque([self.start], maxlen=TRAIL_LENGTH)

    def update(self, maze):
        """Advances the player one tick. Returns True if it changed tile.

        Moving out of a tile needs `maze.cost(tile)` of progress, so the
        player is slower while it is on mud.
        """
        self.progress += self.SPEED

        if self.next_direction and self._can_move(maze, self.next_direction):
            self.direction = self.next_direction
            self.next_direction = None

        if not (self.direction and self._can_move(maze, self.direction)):
            # Stopped against a wall: do not keep piling up progress.
            self.progress = min(self.progress, maze.cost(self.pos))
            return False

        cost = maze.cost(self.pos)
        if self.progress < cost:
            return False
        self.progress -= cost

        self.pos = next_tile(maze, self.pos, self.direction)
        self.facing = self.direction
        self.trail.append(self.pos)
        return True

    def _can_move(self, maze, direction):
        return is_free(maze, next_tile(maze, self.pos, direction))


def next_tile(maze, pos, direction):
    """The tile reached from `pos` moving one step in `direction`."""
    d_row, d_col = DIRECTIONS[direction]
    row, col = pos
    return row + d_row, (col + d_col) % maze.cols  # wraps around for tunnels


def direction_to(maze, pos, neighbour):
    """The direction that leads from `pos` to the neighbouring tile."""
    for direction in DIRECTIONS:
        if next_tile(maze, pos, direction) == neighbour:
            return direction
    return None


def is_free(maze, pos):
    """True for floor and mud tiles outside the ghost house. Walls, the
    door and the inside of the house are not free."""
    row, col = pos
    if not 0 <= row < maze.rows:
        return False
    return maze.grid[row][col] in " ~" and pos not in maze.house
