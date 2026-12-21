"""Reference: shortest path with removals. BFS; the state is (row, col, removals left)."""
from collections import deque


def shortest_path(grid, k):
    rows, cols = len(grid), len(grid[0])
    if rows == 1 and cols == 1:
        return 0
    k = min(k, rows + cols - 2)                   # more than this is never necessary
    best = [[-1] * cols for _ in range(rows)]     # most removals left when a cell was reached
    best[0][0] = k
    q = deque([(0, 0, k, 0)])
    while q:
        r, c, left, steps = q.popleft()
        for nr, nc in ((r + 1, c), (r - 1, c), (r, c + 1), (r, c - 1)):
            if 0 <= nr < rows and 0 <= nc < cols:
                nleft = left - grid[nr][nc]
                if nleft > best[nr][nc]:          # a later visit is useful only with more removals left
                    if nr == rows - 1 and nc == cols - 1:
                        return steps + 1
                    best[nr][nc] = nleft
                    q.append((nr, nc, nleft, steps + 1))
    return -1
