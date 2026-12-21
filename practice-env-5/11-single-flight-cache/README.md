# 11 · Cache With One Computation per Key

**Priority: high. Time box: 35 min.**

```python
class Cache:
    def __init__(self, compute): ...     # compute(key) -> value. It is slow, and it can raise.
    def get(self, key): ...
```

- If the value for `key` is in the cache, `get` returns it immediately.
- If not, `get` calls `compute(key)`, stores the result, and returns it.
- **One computation per key.** If a thread is computing a key and other threads call `get` with the same
  key, they wait for that result. They do not call `compute` again.
- **Different keys do not wait for each other.** Two threads that ask for two missing keys compute at the
  same time. A `get` for a cached key does not wait for a computation of another key.
- If `compute` raises, the thread that called it gets the exception and nothing is stored. Threads that
  waited for that key continue: one of them calls `compute` again.
- A value can be any object, including `0` and `None`.

## Clarify first

- Does a waiting thread get the same exception, or does it try again? (Here: it tries again.)
- Is there a size limit or an expiry time? (No. See the follow-ups.)

## Follow-ups (answer aloud)

1. What goes wrong with one lock around the complete `get`? What goes wrong with no waiting at all
   (check, compute, store)?
2. Your version uses one `Condition` for all keys, so `notify_all` wakes threads that wait for other keys.
   When is that a problem, and what is the alternative? (One event or lock per key in flight.)
3. Add a capacity with least-recently-used eviction. Which operations must be in the same critical section?
4. Add an expiry time for each entry. A value expires while 50 threads ask for it: how many computations?
