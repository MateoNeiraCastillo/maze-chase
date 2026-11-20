# Row and column change for each direction.
DIRECTIONS = {
    "up": (-1, 0),
    "down": (1, 0),
    "left": (0, -1),
    "right": (0, 1),
}


class Player:
    """The player: keeps moving in its direction until it hits a wall.

    A direction chosen with the keyboard is stored in `next_direction` and
    applied as soon as it is possible (buffered turn).
    """

    SPEED = 0.8  # tiles per tick

    def __init__(self, start):
        self.pos = start
        self.direction: str | None = None  # current direction, None while stopped
        self.next_direction: str | None = None  # buffered turn
        self.facing = "left"  # direction of the sprite
        self.progress = 0.0  # speed accumulator

    def update(self, maze):
        """Advances the player one tick. Returns True if it changed tile."""
        self.progress += self.SPEED
        if self.progress < 1:
            return False
        self.progress -= 1

        if self.next_direction and self._can_move(maze, self.next_direction):
            self.direction = self.next_direction
            self.next_direction = None

        if self.direction and self._can_move(maze, self.direction):
            self.pos = self._next_tile(maze, self.direction)
            self.facing = self.direction
            return True

        return False

    def _next_tile(self, maze, direction):
        d_row, d_col = DIRECTIONS[direction]
        row, col = self.pos
        return row + d_row, (col + d_col) % maze.cols  # wraps around for tunnels

    def _can_move(self, maze, direction):
        """The player can walk on floor and mud, but not on walls, the door
        or inside the chaser house."""
        row, col = self._next_tile(maze, direction)
        if not 0 <= row < maze.rows:
            return False
        return maze.grid[row][col] in " ~" and (row, col) not in maze.house
