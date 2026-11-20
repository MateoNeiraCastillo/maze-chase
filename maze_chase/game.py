from maze_chase.map import draw_maze, tile_image
from maze_chase.player import Player

TICK_MS = 150  # duration of one tick in milliseconds

DOT_POINTS = 10
POWER_POINTS = 50

# Keyboard key names (from tkinter) mapped to directions.
KEYS = {"Up": "up", "Down": "down", "Left": "left", "Right": "right"}


class Game:
    """Holds the game state and runs one update per tick."""

    def __init__(self, board, maze):
        self.board = board
        self.maze = maze
        self.player = Player(maze.player_start)
        self.score = 0

        draw_maze(board, maze)
        self._draw_player()
        self._show_status()

        board.on_key_press = self.on_key_press
        board.on_timer = self.tick
        board.start_timer(TICK_MS)

    def on_key_press(self, key):
        if key in KEYS:
            self.player.next_direction = KEYS[key]

    def tick(self):
        """One step of the game, called by the board timer."""
        old_pos = self.player.pos
        if self.player.update(self.maze):
            row, col = old_pos
            self.board[row][col] = tile_image(self.maze, row, col)
            self._eat()
        self._draw_player()

        if not self.maze.dots and not self.maze.power_pellets:
            self.board.stop_timer()
            self.board.print(f"Level complete!   Score: {self.score}")

    def _eat(self):
        """Eats the dot or power pellet on the player's tile, if any."""
        pos = self.player.pos
        if pos in self.maze.dots:
            self.maze.dots.remove(pos)
            self.score += DOT_POINTS
        elif pos in self.maze.power_pellets:
            self.maze.power_pellets.remove(pos)
            self.score += POWER_POINTS
        else:
            return
        self._show_status()

    def _show_status(self):
        self.board.print(f"Score: {self.score}")

    def _draw_player(self):
        row, col = self.player.pos
        self.board[row][col] = f"player_{self.player.facing}"
