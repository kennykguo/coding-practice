"""Reference: clusters of 3D points. Union-find, with a grid of cells of side d to find near points."""
from collections import defaultdict


def clusters(points, d):
    n = len(points)
    parent = list(range(n))

    def find(x):
        while parent[x] != x:
            parent[x] = parent[parent[x]]         # path halving
            x = parent[x]
        return x

    cells = defaultdict(list)                     # cell -> indices of the points seen so far
    d2 = d * d
    for i, (x, y, z) in enumerate(points):
        cx, cy, cz = x // d, y // d, z // d       # floor division is also correct for negatives
        for dx in (-1, 0, 1):                     # a point nearer than d is in this cell or one of 26 neighbours
            for dy in (-1, 0, 1):
                for dz in (-1, 0, 1):
                    for j in cells.get((cx + dx, cy + dy, cz + dz), ()):
                        xj, yj, zj = points[j]
                        if (x - xj) ** 2 + (y - yj) ** 2 + (z - zj) ** 2 < d2:   # squared: no sqrt
                            a, b = find(i), find(j)
                            if a != b:
                                parent[a] = b
        cells[(cx, cy, cz)].append(i)             # add last, so each pair is compared one time

    groups = defaultdict(list)
    for i in range(n):
        groups[find(i)].append(i)
    return list(groups.values())
