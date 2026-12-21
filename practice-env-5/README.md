# practice-env-5 · Custom practice environment (Python)

A custom practice environment for a live screen with two 45-minute rounds and no break:

1. **Systems coding**: threads, locks, condition variables, semaphores, barriers. Runnable code is expected.
2. **Algorithms**: one medium problem on graphs, grids, hashing or intervals. You write your own tests.

Eighteen problems, a checker that finds deadlocks with timeouts, reference solutions, a mock timer, and a
sheet of spoken questions.

## What the reports say

From first-hand reports on interview-report sites (2025 to late 2026). Most reports are for full-time
screens; the intern screen has the same two rounds.

- A report from a full-time new-grad screen for the same organization gives **point clusters in 3D** (13)
  for the algorithms round. A second report gives the same problem with the follow-up "many points, far
  apart". This is the best single lead. The systems question of that screen is not public.
- The systems problem with the most reports is the **periodic job scheduler** ("run a function at a given
  rate in the background, and let me stop it"), described as one worker thread that runs the jobs while
  other threads schedule and cancel. Do both designs: 16 (one worker, heap and timed wait) and 03 (one
  thread per job).
- The systems round starts from an empty editor: no template and no function header. You choose the API,
  you write your own tests, and the code must run. The interviewer wants the structure to be right (the
  threads, the lock, what wakes a thread up) more than every detail.
- Spoken questions on threads, locks and memory come after the code. Some rounds start with a few minutes
  on your experience: have a two-minute summary of one project ready.
- Other systems problems in the reports: a player for an API that is not thread-safe (02, intern screens),
  a cache with one computation per key (11), a task store with workers (04, 17), a versioned store (12),
  a circular buffer (18).
- Other algorithm problems in the reports: grid reveal in two parts (06), a weighted random picker with add
  and remove (09), task order with a thread follow-up (07, 04), a mirror line (08), interval gaps (10), and
  one hard grid search (14).
- Results come fast and the bar is high. One candidate found a stricter requirement near the end of the
  systems round and failed because of it. Ask the "Clarify first" questions before you type.

## Plan for two days

| Block | Do | Time |
|-------|----|------|
| Day 1, 1 | Read "Threads in Python" below. Type each line in a REPL. Then **01** | 45 min |
| Day 1, 2 | **16** Periodic jobs on one worker thread | 45 min |
| Day 1, 3 | **13** Point clusters: simple version, then the fast version | 40 min |
| Day 1, 4 | **03** Periodic job scheduler (one thread per job), then **02** Frame player | 90 min |
| Day 1, 5 | **06** Grid reveal, **07** Task order, **09** Weighted picker | 75 min |
| Day 1, 6 | [Spoken questions](concurrency-questions.md), aloud | 30 min |
| Day 2, 1 | **16** again in a blank file, with your own API and your own tests, in 30 minutes | 30 min |
| Day 2, 2 | **11** Cache, **17** Thread pool, **04** Parallel task graph | 110 min |
| Day 2, 3 | **13** again from memory, then **08** and **10** | 60 min |
| Day 2, 4 | Mock with no break: `python3 mock.py 18 14` (two problems you have not seen) | 90 min |
| Day 2, 5 | **05**, **12**, **15**, and the spoken questions one more time | 90 min |

If time is short: 01, 16, 13, 03, 02, 06, 07.

## Problems

Systems round:

| # | Problem | Signature | Focus |
|---|---------|-----------|-------|
| 01 | [Bounded Blocking Queue](01-bounded-queue/README.md) | `BoundedQueue.put / get / close` | Condition, `while` + `wait`, shutdown |
| 02 | [Frame Player](02-frame-player/README.md) | `play(player, fps, buffer_size, exclusive)` | Producer and consumer, deadlines, unsafe API |
| 03 | [Periodic Job Scheduler](03-periodic-scheduler/README.md) | `JobScheduler.schedule / deschedule / shutdown` | One thread per job, cancel, no drift |
| 16 | [Periodic Jobs on One Worker Thread](16-single-worker-scheduler/README.md) | `TimerScheduler.schedule / cancel / close` | Heap of deadlines, timed wait, wake-up |
| 04 | [Parallel Task Graph](04-parallel-task-graph/README.md) | `run_all(tasks, deps, num_workers)` | Worker pool, topological order |
| 17 | [Thread Pool With Futures](17-thread-pool/README.md) | `ThreadPool.submit / shutdown`, `Future.result` | Task queue, results, shutdown |
| 11 | [Cache With One Computation per Key](11-single-flight-cache/README.md) | `Cache.get` | Wait for a result in progress, failure |
| 18 | [Ring Buffer That Keeps the Newest Items](18-ring-buffer/README.md) | `RingBuffer.push / pop / snapshot` | Fixed memory, index arithmetic |
| 05 | [Semaphore and Barrier](05-semaphore-barrier/README.md) | `Semaphore.acquire / release`, `Barrier.wait` | Primitives from a Condition |
| 12 | [Versioned Key-Value Store](12-versioned-store/README.md) | `VersionedStore.put / get / put_if` | Binary search, atomic check-and-write |

Algorithms round:

| # | Problem | Signature | Focus |
|---|---------|-----------|-------|
| 13 | [Point Clusters](13-point-clusters/README.md) | `clusters(points, d)` | Union-find, grid of cells |
| 06 | [Grid Reveal](06-grid-reveal/README.md) | `reveal_all(board)`, `reveal(board, click)` | Breadth-first search on a grid |
| 07 | [Task Order](07-task-order/README.md) | `find_order(n, prerequisites)` | Topological sort |
| 09 | [Weighted Picker](09-weighted-picker/README.md) | `WeightedPicker.add / remove / pick` | Random pick, prefix sums |
| 08 | [Mirror Line](08-mirror-line/README.md) | `is_reflected(points)` | Hashing, geometry |
| 10 | [Free Intervals](10-free-intervals/README.md) | `free_intervals(busy, start, end)` | Sort and sweep |
| 14 | [Shortest Grid Path With Removals](14-grid-path-with-removals/README.md) | `shortest_path(grid, k)` | Search with extra state (hard) |
| 15 | [Frequency Tracker](15-frequency-tracker/README.md) | `FrequencyTracker.add / delete_one / has_frequency` | Two hash maps |

Also practise three standard problems that were reported and that are in your older solutions at the top
of this repo: the largest area between two lines (two pointers), the intersections of two sorted interval
lists, and the merge of k sorted lists (a heap).

## Workflow

```bash
cd practice-env-5/02-frame-player
python3 solution.py          # your own checks, under if __name__ == "__main__"
python3 ../check.py 2        # the checker for this problem
```

- From `practice-env-5/`: `python3 check.py` prints a scoreboard. `python3 check.py 2 --ref` runs the
  reference.
- Verdicts: `PASS`, `FAIL` (with the reason), `ERROR`, `TIMEOUT` (deadlock, or a thread that nobody woke up),
  `RULE BROKEN` (01 and 05: a forbidden library class), `NOT IMPLEMENTED`.
- The thread tests use real time. Close heavy programs before you run them. If a timing test fails one time
  in ten, read the message: a few milliseconds late is machine noise, 30 ms late is your code.
- `python3 mock.py 3` is a 45-minute round. `python3 mock.py 2 6` is two rounds with no break.
- `_reference/ref_NN.py` has the solutions with comments. Spoilers.

## Threads in Python

The left column is the POSIX name. If you know the left column, you know the theory. Learn the right column.

| POSIX threads | Python `threading` |
|---------------|--------------------|
| `pthread_create` | `t = threading.Thread(target=fn, args=(a, b)); t.start()` |
| `pthread_join` | `t.join()` |
| `pthread_mutex_t`, lock, unlock | `lock = threading.Lock()`, then `with lock:` |
| recursive mutex | `threading.RLock()` |
| `pthread_cond_t` + its mutex | `cv = threading.Condition()` (it makes its own lock), then `with cv:` |
| `pthread_cond_wait` | `cv.wait()` or `cv.wait(timeout=seconds)`. Call it only inside `with cv:` |
| `pthread_cond_signal`, `broadcast` | `cv.notify()`, `cv.notify_all()`. Also only inside `with cv:` |
| `sem_t`, `sem_wait`, `sem_post` | `s = threading.Semaphore(n)`, `s.acquire()`, `s.release()`, or `with s:` |
| `pthread_barrier_wait` | `b = threading.Barrier(n)`, `b.wait()` |
| a stop flag + a sleep you can interrupt | `stop = threading.Event()`, `stop.set()`, `stop.wait(timeout)` returns `True` if set |
| a thread-safe queue (you wrote it by hand) | `queue.Queue(maxsize)`, `put`, `get`. Know it; ask before you use it |
| a thread pool | `concurrent.futures.ThreadPoolExecutor(max_workers=n)`, `submit(fn, x).result()` |

The pattern that is in every problem:

```python
import threading, time
from collections import deque

cv = threading.Condition()
items = deque()
done = False

def consumer():
    while True:
        with cv:
            while not items and not done:     # while, not if: check again after each wake-up
                cv.wait()
            if not items:                      # done, and nothing left
                return
            x = items.popleft()
        handle(x)                              # slow work is outside the lock

def producer(x):
    with cv:
        items.append(x)
        cv.notify()                            # notify_all() if different kinds of waiters share cv

# A fixed rate with no drift: absolute deadlines on the monotonic clock.
period = 1 / 25
due = time.monotonic()
while running:
    time.sleep(max(0, due - time.monotonic()))
    tick()
    due += period                              # not: time.sleep(period)
```

Facts to say aloud when they are relevant:

- Python has a global interpreter lock: one thread runs Python code at a time. You still need locks, because
  a thread switch can come between any two operations (`count += 1` is a read, an add and a write).
  `time.sleep`, file and network calls release the lock, so I/O threads do run at the same time.
- `nonlocal x` is necessary to assign to an outer variable from a nested function.
- A `daemon=True` thread does not keep the process alive. A clean design still joins its threads.
- `cv.wait_for(lambda: predicate, timeout)` is the `while` loop in one call.
- `threading.Lock` has no owner: any thread can release it. `with lock:` is the safe form.

## The 45 minutes of the systems round

| Minutes | Do |
|---------|----|
| 0-7 | Say the problem again. Ask every question in "Clarify first". Write the answers as comments. Propose the API (names, arguments, what each call returns) and get a yes. |
| 7-10 | Before any code, say: the threads, the shared state, the lock for each piece of state, what each thread waits for, who wakes it up, how everything stops. |
| 10-33 | Write it. Simple and correct first: one lock, one condition, `notify_all`. |
| 33-40 | Run it with a small fake workload that you write. Then the hard cases: empty input, shutdown while a thread is blocked, a slow callback. |
| 40-45 | Limits of the design (what if a call takes longer than the period?) and one improvement. |

Mistakes that the checker is built to find:

1. `if` around `wait()` in place of `while`.
2. A lock held during slow work (`read`, a task, the user's callback). The program is then serial, or it
   deadlocks when the callback calls back into your class.
3. Waiting for space in the buffer while you hold the lock that the other thread needs.
4. `sleep(period)` in a loop. The time of the work adds up and the rate drifts.
5. No end signal. "The queue is empty" does not mean "the producer has finished".
6. A blocked thread that nobody wakes up at shutdown.
7. A barrier or a queue that works one time but not the second time.

## The 45 minutes of the algorithms round

| Minutes | Do |
|---------|----|
| 0-5 | Say the problem again. Ask about input size, duplicates, empty input, ties. One example by hand. |
| 5-28 | State the approach and its complexity before you type. Then write it. |
| 28-40 | There are no hidden tests: write 4 or 5 cases (the example, empty, one element, a boundary, a large case) and run them. |
| 40-45 | Complexity. The follow-up. |

Graph and grid checklist: mark a cell when you add it to the queue (not when you remove it), use a queue or
a stack (not recursion) for large inputs, check the bounds before the cell value, and count the tasks you
output to find a cycle.
