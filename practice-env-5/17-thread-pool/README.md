# 17 · Thread Pool With Futures

**Time box: 40 min.**

```python
class ThreadPool:
    def __init__(self, num_workers: int): ...
    def submit(self, fn, *args) -> "Future": ...
    def shutdown(self) -> None: ...

class Future:
    def done(self) -> bool: ...
    def result(self): ...
```

- The pool starts `num_workers` threads. `submit` puts `fn(*args)` in a queue and returns a `Future`
  immediately. A free worker runs the task. Tasks start in the order of `submit`.
- `future.result()` blocks until the task has finished. It returns the value of the task. If the task
  raised an exception, `result()` raises the same exception. Many threads can call `result()` on one future.
- `future.done()` is `True` after the task has finished (with a value or an exception).
- A task that raises does not stop its worker.
- `shutdown()` stops new work: a later `submit` raises `RuntimeError`. Tasks that are already in the queue
  still run. `shutdown` returns after all of them have finished and all workers have ended.
- Rule: use `threading` only (no `concurrent.futures`, no `queue`).

## Follow-ups (answer aloud)

1. How does an idle worker sleep, and what wakes it up? What is different at shutdown?
2. `notify` or `notify_all` in `submit`? In `shutdown`? In the future?
3. A task submits a second task and waits for its result. With one worker, what happens?
4. Add a limit on the queue. What must `submit` do when the queue is full: block, fail, or drop?
5. Add `result(timeout)` and cancel of a task that has not started.
