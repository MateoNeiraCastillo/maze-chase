from pathlib import Path

from game2dboard import Board

from maze_chase.game import Game
from maze_chase.levels import LEVELS
from maze_chase.map import setup_board
from maze_chase.maze import Maze

LEVELS_DIR = Path(__file__).resolve().parent / "levels"


def main():
    # All levels have the same size, so the first map gives the board size.
    first_maze = Maze(LEVELS_DIR / LEVELS[0]["map"])

    board = Board(first_maze.rows, first_maze.cols)
    setup_board(board)
    Game(board, LEVELS_DIR)
    board.show()


if __name__ == "__main__":
    main()
