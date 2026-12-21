# 15 · Frequency Tracker

**Time box: 20 min.**

```python
class FrequencyTracker:
    def __init__(self): ...
    def add(self, x: int) -> None: ...             # add one copy of x
    def delete_one(self, x: int) -> None: ...      # remove one copy of x; do nothing if there is none
    def has_frequency(self, f: int) -> bool: ...   # is there a number that is present exactly f times?
```

All three operations must be O(1).

```python
t = FrequencyTracker()
t.add(3); t.add(3)
t.has_frequency(2)     # True
t.delete_one(3)
t.has_frequency(2)     # False
t.has_frequency(1)     # True
```

## Follow-ups (answer aloud)

1. Which two maps do you keep? What is the invariant between them?
2. Add `most_frequent()` in O(1). (Keep the largest frequency; when its count goes to 0, it goes down by 1.)
3. Keep only the last `n` items that were added (a sliding window). Report the average and the most
   frequent value of the window. Which structures do you add?
