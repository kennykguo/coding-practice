# 10 · Free Intervals

**Time box: 20 min.**

```python
def free_intervals(busy: list[list[int]], start: int, end: int) -> list[list[int]]: ...
```

Each `[s, e]` in `busy` is a time interval in which an obstacle is present, from `s` up to but not including
`e` (`s < e`). The list is not sorted and intervals can overlap. Return the intervals inside `[start, end]`
in which there is no obstacle, sorted, each as long as possible. `start < end`.

```python
free_intervals([[2, 4], [6, 8]], 0, 10)          # [[0, 2], [4, 6], [8, 10]]
free_intervals([[5, 9], [1, 3], [2, 6]], 0, 9)   # [[0, 1]]
free_intervals([[1, 2], [2, 3]], 1, 4)           # [[3, 4]]
```

## Follow-ups (answer aloud)

1. Complexity. What if `busy` is already sorted?
2. Return only the gaps that are `min_length` or longer.
3. There are `k` sorted lists of busy intervals (one per sensor). Find the times that are free in all of
   them without one big sort. (A heap, as in a k-way merge.)
4. Two sorted lists: return the intersections of the lists. (Two pointers.)
