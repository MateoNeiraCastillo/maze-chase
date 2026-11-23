from collections import deque

from maze_chase.levels import LEVELS
from maze_chase.map import draw_maze, tile_image
from maze_chase.maze import Maze
from maze_chase.modes import (
    EATEN,
    FLASH_SECONDS,
    FRIGHTENED,
    FRIGHTENED_SECONDS,
    LEAVING,
    LEVEL_1_SCHEDULE,
    ModeSchedule,
)
from maze_chase.pathfinding import HouseRoutes
from maze_chase.player import Player

TICK_MS = 150

DOT_POINTS = 10
POWER_POINTS = 50
FIRST_GHOST_POINTS = 200
START_LIVES = 3

RELEASE_DOTS = [0, 30, 60]
IDLE_RELEASE_SECONDS = 4
LEVEL_PAUSE_SECONDS = 2

KEYS = {"Up": "up", "Down": "down", "Left": "left", "Right": "right"}
PAUSE_KEYS = {"p", "P"}
RESTART_KEYS = {"r", "R"}
QUIT_KEY = "Escape"


def seconds_to_ticks(seconds):
    return round(seconds * 1000 / TICK_MS)


class Game:
    """Holds the game state and runs one update per tick."""

    def __init__(self, board, levels_dir):
        self.board = board
        self.levels_dir = levels_dir
        board.on_key_press = self.on_key_press
        board.on_timer = self.tick
        self._new_game()

    def _new_game(self):
        """Starts a new game from level 1, with no points and all the lives."""
        self.score = 0
        self.lives = START_LIVES
        self.paused = False
        self.over = False
        self._start_level(0)
        self.board.start_timer(TICK_MS)

    def _start_level(self, index):
        """Loads level `index` from the LEVELS table. The score and the
        lives carry over from the previous level."""
        self.level = index
        self.maze = Maze(self.levels_dir / LEVELS[index]["map"])
        self.player = Player(self.maze.player_start)

        routes = HouseRoutes(self.maze)
        centre = self.maze.house_slots[0]
        first, *inside = LEVELS[index]["ghosts"]
        self.ghosts = [first(self.maze.ghost_start, centre, routes)]
        for ghost_class, slot in zip(inside, self.maze.house_slots):
            self.ghosts.append(ghost_class(slot, slot, routes))

        self.modes = ModeSchedule(LEVEL_1_SCHEDULE, TICK_MS)
        self._apply_mode(reverse=False)
        self._reset_house()
        self.frightened_ticks = 0
        self.ghosts_eaten = 0

        draw_maze(self.board, self.maze)
        self._draw_actors()
        self.pause_ticks = seconds_to_ticks(LEVEL_PAUSE_SECONDS)
        self.board.print(f"Level {index + 1}")

    def on_key_press(self, key):
        """Arrows move the player, P pauses, R restarts and Escape quits."""
        if key == QUIT_KEY:
            self.board.close()
        elif key in RESTART_KEYS:
            self._new_game()
        elif key in PAUSE_KEYS and not self.over:
            self._toggle_pause()
        elif key in KEYS and not self.paused:
            self.player.next_direction = KEYS[key]

    def _toggle_pause(self):
        """Stops or resumes the game. While paused the status bar says so."""
        self.paused = not self.paused
        if self.paused:
            self.board.print("Paused   (P to continue)")
        else:
            self._show_status()

    def _end_game(self, message):
        """Stops the game and shows the final message."""
        self.over = True
        self.board.stop_timer()
        self.board.print(f"{message}   Score: {self.score}   (R to play again)")

    def tick(self):
        """One step of the game, called by the board timer.

        Order: move the player, check collisions, update the modes and the
        house, move the ghosts, check collisions again, redraw, check if the
        level is complete.
        """
        if self.paused:
            return
        if self.pause_ticks > 0:
            self.pause_ticks -= 1
            if self.pause_ticks == 0:
                self._show_status()
            return

        old_positions = [self.player.pos] + [g.pos for g in self.ghosts]

        player_from = self.player.pos
        if self.player.update(self.maze):
            self._eat()
        for ghost in self.ghosts:
            if self._collides(player_from, ghost) and self._hit(ghost, old_positions):
                return

        self._update_modes()
        self._update_house()

        for ghost in self.ghosts:
            ghost_from = ghost.pos
            ghost.update(self.maze, self.player)
            if ghost.mode == LEAVING and ghost.pos == self.maze.ghost_start:
                ghost.set_mode(self.modes.mode, reverse=False)
            if self._collides(player_from, ghost, ghost_from) and self._hit(
                ghost, old_positions
            ):
                return

        self._redraw(old_positions)

        if not self.maze.dots and not self.maze.power_pellets:
            self._level_complete()

    def _level_complete(self):
        """Starts the next level, or ends the game after the last one."""
        if self.level + 1 < len(LEVELS):
            self._start_level(self.level + 1)
        else:
            self._end_game("You win!")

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

    def _reset_house(self):
        """The ghosts that start inside the house wait in a FIFO queue, each
        one with the number of dots the player must eat before it leaves."""
        inside = [g for g in self.ghosts if g.starts_inside]
        self.house_queue = deque(zip(inside, RELEASE_DOTS))
        self.dots_counter = 0
        self.idle_ticks = 0

    def _update_house(self):
        """Lets the first ghost of the queue out when the player has eaten
        enough dots, or when the player has not eaten anything for a while."""
        self.idle_ticks += 1
        if not self.house_queue:
            return
        ghost, dots_needed = self.house_queue[0]
        idle = self.idle_ticks >= seconds_to_ticks(IDLE_RELEASE_SECONDS)
        if self.dots_counter >= dots_needed or idle:
            self.house_queue.popleft()
            ghost.mode = LEAVING
            self.dots_counter = 0
            self.idle_ticks = 0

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
        if not ghost.is_active:
            return False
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
        self._reset_house()
        self._redraw(old_positions)

        if self.lives == 0:
            self._end_game("Game Over")
        else:
            self._show_status()

    def _apply_mode(self, reverse=True):
        """Gives the current mode of the schedule to every active ghost."""
        for ghost in self.ghosts:
            if ghost.is_active:
                ghost.set_mode(self.modes.mode, reverse)

    def _frighten(self):
        """A power pellet frightens every active ghost. Eating another pellet
        restarts the time and the points chain."""
        self.frightened_ticks = seconds_to_ticks(FRIGHTENED_SECONDS)
        self.ghosts_eaten = 0
        for ghost in self.ghosts:
            if ghost.is_active or ghost.mode == FRIGHTENED:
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
        self.dots_counter += 1
        self.idle_ticks = 0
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
        if ghost.is_eyes:
            return f"eyes_{ghost.facing}"
        if ghost.mode == FRIGHTENED:
            flashing = self.frightened_ticks <= seconds_to_ticks(FLASH_SECONDS)
            if flashing and (self.frightened_ticks // 2) % 2 == 0:
                return "frightened_flash"
            return "frightened"
        return f"{ghost.NAME}_{ghost.facing}"
