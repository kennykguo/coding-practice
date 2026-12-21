# 03 · Periodic Job Scheduler

**Priority: highest (the most frequent report). Time box: 45 min.** Do 16 first: it is the design that
the reports describe. This page is the other design, one thread per job.

In the reports there is no template: "run a function at a given rate in the background, and let me stop it"
is all you get. You choose what `deschedule` takes (the function, or an id that `schedule` returns) and you
write the tests. This page fixes one API so that the checker can run. On your second attempt, start from a
blank file and design the API yourself.

```python
class JobScheduler:
    def __init__(self): ...
    def schedule(self, fn, hz: float) -> int: ...
    def deschedule(self, job_id: int) -> bool: ...
    def shutdown(self) -> None: ...
```

- `schedule(fn, hz)` makes `fn()` run in the background `hz` times per second. It returns immediately with a
  job id. Each job has a different id.
- The first run is one period (`1 / hz` seconds) after the `schedule` call. Run `k` (from 0) is at
  `schedule time + (k + 1) * period`. Errors must not add up.
- Jobs are independent. A job that takes a long time must not delay a different job.
- Two runs of the same job never overlap. If a run is longer than the period, the next run starts late.
- If `fn` raises an exception, that job keeps its schedule and the other jobs continue.
- `deschedule(job_id)` stops the job and returns `True`. It returns `False` if the id is unknown or the job was
  already stopped. A run that is in progress can finish. No new run starts (the checker allows 30 ms).
- A job can call `deschedule` with its own id from inside `fn`. This must not deadlock.
- `shutdown()` stops all jobs and returns when all scheduler threads have ended.
- All methods can be called from any thread.

## Clarify first

- Does the first run happen immediately or after one period?
- Can a slow job delay other jobs? (This decides: one thread per job, or one timer thread plus workers.)
- What must happen when a run takes longer than its period: skip runs, or run late?
- Does `deschedule` wait for a run that is in progress?

## Follow-ups (answer aloud)

1. Your design uses one thread per job. Write the outline of the other design: one timer thread with a
   min-heap of `(next_due, job_id)`, a `Condition` with `wait(timeout)`, and a pool of workers. What wakes
   the timer thread when a new job is due earlier than the current sleep?
2. Why is `Event.wait(timeout)` better than `time.sleep` in the job loop?
3. `deschedule` returns and then one more run starts. Show the sequence of events. How do you close this
   window, and what new risk does the fix bring? (A lock held during `fn`, and the self-deschedule case.)
4. 10,000 jobs: what breaks first?
