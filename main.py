from pathlib import Path

from game2dboard import Board

from maze_chase.game import Game
from maze_chase.map import setup_board
from maze_chase.maze import Maze

LEVELS_DIR = Path(__file__).resolve().parent / "levels"


def main():
    maze = Maze(LEVELS_DIR / "level1.txt")

    board = Board(maze.rows, maze.cols)
    setup_board(board)
    Game(board, maze)
    board.show()


if __name__ == "__main__":
    main()
