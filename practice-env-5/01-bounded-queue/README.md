# 01 · Bounded Blocking Queue

**Warm-up. Time box: 20 min.** Every other thread problem here contains this one.

```python
class BoundedQueue:
    def __init__(self, capacity: int): ...
    def put(self, item) -> bool: ...
    def get(self): ...
    def close(self) -> None: ...
```

- `put` adds an item. If the queue holds `capacity` items, `put` blocks until there is space.
  It returns `True`. If the queue is closed (before the call or while the call is blocked), it returns `False`
  and adds nothing.
- `get` removes and returns the oldest item. If the queue is empty, `get` blocks until there is an item.
  If the queue is closed and empty, it returns `None`. Items are never `None`.
- `close` stops new puts and wakes up every blocked thread. Items already in the queue still come out.
- Any number of threads can call any method at the same time.
- Rule: build it from `threading.Lock` / `threading.Condition`. Do not use the `queue` module.

## Clarify first

- Can `put` or `get` time out? (No.)
- After `close`, do the remaining items come out? (Yes. Then `get` returns `None`.)

## Follow-ups (answer aloud)

1. Why `while` and not `if` around `wait()`? Give the exact sequence of events that breaks `if`.
2. One `Condition` or two (`not_full`, `not_empty`)? What does each choice cost? With one `Condition`,
   is `notify()` safe, or do you need `notify_all()`?
3. How do you build this with two semaphores and a lock? Where does `close` make that hard?
4. C++: what replaces `with cv:` and `cv.wait()`? (`std::unique_lock`, `cv.wait(lock, predicate)`.)
