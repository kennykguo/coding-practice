# 05 · Semaphore and Reusable Barrier

**Time box: 25 min.** Build two primitives from a `Condition`.

```python
class Semaphore:
    def __init__(self, n: int): ...      # n permits at the start (n >= 0)
    def acquire(self) -> None: ...       # take one permit; block while there are none
    def release(self) -> None: ...       # give one permit back

class Barrier:
    def __init__(self, n: int): ...
    def wait(self) -> None: ...          # block until n threads are waiting; then all n continue
```

- The barrier is reusable. After a group of `n` threads continues, the next `n` callers make a new group.
- With `n = 3` and 8 callers, two groups continue and 2 threads stay blocked until one more thread arrives.
- Rule: use `threading.Lock` / `threading.Condition` only.

## Follow-ups (answer aloud)

1. Barrier: the last thread sets `count = 0` and calls `notify_all()`. A waiter wakes up and tests
   `while count < n`. What happens? What do you test instead?
2. Semaphore: `notify()` or `notify_all()` in `release`? Why?
3. What is the difference between a mutex and a semaphore with one permit? (Ownership: who can release.)
4. Make a lock from a semaphore. Make a "wait for N workers to finish" from a semaphore.
5. Name the four conditions for a deadlock. Which one does "always take locks in the same order" remove?
