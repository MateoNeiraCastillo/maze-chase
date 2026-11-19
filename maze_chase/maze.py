class Maze:
    """Loads a level from a text file and stores its terrain.

    The grid only keeps the terrain: '#' wall, ' ' floor, '~' mud, '-' door.
    Dots, power pellets, the player start and the chaser house are stored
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
            raise ValueError(f"{path}: the map has no chaser house ('H').")

        if self.player_start is None:
            self.player_start = self._first_walkable_tile()

    def _first_walkable_tile(self):
        """Returns the first floor or mud tile, reading from the top left."""
        for row in range(self.rows):
            for col in range(self.cols):
                pos = (row, col)
                if self.grid[row][col] in " ~" and pos not in self.house:
                    return pos
        raise ValueError("The map has no walkable tiles.")
