"""Draws the game on a game2dboard Board."""

TILE_SIZE = 24
BACKGROUND = "#05060F"
TEXT_COLOR = "#FFD8A8"
STATUS_FONT_SIZE = 24

# Bit used for each neighbour that is also a wall (same as tools/make_sprites.py).
UP, RIGHT, DOWN, LEFT = 1, 2, 4, 8


def setup_board(board):
    """Configures the board: no grid lines and a big status bar at the top."""
    board.title = "Maze Chase"
    board.cell_size = TILE_SIZE
    board.margin = 0
    board.cell_spacing = 0
    board.cell_color = BACKGROUND
    board.margin_color = BACKGROUND
    board.grid_color = BACKGROUND
    board.create_output(color=TEXT_COLOR, background_color=BACKGROUND)

    # game2dboard puts the status bar at the bottom with small, left-aligned
    # text and has no option to change it. We move it to the top and centre
    # it using its internal attributes (_msgbar and _label).
    board._msgbar.pack_configure(side="top")
    board._msgbar._label.configure(
        anchor="center", font=(None, STATUS_FONT_SIZE, "bold")
    )


def draw_maze(board, maze):
    """Paints every tile of the maze on the board."""
    for row in range(maze.rows):
        for col in range(maze.cols):
            board[row][col] = tile_image(maze, row, col)


def tile_image(maze, row, col):
    """Returns the image name for a tile, or None for empty floor."""
    tile = maze.grid[row][col]
    pos = (row, col)

    if tile == "#":
        return f"wall_{wall_mask(maze, row, col)}"
    if tile == "-":
        return "door"
    if tile == "~":
        return "mud"
    if pos in maze.power_pellets:
        return "power"
    if pos in maze.dots:
        return "dot"
    return None


def wall_mask(maze, row, col):
    """Bitmask with one bit per neighbour that is a wall.

    Tiles outside the map count as walls, so the outer border has no
    line on its outside.
    """
    mask = 0
    for bit, d_row, d_col in ((UP, -1, 0), (RIGHT, 0, 1), (DOWN, 1, 0), (LEFT, 0, -1)):
        n_row, n_col = row + d_row, col + d_col
        outside = not (0 <= n_row < maze.rows and 0 <= n_col < maze.cols)
        if outside or maze.grid[n_row][n_col] == "#":
            mask |= bit
    return mask
