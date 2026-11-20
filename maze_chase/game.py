from maze_chase.ghosts import Hound
from maze_chase.map import draw_maze, tile_image
from maze_chase.modes import (
    EATEN,
    FLASH_SECONDS,
    FRIGHTENED,
    FRIGHTENED_SECONDS,
    LEVEL_1_SCHEDULE,
    ModeSchedule,
)
from maze_chase.pathfinding import bfs_distances
from maze_chase.player import Player

TICK_MS = 150  # duration of one tick in milliseconds

DOT_POINTS = 10
POWER_POINTS = 50
FIRST_GHOST_POINTS = 200  # doubles for each ghost eaten with the same pellet
START_LIVES = 3

# Keyboard key names (from tkinter) mapped to directions.
KEYS = {"Up": "up", "Down": "down", "Left": "left", "Right": "right"}


def seconds_to_ticks(seconds):
    return round(seconds * 1000 / TICK_MS)


class Game:
    """Holds the game state and runs one update per tick."""

    def __init__(self, board, maze):
        self.board = board
        self.maze = maze
        self.player = Player(maze.player_start)

        # BFS from the ghosts' start tile, computed once per level: the eyes
        # of an eaten ghost use it to go back home.
        home_map = bfs_distances(maze, maze.ghost_start)
        self.ghosts = [Hound(maze.ghost_start, home_map)]

        self.modes = ModeSchedule(LEVEL_1_SCHEDULE, TICK_MS)
        self._apply_mode(reverse=False)
        self.frightened_ticks = 0  # ticks left of frightened mode
        self.ghosts_eaten = 0  # ghosts eaten with the current pellet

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

        Order: move the player, check collisions, update the modes, move the
        ghosts, check collisions again, redraw, check if the level is complete.
        """
        old_positions = [self.player.pos] + [g.pos for g in self.ghosts]

        player_from = self.player.pos
        if self.player.update(self.maze):
            self._eat()
        for ghost in self.ghosts:
            if self._collides(player_from, ghost) and self._hit(ghost, old_positions):
                return

        self._update_modes()

        for ghost in self.ghosts:
            ghost_from = ghost.pos
            ghost.update(self.maze, self.player)
            if ghost.mode == EATEN and ghost.is_home:
                ghost.set_mode(self.modes.mode, reverse=False)  # regenerated
            if self._collides(player_from, ghost, ghost_from) and self._hit(
                ghost, old_positions
            ):
                return

        self._redraw(old_positions)

        if not self.maze.dots and not self.maze.power_pellets:
            self.board.stop_timer()
            self.board.print(f"Level complete!   Score: {self.score}")

    def _update_modes(self):
        """Frightened mode pauses the chase/scatter schedule. When it ends,
        the ghosts go back to the schedule's mode without turning back."""
        if self.frightened_ticks > 0:
            self.frightened_ticks -= 1
            if self.frightened_ticks == 0:
                for ghost in self.ghosts:
                    if ghost.mode == FRIGHTENED:
                        ghost.set_mode(self.modes.mode, reverse=False)
        elif self.modes.tick():
            self._apply_mode()

    def _collides(self, player_from, ghost, ghost_from=None):
        """True if the ghost and the player are on the same tile, or if they
        swapped tiles in the same tick (they would pass through each other)."""
        same_tile = ghost.pos == self.player.pos
        swapped = (
            ghost_from is not None
            and ghost.pos == player_from
            and ghost_from == self.player.pos
        )
        return same_tile or swapped

    def _hit(self, ghost, old_positions):
        """Handles a collision. Returns True if the tick must stop because
        the player lost a life."""
        if ghost.mode == FRIGHTENED:
            self.ghosts_eaten += 1
            self.score += FIRST_GHOST_POINTS * 2 ** (self.ghosts_eaten - 1)
            ghost.set_mode(EATEN, reverse=False)
            self._show_status()
            return False
        if ghost.mode == EATEN:
            return False  # eyes are harmless
        self._lose_life(old_positions)
        return True

    def _lose_life(self, old_positions):
        """Takes a life and puts everyone back at their start tiles."""
        old_positions = old_positions + [self.player.pos] + [g.pos for g in self.ghosts]
        self.lives -= 1
        self.player.reset()
        for ghost in self.ghosts:
            ghost.reset()
        self.modes.reset()
        self.frightened_ticks = 0
        self._apply_mode(reverse=False)
        self._redraw(old_positions)

        if self.lives == 0:
            self.board.stop_timer()
            self.board.print(f"Game Over   Score: {self.score}")
        else:
            self._show_status()

    def _apply_mode(self, reverse=True):
        """Gives the current mode of the schedule to every ghost that is
        not eaten."""
        for ghost in self.ghosts:
            if ghost.mode != EATEN:
                ghost.set_mode(self.modes.mode, reverse)

    def _frighten(self):
        """A power pellet frightens every ghost that is not eaten. Eating
        another pellet restarts the time and the points chain."""
        self.frightened_ticks = seconds_to_ticks(FRIGHTENED_SECONDS)
        self.ghosts_eaten = 0
        for ghost in self.ghosts:
            if ghost.mode != EATEN:
                ghost.set_mode(FRIGHTENED)

    def _eat(self):
        """Eats the dot or power pellet on the player's tile, if any."""
        pos = self.player.pos
        if pos in self.maze.dots:
            self.maze.dots.remove(pos)
            self.score += DOT_POINTS
        elif pos in self.maze.power_pellets:
            self.maze.power_pellets.remove(pos)
            self.score += POWER_POINTS
            self._frighten()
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
        for ghost in self.ghosts:
            row, col = ghost.pos
            self.board[row][col] = self._ghost_sprite(ghost)

    def _ghost_sprite(self, ghost):
        if ghost.mode == EATEN:
            return f"eyes_{ghost.facing}"
        if ghost.mode == FRIGHTENED:
            flashing = self.frightened_ticks <= seconds_to_ticks(FLASH_SECONDS)
            # Alternates between blue and white every 2 ticks.
            if flashing and (self.frightened_ticks // 2) % 2 == 0:
                return "frightened_flash"
            return "frightened"
        return f"{ghost.NAME}_{ghost.facing}"
