# 16 · Periodic Jobs on One Worker Thread

**Priority: highest, with 03. Time box: 45 min.**

Problem 03 uses one thread per job. Reports describe this problem as "one thread runs the tasks while
callers schedule and cancel from another thread". That is this design. Be able to write both, and say which
one you chose and why.

```python
class TimerScheduler:
    def __init__(self): ...
    def schedule(self, fn, hz: float) -> int: ...
    def cancel(self, job_id: int) -> bool: ...
    def close(self) -> None: ...
```

- **One background thread runs all the jobs**, also when there are 50 jobs.
- `schedule(fn, hz)` returns immediately with a different id for each job. The first run is one period
  after the call. Run `k` (from 0) is due at `schedule time + (k + 1) * period`: a fixed rate, no drift.
- The worker sleeps until the earliest due time. It must not poll or spin. When a job is scheduled that is
  due earlier than the current sleep, the worker wakes up and runs it on time.
- If the worker is late (a callback was slow), it does not run the missed slots in a burst. It skips them
  and continues at the next slot of the fixed rate.
- No lock is held while `fn` runs: a callback can call `schedule` and `cancel`, also with its own id.
- If `fn` raises, the worker continues.
- `cancel(job_id)` returns `True` if the job was active, and `False` if not. A run that has started can
  finish. No later run starts.
- `close()` stops everything and returns after the worker thread has ended. After that, `schedule` raises
  `RuntimeError`. `close` is called from outside the worker.

## Clarify first

- One worker for all jobs, or can each job have a thread? Can a slow job delay other jobs?
- Fixed rate (from the planned time) or fixed delay (from the end of the last run)?
- The worker is late by three periods. Skip the missed runs, or run them all?
- What does `cancel` take: the function or an id? Must it wait for a run in progress?

## Follow-ups (answer aloud)

1. Trace it: at 0 ms a 1 Hz job is scheduled, at 100 ms a 20 Hz job. What does the worker do at 100 ms,
   and what breaks if `schedule` does not call `notify`?
2. Why a heap? What is the cost of `schedule`, of `cancel`, and of one wake-up? How do you remove a
   cancelled job from the middle of a heap? (You do not: lazy deletion.)
3. Cancelled entries fill the heap. When is that a problem, and what do you do?
4. A slow job delays all others. Give two designs that fix it and the cost of each.
5. Make `cancel` wait for a run in progress. What happens when a job cancels itself?
6. Why `time.monotonic()`? What happens to a `sleep(period)` loop over one hour?
