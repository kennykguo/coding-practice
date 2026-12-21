"""Reference: task order (Kahn's algorithm)."""
from collections import deque


def find_order(n, prerequisites):
    after = [[] for _ in range(n)]
    indeg = [0] * n
    for task, before in prerequisites:
        after[before].append(task)
        indeg[task] += 1
    q = deque(i for i in range(n) if indeg[i] == 0)
    order = []
    while q:
        i = q.popleft()
        order.append(i)
        for j in after[i]:
            indeg[j] -= 1
            if indeg[j] == 0:
                q.append(j)
    return order if len(order) == n else []
