from collections import deque

from maze_chase.player import is_free


def bfs_distances(maze, start, walkable=is_free):
    """Breadth-first search from `start` over the tiles accepted by
    `walkable(maze, tile)`.

    Returns a dictionary tile -> number of steps from `start`. Following
    the tiles with decreasing distance leads back to `start` by a shortest
    path. Cost: O(V + E).
    """
    distances = {start: 0}
    queue = deque([start])

    while queue:
        tile = queue.popleft()
        for neighbour in maze.graph[tile]:
            if neighbour not in distances and walkable(maze, neighbour):
                distances[neighbour] = distances[tile] + 1
                queue.append(neighbour)

    return distances


def bfs_path(maze, start, goal):
    """Shortest path from `start` to `goal` over the free tiles, found with
    breadth-first search. Returns the list of tiles from start to goal, or an
    empty list if the goal cannot be reached. Cost: O(V + E)."""
    parents = {start: None}
    queue = deque([start])

    while queue:
        tile = queue.popleft()
        if tile == goal:
            break
        for neighbour in maze.graph[tile]:
            if neighbour not in parents and is_free(maze, neighbour):
                parents[neighbour] = tile
                queue.append(neighbour)

    if goal not in parents:
        return []

    path = []
    tile = goal
    while tile is not None:  # walk back from the goal using the parents
        path.append(tile)
        tile = parents[tile]
    path.reverse()
    return path


def in_house_area(maze, tile):
    """The house, its door and the tile just above the door."""
    row, col = tile
    return tile in maze.house or maze.grid[row][col] == "-" or tile == maze.ghost_start


class HouseRoutes:
    """BFS distance maps, computed once per level, that the ghosts follow to
    move between the maze and the house."""

    def __init__(self, maze):
        self.maze = maze
        self.door = maze.ghost_start
        # Eyes in the maze -> the tile above the door.
        self.to_door = bfs_distances(maze, self.door)
        # Inside the house -> out through the door.
        self.out_of_house = bfs_distances(maze, self.door, in_house_area)
        # The tile above the door -> a tile inside the house (one map per tile).
        self._into_house = {}

    def into_house(self, tile):
        if tile not in self._into_house:
            self._into_house[tile] = bfs_distances(self.maze, tile, in_house_area)
        return self._into_house[tile]
