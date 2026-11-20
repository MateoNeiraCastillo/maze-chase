from maze_chase.ghosts import Hound
from maze_chase.map import draw_maze, tile_image
from maze_chase.modes import LEVEL_1_SCHEDULE, ModeSchedule
from maze_chase.player import Player

TICK_MS = 150  # duration of one tick in milliseconds

DOT_POINTS = 10
POWER_POINTS = 50
START_LIVES = 3

# Keyboard key names (from tkinter) mapped to directions.
KEYS = {"Up": "up", "Down": "down", "Left": "left", "Right": "right"}


class Game:
    """Holds the game state and runs one update per tick."""

    def __init__(self, board, maze):
        self.board = board
        self.maze = maze
        self.player = Player(maze.player_start)
        self.chasers = [Hound(maze.chaser_start)]
        self.modes = ModeSchedule(LEVEL_1_SCHEDULE, TICK_MS)
        self._apply_mode(reverse=False)
        self.score = 0
        self.lives = START_LIVES

        draw_maze(board, maze)
        self._draw_actors()
        self._show_status()

        board.on_key_press = self.on_key_press
        board.on_timer = self.tick
        board.start_timer(TICK_MS)

    def on_key_press(self, key):
        if key in KEYS:
            self.player.next_direction = KEYS[key]

    def tick(self):
        """One step of the game, called by the board timer.

        Order: move the player, check collisions, update the mode, move the
        chasers, check collisions again, redraw, check if the level is complete.
        """
        old_positions = [self.player.pos] + [c.pos for c in self.chasers]

        player_from = self.player.pos
        if self.player.update(self.maze):
            self._eat()
        if self._caught(player_from):
            self._lose_life(old_positions)
            return

        if self.modes.tick():
            self._apply_mode()

        for chaser in self.chasers:
            chaser_from = chaser.pos
            chaser.update(self.maze, self.player)
            if self._caught(player_from, chaser, chaser_from):
                self._lose_life(old_positions)
                return

        self._redraw(old_positions)

        if not self.maze.dots and not self.maze.power_pellets:
            self.board.stop_timer()
            self.board.print(f"Level complete!   Score: {self.score}")

    def _caught(self, player_from, chaser=None, chaser_from=None):
        """Checks if a chaser caught the player.

        A chaser catches the player when both are on the same tile, or when
        they swap tiles in the same tick (they would pass through each other).
        """
        chasers = [chaser] if chaser else self.chasers
        for c in chasers:
            same_tile = c.pos == self.player.pos
            swapped = (
                chaser_from is not None
                and c.pos == player_from
                and chaser_from == self.player.pos
            )
            if same_tile or swapped:
                return True
        return False

    def _lose_life(self, old_positions):
        """Takes a life and puts everyone back at their start tiles."""
        old_positions = (
            old_positions + [self.player.pos] + [c.pos for c in self.chasers]
        )
        self.lives -= 1
        self.player.reset()
        for chaser in self.chasers:
            chaser.reset()
        self.modes.reset()
        self._apply_mode(reverse=False)
        self._redraw(old_positions)

        if self.lives == 0:
            self.board.stop_timer()
            self.board.print(f"Game Over   Score: {self.score}")
        else:
            self._show_status()

    def _apply_mode(self, reverse=True):
        """Gives the current mode of the schedule to every chaser."""
        for chaser in self.chasers:
            chaser.set_mode(self.modes.mode, reverse)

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
        self.board.print(f"Score: {self.score}   Lives: {'♥' * self.lives}")

    def _redraw(self, old_positions):
        """Restores the tiles the actors left, then draws the actors."""
        for row, col in old_positions:
            self.board[row][col] = tile_image(self.maze, row, col)
        self._draw_actors()

    def _draw_actors(self):
        row, col = self.player.pos
        self.board[row][col] = f"player_{self.player.facing}"
        for chaser in self.chasers:
            row, col = chaser.pos
            self.board[row][col] = chaser.sprite
