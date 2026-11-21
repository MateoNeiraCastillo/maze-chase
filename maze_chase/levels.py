from maze_chase.ghosts import Hound, Strategist, Tracker, Trapper

# One entry per level: the map file (in the levels/ folder) and the ghosts.
# The first ghost starts outside the house; the others wait inside and leave
# in this order.
LEVELS = [
    {"map": "level1.txt", "ghosts": [Hound]},
    {"map": "level1.txt", "ghosts": [Hound, Tracker]},
    {"map": "level3.txt", "ghosts": [Hound, Tracker, Strategist]},
    {"map": "level3.txt", "ghosts": [Hound, Tracker, Strategist, Trapper]},
]
