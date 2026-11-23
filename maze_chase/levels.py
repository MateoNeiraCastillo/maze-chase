from maze_chase.ghosts import Hound, Strategist, Tracker, Trapper

LEVELS = [
    {"map": "level1.txt", "ghosts": [Hound]},
    {"map": "level1.txt", "ghosts": [Hound, Tracker]},
    {"map": "level3.txt", "ghosts": [Hound, Tracker, Strategist]},
    {"map": "level3.txt", "ghosts": [Hound, Tracker, Strategist, Trapper]},
]
