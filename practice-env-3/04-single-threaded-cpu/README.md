# 04 · Single-Threaded CPU

**Priority: medium. Time box: 40 min.** This is the standard Single-Threaded CPU problem. Of the
standard problems, it is the closest to the event-loop mechanics: a clock, events that arrive over time, and a heap of ready work.

```python
def get_order(tasks: list[list[int]]) -> list[int]
```

`tasks[i] = [enqueue_time, processing_time]`. Task `i` becomes available at `enqueue_time` and needs
`processing_time` units of CPU. One CPU processes tasks one at a time:

- If the CPU is idle and no task is available, it stays idle until a task becomes available.
- When the CPU is idle and tasks are available, it picks the one with the **shortest processing time**.
  Ties go to the **smallest index**.
- Once it starts a task, it finishes it without stopping. It can start the next task at the moment the
  current one finishes.

Return the task indices in the order the CPU processes them.

## Examples

```
tasks = [[1,2],[2,4],[3,2],[4,1]]        -> [0,2,3,1]
  t=1 run 0 (until 3). Available at 3: 1, 2 -> run 2 (until 5). Available: 1, 3 -> run 3, then 1.

tasks = [[7,10],[7,12],[7,5],[7,4],[7,2]] -> [4,3,2,0,1]
  All arrive together: shortest first.

tasks = [[5,2],[1,1],[10,3]]             -> [1,0,2]
  Idle until 1, run 1 (until 2). Idle until 5, run 0 (until 7). Idle until 10, run 2.
```

## Constraints

- `1 <= len(tasks) <= 5·10^4`, `1 <= enqueue_time, processing_time <= 10^9`.
- An O(n²) scan for the next task is too slow on the large tests.

## Clarify first

- Tie rule (processing time, then index)? Can the CPU start a task at the same moment another finishes?
- Are tasks sorted by enqueue time? (No. Sort indices, but keep the original index for the answer.)

## Follow-ups to answer aloud

1. Why must you jump the clock when nothing is ready instead of stepping one unit at a time?
2. `k` CPUs instead of one: what extra heap do you need? (Free times of the CPUs.)
3. Preemption: a shorter task arrives while a long one runs. How would shortest-remaining-time-first change
   the loop?
4. A profiler shows this schedule. Which numbers per task would you report? (Wait time = start − enqueue,
   turnaround = finish − enqueue, and CPU idle time.)
