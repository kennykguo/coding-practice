# 01 · Periodic Event Loop

**Priority: highest. Time box: 45 min (Part 1 ≈ 30, Part 2 ≈ 10, follow-ups 5).**
A candidate reported this shape in a 2026 software-engineer live coding screen: implement an event loop
that accepts new events, runs each one on its own period, and uses the callback's return value to decide
whether it runs again. The exact interface below is a practice version.

Implement a single-threaded event loop on a **simulated clock** (integer time, no real sleeping).

```python
class EventLoop:
    def __init__(self): ...
    def register(self, first_due: int, period: int, callback) -> int: ...
    def run_until(self, t: int) -> None: ...
    def cancel(self, event_id: int) -> bool: ...      # Part 2
```

## Part 1: `register` and `run_until`

- The clock starts at `0`.
- `register(first_due, period, callback)` schedules `callback` to run first at time `first_due`.
  It returns an event id: `0` for the first event registered, `1` for the next, and so on.
- `run_until(t)` advances the clock to `t`. It runs every event that is due at or before `t`, in order of due
  time. When the call returns, the clock is at `t`.
- To run an event that is due at time `T`, call `callback(T)`.
  - If the callback returns `True`, the event runs again at `T + period`.
  - If it returns `False`, the event is finished. It never runs again.
- **Ties:** events due at the same time run in order of event id (the event registered first runs first).
- A callback can call `register` on the same loop while it runs (with `first_due >= T`). If the new event is
  due at or before `t`, it runs during the same `run_until` call.

## Part 2: `cancel`

- `cancel(event_id)` stops all future runs of that event. It returns `True` if the event was still active
  (registered, not finished, not cancelled). Otherwise it returns `False`: the event finished, was already
  cancelled, or the id was never returned by `register`.
- A callback can cancel any event, including its own event. If a callback cancels its own event, the event
  never runs again, whatever the callback returns.
- If a callback cancels another event that is due at the same time and has not run yet, that event does not run.

## Examples

```python
log = []
def ping(now):                       # repeats forever
    log.append((now, "ping")); return True
def once(now):                       # runs one time
    log.append((now, "once")); return False

loop = EventLoop()
loop.register(0, 3, ping)            # -> 0
loop.register(3, 10, once)           # -> 1
loop.run_until(7)                    # log: (0,"ping") (3,"ping") (3,"once") (6,"ping")
loop.run_until(9)                    # adds (9,"ping")
```
At time 3 both events are due. `ping` has the lower id, so it runs first.

```python
def parent(now):
    log.append((now, "parent"))
    loop.register(now + 1, 5, child)  # gets id 1
    return False
def child(now):
    log.append((now, "child")); return True

loop = EventLoop()
loop.register(2, 4, parent)          # -> 0
loop.run_until(12)                   # (2,"parent") (3,"child") (8,"child")
```
`child` is registered during the run at time 2. It first runs at 3, then at 8. Its next run (13) is after 12.

```python
loop = EventLoop()
loop.register(0, 2, ping)            # -> 0
loop.run_until(4)                    # (0,"ping") (2,"ping") (4,"ping")
loop.cancel(0)                       # -> True
loop.cancel(0)                       # -> False (already cancelled)
loop.run_until(10)                   # nothing runs
```

## Constraints

- `first_due >=` the current time. `1 <= period <= 10^4`.
- The `t` values passed to `run_until` never decrease, and `t >=` the current time.
- Up to 2000 events and about 8·10^4 callback runs per test. If you scan every event to find the next one,
  each run costs O(n) and the large tests are too slow.

## How the judge tests this

The judge registers its own callbacks. Each callback records `[now, name]` when it runs. Some callbacks repeat
a fixed number of times, some repeat forever, and some register or cancel events when they run. For each
`run_until` call the expected output is the list of runs during that call, in order. `register` must return
the right id and `cancel` the right `bool`. `python3 test.py --part 1` runs only the Part 1 tests.

## Clarify first (say these out loud)

- Is the clock simulated or real? Is time an integer?
- What order do events run in when they are due at the same time?
- Does a repeat run at `T + period` (fixed rate) or at `finish time + period` (fixed delay)? With a simulated
  clock these are the same. With a real clock they are different, so say which one you chose.
- What happens if a callback registers or cancels an event while it runs?
- What if a callback raises an exception? (A good answer: log it, drop that event, keep the loop running.)

## Follow-ups to answer aloud

1. **Real clock.** How does `run_forever()` sleep until the next due time? How does it wake up early when
   another thread registers an event that is due sooner? (One answer: a `threading.Condition`;
   `wait(timeout=next_due - now)`; `register` calls `notify()`.)
2. **Overrun.** A callback takes longer than its period. Do you skip the missed runs, run them back to back,
   or schedule the next run from the finish time? What would a profiler user expect?
3. **Thread pool.** Callbacks run on worker threads. What data needs a lock? How do you stop one event from
   running on two threads at the same time?
4. **Complexity.** With a heap: `register` is O(log n), each run is O(log n), and `cancel` is O(1) with lazy
   deletion. What does lazy deletion cost in memory, and when would you rebuild the heap?

`_reference/realtime_event_loop.py` has a real-clock version with a worker pool (spoiler).
