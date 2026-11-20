from collections import deque

CHASE = "chase"
SCATTER = "scatter"
FRIGHTENED = "frightened"
EATEN = "eaten"
HOUSE = "house"  # waiting inside the house
LEAVING = "leaving"  # walking out of the house
ENTERING = "entering"  # eyes walking into the house to regenerate

FRIGHTENED_SECONDS = 6
FLASH_SECONDS = 2  # the last seconds of frightened mode, flashing

# (mode, seconds) pairs from the original Pac-Man, level 1.
# None means the mode lasts forever.
LEVEL_1_SCHEDULE = [
    (SCATTER, 7),
    (CHASE, 20),
    (SCATTER, 7),
    (CHASE, 20),
    (SCATTER, 5),
    (CHASE, 20),
    (SCATTER, 5),
    (CHASE, None),
]


class ModeSchedule:
    """Decides when all ghosts switch between chase and scatter.

    The schedule is a FIFO queue of (mode, duration) pairs: when the current
    duration runs out, the next pair is taken from the front of the queue.
    """

    def __init__(self, schedule, tick_ms):
        self.schedule = schedule
        self.tick_ms = tick_ms
        self.reset()

    def reset(self):
        """Starts the schedule again from the beginning."""
        self.queue = deque(self.schedule)
        self._next_mode()

    def tick(self):
        """Advances one tick. Returns True if the mode changed."""
        if self.ticks_left is None:  # the last mode lasts forever
            return False
        self.ticks_left -= 1
        if self.ticks_left > 0:
            return False
        self._next_mode()
        return True

    def _next_mode(self):
        self.mode, seconds = self.queue.popleft()
        if seconds is None:
            self.ticks_left = None
        else:
            self.ticks_left = round(seconds * 1000 / self.tick_ms)
