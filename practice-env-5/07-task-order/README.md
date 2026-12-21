# 07 · Task Order

**Priority: high. Time box: 20 min, then go to 04 for the threaded version.**

```python
def find_order(n: int, prerequisites: list[list[int]]) -> list[int]: ...
```

There are `n` tasks, `0` to `n - 1`. `[a, b]` in `prerequisites` means: task `b` must be done before task `a`.
Return an order that does all tasks. If there is more than one, return any of them. If there is none
(a cycle), return `[]`.

```python
find_order(2, [[1, 0]])                           # [0, 1]
find_order(4, [[1, 0], [2, 0], [3, 1], [3, 2]])   # [0, 1, 2, 3] or [0, 2, 1, 3]
find_order(2, [[0, 1], [1, 0]])                   # []
```

Constraints: `n` up to 50,000 (a recursive depth-first search is too deep).

## Follow-ups (answer aloud)

1. Complexity in terms of tasks and prerequisites.
2. Return the smallest order by task number. What changes? (A heap in place of the queue.)
3. Each task takes time `t[i]` and there is no limit on workers. What is the earliest finish time?
4. "How do you change the code for multiple threads?" Say the answer in four sentences, then do 04.
