from collections import deque

from maze_chase.player import is_free


def bfs_distances(maze, start):
    """Breadth-first search from `start` over the free tiles.

    Returns a dictionary tile -> number of steps from `start`. Following
    the tiles with decreasing distance leads back to `start` by a shortest
    path. Cost: O(V + E).
    """
    distances = {start: 0}
    queue = deque([start])

    while queue:
        tile = queue.popleft()
        for neighbour in maze.graph[tile]:
            if neighbour not in distances and is_free(maze, neighbour):
                distances[neighbour] = distances[tile] + 1
                queue.append(neighbour)

    return distances
