from pathlib import Path

from game2dboard import Board

from maze_chase.game import Game
from maze_chase.map import setup_board
from maze_chase.maze import Maze

LEVELS_DIR = Path(__file__).resolve().parent / "levels"


def main():
    maze = Maze(LEVELS_DIR / "level3.txt")  # temporary: level 3 has mud

    board = Board(maze.rows, maze.cols)
    setup_board(board)
    Game(board, maze)
    board.show()


if __name__ == "__main__":
    main()
