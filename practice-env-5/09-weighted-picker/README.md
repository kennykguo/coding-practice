# 09 · Weighted Picker

**Time box: 25 min.**

```python
class WeightedPicker:
    def __init__(self): ...
    def add(self, item, weight: float) -> None: ...   # if the item exists, this replaces its weight
    def remove(self, item) -> bool: ...                # False if the item is not there
    def pick(self): ...                                # None if there are no items
```

`pick` returns an item at random. The probability of an item is `its weight / the sum of all weights`.
Weights are greater than 0. Items are hashable.

```python
p = WeightedPicker()
p.add("a", 1); p.add("b", 3)
p.pick()            # "a" 25% of the time, "b" 75% of the time
p.remove("b")
p.pick()            # always "a"
```

A simple correct version first: O(1) `add` and `remove`, O(n) `pick`.

## Follow-ups (answer aloud)

1. The items never change. Make `pick` O(log n). (Prefix sums and binary search.)
2. Items change and `pick` must be O(log n). Which structure? (A Fenwick tree or a segment tree over the
   weights, with a free list for removed positions.)
3. How do you test a random function? What makes your test fail one time in a million?
4. Many threads call `add`, `remove` and `pick`. What do you lock?
