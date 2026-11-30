# 06 · Kernel Busy Time

**Optional warm-up. Time box: 15 min.** The classic Merge Intervals problem, as a profiler question.

```python
def busy_time(intervals: list[list[int]]) -> int
```

A profiler recorded the kernels that ran on one device. Each kernel is a half-open interval
`[start, end)`. Kernels can overlap (several streams) or nest. The list is not sorted.

Return the total time the device was busy: the length of the union of all intervals.

## Examples

```
[[0,4],[2,6],[8,10]] -> 8     [0,6) and [8,10)
[[1,3],[3,5]]        -> 4     touching intervals: no gap, no double count
[[0,10],[2,3],[4,5]] -> 10    nested
[]                   -> 0
```

## Constraints

- `0 <= len(intervals) <= 5·10^4`, `0 <= start <= end <= 10^9`. Zero-length intervals add nothing.
- Marking every time unit is too slow and uses too much memory.

## Clarify first

- Are the intervals half-open or closed? Do touching intervals count as one busy block?
- Are they sorted? Can `start == end`?

## Follow-ups to answer aloud

1. Also return the idle gaps between busy blocks. Then the utilization: busy / (last end − first start).
2. Intervals arrive sorted by start, as a stream too large for memory. What do you keep? (Only the current
   merged block.)
3. What is the maximum number of kernels running at the same time? (Sweep line: +1 at start, −1 at end, and
   sort ends before starts at the same time for half-open intervals.)
4. Several devices: how do you return busy time per device in one pass?
