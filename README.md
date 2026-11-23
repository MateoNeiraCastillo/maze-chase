# Maze Chase

A maze chase game made in Python with [game2dboard](https://pypi.org/project/game2dboard/).

## How to run

Requires Python 3.12 with Tkinter (the installer from python.org includes it).

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python3 main.py
```

## How to play

Eat all the dots in the maze to complete the level. Avoid the ghosts: if one catches you, you lose a life.

- **Power pellets** (big dots) frighten the ghosts for a few seconds. While they are blue you can eat them for extra points.
- **Mud** slows down everyone who walks on it, you and the ghosts.
- There are **4 levels**, and each one adds a new ghost. Your score and lives carry over to the next level.
- You start with **3 lives**. Losing all of them ends the game.

### Points

| Item | Points |
|---|---|
| Dot | 10 |
| Power pellet | 50 |
| Ghost | 200, 400, 800, 1600 (doubles for each ghost eaten with the same pellet) |

### Controls

| Key | Action |
|---|---|
| Arrow keys | Move |
| P | Pause / continue |
| R | Restart from level 1 |
| Esc | Quit |

On macOS, if the arrow keys do not respond, click once on the game window.
