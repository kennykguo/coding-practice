# 08 · Mirror Line

**Time box: 20 min.**

```python
def is_reflected(points: list[list[int]]) -> bool: ...
```

`points` are integer points on a plane. Return `True` if there is a vertical line (parallel to the y-axis)
such that the mirror image of every point is also a point in the list. A point on the line is its own image.
Duplicate points count as one point.

```python
is_reflected([[1, 1], [-1, 1]])     # True: the line x = 0
is_reflected([[1, 1], [-1, -1]])    # False
is_reflected([[0, 0], [1, 0]])      # True: the line x = 0.5
```

Target: O(n) time. Do not sort.

## Follow-ups (answer aloud)

1. Where must the line be, if it exists? Why does that give one candidate only?
2. How do you avoid fractions for a line such as x = 0.5?
3. The points are floating-point numbers. What breaks, and what do you do?
4. The line can be vertical or horizontal. What changes?
