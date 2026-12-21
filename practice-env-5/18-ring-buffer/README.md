# 18 · Ring Buffer That Keeps the Newest Items

**Time box: 30 min.**

A producer (for example a camera) makes items faster than the consumer can use them. Old items have no
value. The buffer keeps the newest `capacity` items in a fixed block of memory.

```python
class RingBuffer:
    def __init__(self, capacity: int): ...
    def push(self, item) -> bool: ...
    def pop(self): ...
    def snapshot(self) -> list: ...
    def close(self) -> None: ...
    dropped: int          # number of items that were written over
```

- `push` never blocks. If the buffer is full, the new item replaces the **oldest** item, and `dropped`
  goes up by 1. It returns `True`, or `False` (and stores nothing) after `close`.
- `pop` removes and returns the oldest item. If the buffer is empty, it blocks. After `close`, it returns
  the items that remain and then `None`. Items are never `None`.
- `snapshot` returns the items from oldest to newest and removes nothing.
- All methods are safe with many threads.
- Rule: allocate one list of `capacity` slots in `__init__` and use index arithmetic (a head index and a
  count). Do not use `deque`, `list.pop(0)`, `insert` or `del`.

```python
rb = RingBuffer(3)
for x in "abcde":
    rb.push(x)
rb.snapshot()     # ["c", "d", "e"]
rb.dropped        # 2
rb.pop()          # "c"
```

## Follow-ups (answer aloud)

1. Why a fixed array and not a linked list or a list that grows? (No allocation per item, one block of
   memory, good for the cache.)
2. With a head index and a tail index only, how do you tell "full" from "empty"? Give two ways.
3. Why set the slot to `None` in `pop`?
4. Compare with problem 01: block when full, or write over the oldest. Which one is right for a video
   player that must show every frame? For a live camera view?
5. One producer and one consumer: how can this work with no lock? (Each side writes only its own index;
   the indexes are atomic.)
