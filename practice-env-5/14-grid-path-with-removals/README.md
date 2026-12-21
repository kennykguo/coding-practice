# 14 · Shortest Grid Path With Removals

**Hard. Time box: 40 min.** Do this after 06.

```python
def shortest_path(grid: list[list[int]], k: int) -> int: ...
```

`grid[r][c]` is `0` (empty) or `1` (obstacle). A robot starts at the top-left cell and must reach the
bottom-right cell. One step moves up, down, left or right. The robot can remove not more than `k` obstacles
(it removes an obstacle when it steps into that cell). The start and the end are empty. Return the smallest
number of steps, or `-1` if there is no path.

```python
grid = [[0, 0, 0],
        [1, 1, 0],
        [0, 0, 0],
        [0, 1, 1],
        [0, 0, 0]]
shortest_path(grid, 1)      # 6: remove the obstacle at (3, 2)
shortest_path([[0, 1, 1], [1, 1, 1], [1, 0, 0]], 1)    # -1
```

Constraints: up to 40 × 40 cells, `0 <= k <= 1600`.

## Follow-ups (answer aloud)

1. What is the state of the search? Why is `(row, col)` not sufficient?
2. Complexity. Why can you stop early when `k >= rows + cols - 2`?
3. A cell is reached two times with different numbers of removals left. Which visit can you drop?
4. Each step has a cost (not 1). Which algorithm do you use? What is a good estimate for A*?
