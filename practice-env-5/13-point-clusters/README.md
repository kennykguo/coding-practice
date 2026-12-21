# 13 · Point Clusters

**Priority: highest for the algorithms round. Time box: 40 min (simple version ≈ 20, fast version ≈ 20).**

This is the one problem with a report from a full-time new-grad screen for the same organization, and a
second report gives the same problem with the follow-up below.

```python
def clusters(points: list[tuple[int, int, int]], d: int) -> list[list[int]]: ...
```

`points` are points in 3D with integer coordinates. Two points are **linked** if the straight-line distance
between them is **less than** `d`. A cluster is a group of points that are joined by a chain of links.
Return all clusters. Each cluster is a list of indexes into `points`. The order of the clusters and the
order inside a cluster are free.

```python
clusters([(0, 0, 0), (2, 0, 0), (4, 0, 0), (7, 0, 0)], 3)    # [[0, 1, 2], [3]]
clusters([(0, 0, 0), (3, 4, 0)], 5)                          # [[0], [1]]   (the distance is 5, not less)
clusters([(0, 0, 0), (3, 4, 0)], 6)                          # [[0, 1]]
```

In the first example, points 0 and 2 are 4 apart, but point 1 joins them. Point 3 is exactly 3 from point 2,
so it is alone.

Constraints: `d >= 1`. Up to 20,000 points. Coordinates can be negative. Duplicate points are separate
points (they are at distance 0, so they are always linked).

## The follow-up from the report

"There are very many points and they are far apart. What do you do?" Write the simple version first
(compare all pairs) and say its complexity. Then make it fast: the last test has 20,000 points, and all
pairs is too slow.

## Clarify first

- Is a point in a cluster if it is near **any** point of the cluster, or near **all** of them? (Any.)
- Is the limit `< d` or `<= d`? Integer or floating-point coordinates?
- What do I return: the points, the indexes, the sizes, or the count? Does the order matter?

## Follow-ups (answer aloud)

1. How do you avoid `sqrt` and floating-point errors?
2. Fast version: put each point in a cube of side `d`. Which cubes can hold a point that is nearer than `d`?
   Why must you still compute the exact distance?
3. What is the complexity when the points are spread out? When all points are in one cube?
4. Union-find or breadth-first search: what does each cost here? Explain path compression in two sentences.
5. Points arrive one at a time and you must report the number of clusters after each. What changes?
