MUD_COST = 3  # moving out of a mud tile takes 3 times longer


class Maze:
    """Loads a level from a text file and stores its terrain.

    The grid only keeps the terrain: '#' wall, ' ' floor, '~' mud, '-' door.
    Dots, power pellets, the player start and the ghost house are stored
    separately.
    """

    def __init__(self, path):
        with open(path, encoding="utf-8") as file:
            lines = file.read().splitlines()

        self.rows = len(lines)
        self.cols = max(len(line) for line in lines)

        self.grid = []
        self.dots = set()
        self.power_pellets = set()
        self.house = set()
        self.player_start = None

        for row, line in enumerate(lines):
            # Short rows are padded with walls on the right.
            line = line.ljust(self.cols, "#")
            grid_row = []

            for col, char in enumerate(line):
                pos = (row, col)

                if char == ".":
                    self.dots.add(pos)
                    char = " "
                elif char == "o":
                    self.power_pellets.add(pos)
                    char = " "
                elif char == "P":
                    # Only the first 'P' is used; any other becomes floor.
                    if self.player_start is None:
                        self.player_start = pos
                    char = " "
                elif char == "H":
                    self.house.add(pos)
                    char = " "
                elif char not in "# ~-":
                    # Unknown characters are treated as walls.
                    char = "#"

                grid_row.append(char)

            self.grid.append(grid_row)

        if not self.house:
            raise ValueError(f"{path}: the map has no ghost house ('H').")

        if self.player_start is None:
            self.player_start = self._first_walkable_tile()

        self.ghost_start = self._tile_above_door(path)
        self.house_slots = self._house_slots()
        self.graph = self._build_graph()
        self.intersections = self._find_intersections()

    def cost(self, pos):
        """Cost of moving out of a tile: MUD_COST for mud, 1 for the rest.
        It is the weight of every edge that leaves the tile."""
        row, col = pos
        return MUD_COST if self.grid[row][col] == "~" else 1

    def _build_graph(self):
        """Builds the adjacency dictionary: tile -> list of neighbouring tiles.

        Every non-wall tile is a node (floor, mud, door and house). Neighbours
        are listed in the order up, left, down, right. A tile on the left or
        right edge is connected to the opposite edge when that tile is not a
        wall, which creates the tunnels automatically.
        """
        graph = {}

        for row in range(self.rows):
            for col in range(self.cols):
                if self.grid[row][col] == "#":
                    continue

                neighbours = []
                for d_row, d_col in ((-1, 0), (0, -1), (1, 0), (0, 1)):
                    n_row = row + d_row
                    n_col = (col + d_col) % self.cols  # wraps around for tunnels

                    if 0 <= n_row < self.rows and self.grid[n_row][n_col] != "#":
                        neighbours.append((n_row, n_col))

                graph[(row, col)] = neighbours

        return graph

    def _find_intersections(self):
        """Tiles of the maze (outside the house) with 3 or 4 exits."""

        def walkable(pos):
            row, col = pos
            return self.grid[row][col] in " ~" and pos not in self.house

        return {
            tile
            for tile, neighbours in self.graph.items()
            if walkable(tile) and sum(walkable(n) for n in neighbours) >= 3
        }

    def _tile_above_door(self, path):
        """Returns the tile just above the leftmost door tile of the house.
        Ghosts appear there."""
        for row in range(self.rows):
            for col in range(self.cols):
                if self.grid[row][col] == "-":
                    return row - 1, col
        raise ValueError(f"{path}: the map has no ghost house door ('-').")

    def _house_slots(self):
        """Three tiles in the middle row of the house (centre, left, right)
        where the ghosts wait or regenerate."""
        rows = sorted({row for row, _ in self.house})
        middle = rows[len(rows) // 2]
        cols = sorted(col for row, col in self.house if row == middle)
        return [
            (middle, cols[(len(cols) - 1) // 2]),
            (middle, cols[1]),
            (middle, cols[-2]),
        ]

    def _first_walkable_tile(self):
        """Returns the first floor or mud tile, reading from the top left."""
        for row in range(self.rows):
            for col in range(self.cols):
                pos = (row, col)
                if self.grid[row][col] in " ~" and pos not in self.house:
                    return pos
        raise ValueError("The map has no walkable tiles.")
