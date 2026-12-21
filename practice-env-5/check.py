"""
Checker for practice-env-5.

  python3 check.py            # scoreboard for all problems
  python3 check.py 2          # one problem, every test listed
  python3 check.py 2 --ref    # run the tests against the reference solution

A test that does not finish in time is reported as TIMEOUT. For the thread problems this usually means a
deadlock or a thread that was never woken up.
"""
import importlib.util
import os
import random
import subprocess
import sys
import threading
import time
import traceback

ROOT = os.path.dirname(os.path.abspath(__file__))
FOLDERS = {
    1: "01-bounded-queue", 2: "02-frame-player", 3: "03-periodic-scheduler", 4: "04-parallel-task-graph",
    5: "05-semaphore-barrier", 6: "06-grid-reveal", 7: "07-task-order", 8: "08-mirror-line",
    9: "09-weighted-picker", 10: "10-free-intervals", 11: "11-single-flight-cache", 12: "12-versioned-store",
    13: "13-point-clusters", 14: "14-grid-path-with-removals", 15: "15-frequency-tracker",
    16: "16-single-worker-scheduler", 17: "17-thread-pool", 18: "18-ring-buffer",
}
now = time.monotonic


class RuleBroken(Exception):
    pass


def need(cond, msg):
    if not cond:
        raise AssertionError(msg)


def load(num, use_ref):
    path = (os.path.join(ROOT, "_reference", f"ref_{num:02d}.py") if use_ref
            else os.path.join(ROOT, FOLDERS[num], "solution.py"))
    spec = importlib.util.spec_from_file_location(f"sol_{num}_{use_ref}", path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    mod.__source__ = open(path).read()
    return mod


def spawn(fn, *args):
    t = threading.Thread(target=fn, args=args, daemon=True)
    t.start()
    return t


def done_within(t, seconds):
    t.join(seconds)
    return not t.is_alive()


def threads_back_to(baseline, seconds=1.0):
    end = now() + seconds
    while now() < end:
        if threading.active_count() <= baseline:
            return True
        time.sleep(0.01)
    return threading.active_count() <= baseline


def forbid(mod, words, why):
    for w in words:
        if w in mod.__source__:
            raise RuleBroken(f"solution.py uses '{w}'. {why}")


# ---------------------------------------------------------------- 01 bounded queue
def t01_rules(m):
    forbid(m, ["import queue", "from queue", "SimpleQueue"], "Build the queue from Lock/Condition.")


def t01_fifo(m):
    q = m.BoundedQueue(3)
    for x in "abc":
        need(q.put(x) is True, "put must return True on an open queue")
    need([q.get(), q.get(), q.get()] == ["a", "b", "c"], "items must come out in FIFO order")


def t01_put_blocks(m):
    q = m.BoundedQueue(2)
    q.put(1), q.put(2)
    t = spawn(q.put, 3)
    need(not done_within(t, 0.15), "put on a full queue must block")
    need(q.get() == 1, "wrong item")
    need(done_within(t, 1), "blocked put must continue after a get")
    need([q.get(), q.get()] == [2, 3], "wrong order after a blocked put")


def t01_get_blocks(m):
    q = m.BoundedQueue(2)
    out = []
    t = spawn(lambda: out.append(q.get()))
    need(not done_within(t, 0.15), "get on an empty queue must block")
    q.put("x")
    need(done_within(t, 1) and out == ["x"], "blocked get must return the new item")


def t01_close(m):
    q = m.BoundedQueue(1)
    q.put("a")
    res = []
    putters = [spawn(lambda: res.append(("put", q.put("b")))) for _ in range(2)]
    time.sleep(0.1)
    q.close()
    need(all(done_within(t, 1) for t in putters), "close must wake up blocked putters")
    need(res == [("put", False)] * 2, "a put that was blocked at close must return False")
    need(q.put("c") is False, "put after close must return False")
    need(q.get() == "a", "items put before close must still come out")
    need(q.get() is None, "get on a closed, empty queue must return None")
    q2 = m.BoundedQueue(1)
    getters = [spawn(lambda: res.append(("get", q2.get()))) for _ in range(3)]
    time.sleep(0.1)
    q2.close()
    need(all(done_within(t, 1) for t in getters), "close must wake up every blocked getter")
    need(res[2:] == [("get", None)] * 3, "a get that was blocked at close must return None")


def t01_stolen_item(m):
    # A getter is woken up, but another thread takes the item first. The getter must wait again.
    for _ in range(150):
        q = m.BoundedQueue(2)
        out = []
        waiter = spawn(lambda: out.append(q.get()))
        time.sleep(0.002)

        def put_then_get():
            q.put("x")
            out.append(q.get())

        thief = spawn(put_then_get)
        time.sleep(0.01)
        need(out == ["x"], f"one item, two getters: results so far must be ['x'], got {out}. "
                           "Use 'while', not 'if', around wait().")
        q.put("y")
        need(done_within(waiter, 1) and done_within(thief, 1), "the second getter was not woken up")
        need(sorted(out) == ["x", "y"], f"expected x and y, got {out}")


def t01_stress(m):
    q = m.BoundedQueue(4)
    got = [[] for _ in range(4)]

    def produce(p):
        for i in range(1500):
            q.put((p, i))

    def consume(c):
        while (item := q.get()) is not None:
            got[c].append(item)

    prods = [spawn(produce, p) for p in range(4)]
    cons = [spawn(consume, c) for c in range(4)]
    need(all(done_within(t, 8) for t in prods), "producers did not finish")
    q.close()
    need(all(done_within(t, 3) for t in cons), "consumers did not stop after close")
    flat = [x for g in got for x in g]
    need(len(flat) == 6000, f"expected 6000 items, got {len(flat)}")
    need(len(set(flat)) == 6000, "an item was delivered two times")
    for g in got:                       # one consumer sees each producer's items in increasing order
        last = {}
        for p, i in g:
            need(last.get(p, -1) < i, "FIFO order was broken")
            last[p] = i


# ---------------------------------------------------------------- 02 frame player
class FakePlayer:
    """Not thread-safe on purpose. It records every unsafe call instead of crashing."""

    def __init__(self, read_times, render_time=0.003, exclusive=True):
        self.read_times, self.render_time, self.exclusive = read_times, render_time, exclusive
        self.n = len(read_times)
        self._g = threading.Lock()
        self._next = self._reading = self._rendering = self._reads_done = 0
        self.errors, self.starts, self.rendered, self.max_lead = [], [], [], 0

    def read(self):
        with self._g:
            if self._reading:
                self.errors.append("two read() calls overlapped")
            if self.exclusive and self._rendering:
                self.errors.append("read() started while render() was running")
            i = self._next
            self._next += 1
            if i > self.n:
                self.errors.append("read() was called again after it returned None")
            self._reading += 1
        time.sleep(self.read_times[i] if i < self.n else 0.001)
        with self._g:
            self._reading -= 1
            if i < self.n:
                self._reads_done += 1
                self.max_lead = max(self.max_lead, self._reads_done - len(self.starts))
        return ("frame", i) if i < self.n else None

    def render(self, frame):
        with self._g:
            self.starts.append(now())
            if self._rendering:
                self.errors.append("two render() calls overlapped")
            if self.exclusive and self._reading:
                self.errors.append("render() started while read() was running")
            self._rendering += 1
            self.rendered.append(frame)
        time.sleep(self.render_time)
        with self._g:
            self._rendering -= 1


def check_playback(p, fps, buffer_size=None):
    need(not p.errors, "unsafe call: " + p.errors[0] if p.errors else "")
    need(p.rendered == [("frame", i) for i in range(p.n)],
         f"frames lost, repeated or out of order: rendered {len(p.rendered)} of {p.n}")
    period = 1.0 / fps
    for i, s in enumerate(p.starts):
        off = (s - p.starts[0] - i * period) * 1000
        need(off >= -3, f"frame {i} started {-off:.0f} ms early (schedule: first render + i * {period * 1000:.0f} ms)")
        need(off <= 25, f"frame {i} started {off:.0f} ms late (schedule: first render + i * {period * 1000:.0f} ms)")
    if buffer_size is not None:
        need(p.max_lead <= buffer_size + 2,
             f"{p.max_lead} frames were read ahead of the display; buffer_size is {buffer_size}")


def t02_basic(m):
    base = threading.active_count()
    p = FakePlayer([0.006] * 30)
    m.play(p, fps=25, buffer_size=8, exclusive=True)
    check_playback(p, 25)
    need(threads_back_to(base), "play() returned but a thread it started is still alive")


def t02_edges(m):
    p = FakePlayer([])
    m.play(p, fps=25, buffer_size=8, exclusive=True)
    need(p.rendered == [] and not p.errors, "empty video: nothing to render, one read() only")
    p = FakePlayer([0.005])
    m.play(p, fps=25, buffer_size=8, exclusive=True)
    check_playback(p, 25)


def t02_bounded(m):
    p = FakePlayer([0.002] * 30)
    m.play(p, fps=25, buffer_size=4, exclusive=True)
    check_playback(p, 25, buffer_size=4)


def t02_other_fps(m):
    p = FakePlayer([0.004] * 30)
    m.play(p, fps=50, buffer_size=8, exclusive=True)
    check_playback(p, 50)


def t02_slow_reads(m):
    times = [0.006] * 40
    for i in (12, 20, 29):
        times[i] = 0.07                # longer than one frame period
    p = FakePlayer(times, exclusive=False)
    m.play(p, fps=25, buffer_size=8, exclusive=False)
    check_playback(p, 25, buffer_size=8)


# ---------------------------------------------------------------- 03 periodic scheduler
def with_scheduler(fn):
    def test(m):
        s = m.JobScheduler()
        try:
            fn(m, s)
        finally:
            try:
                s.shutdown()
            except Exception:
                pass
    return test


@with_scheduler
def t03_rate(m, s):
    calls = []
    t0 = now()
    s.schedule(lambda: calls.append(now()), 50)
    need(now() - t0 < 0.01, "schedule must return immediately")
    time.sleep(0.5)
    n = len(calls)
    need(21 <= n <= 26, f"50 Hz for 0.5 s: expected about 25 calls, got {n}")
    for k, c in enumerate(calls):
        off = (c - t0 - (k + 1) * 0.02) * 1000
        need(-3 <= off <= 25, f"call {k} was {off:+.0f} ms from its time (schedule time + (k + 1) * period)")


@with_scheduler
def t03_two_jobs(m, s):
    a, b = [], []
    s.schedule(lambda: a.append(1), 100)
    s.schedule(lambda: b.append(1), 20)
    time.sleep(0.5)
    need(40 <= len(a) <= 51, f"100 Hz job: expected about 50 calls, got {len(a)}")
    need(8 <= len(b) <= 11, f"20 Hz job: expected about 10 calls, got {len(b)}")


@with_scheduler
def t03_deschedule(m, s):
    calls = []
    j = s.schedule(lambda: calls.append(1), 100)
    other = s.schedule(lambda: None, 10)
    need(j != other, "job ids must be different")
    time.sleep(0.1)
    need(s.deschedule(j) is True, "deschedule of an active job must return True")
    time.sleep(0.03)
    n = len(calls)
    need(n >= 5, "the job did not run before deschedule")
    time.sleep(0.15)
    need(len(calls) == n, "the job ran again after deschedule")
    need(s.deschedule(j) is False, "second deschedule must return False")
    need(s.deschedule(987654) is False, "deschedule of an unknown id must return False")


@with_scheduler
def t03_slow_job(m, s):
    fast = []
    s.schedule(lambda: time.sleep(0.25), 10)
    s.schedule(lambda: fast.append(1), 50)
    time.sleep(0.5)
    need(len(fast) >= 21, f"a slow job delayed another job: 50 Hz job ran {len(fast)} times in 0.5 s")


@with_scheduler
def t03_self_deschedule(m, s):
    calls, box = [], {}

    def fn():
        calls.append(1)
        if len(calls) == 3:
            box["result"] = s.deschedule(box["id"])

    box["id"] = s.schedule(fn, 50)
    time.sleep(0.3)
    need(box.get("result") is True, "a job must be able to deschedule itself (returns True, no deadlock)")
    need(len(calls) == 3, f"the job ran {len(calls)} times; it descheduled itself in run 3")


@with_scheduler
def t03_exception(m, s):
    calls, ok = [], []

    def bad():
        calls.append(1)
        raise RuntimeError("job failed (this error is part of the test)")

    s.schedule(bad, 50)
    s.schedule(lambda: ok.append(1), 50)
    time.sleep(0.25)
    need(len(calls) >= 8, "a job that raises must keep its schedule")
    need(len(ok) >= 8, "a job that raises must not stop other jobs")


def t03_shutdown(m):
    base = threading.active_count()
    s = m.JobScheduler()
    calls = []
    for hz in (30, 50, 80):
        s.schedule(lambda: calls.append(1), hz)
    time.sleep(0.1)
    t = spawn(s.shutdown)
    need(done_within(t, 1), "shutdown did not return")
    time.sleep(0.03)
    n = len(calls)
    time.sleep(0.15)
    need(len(calls) == n, "a job ran after shutdown")
    need(threads_back_to(base), "threads are still alive after shutdown")


# ---------------------------------------------------------------- 04 parallel task graph
class Tracker:
    def __init__(self, names, sleep=0.0):
        self.lock = threading.Lock()
        self.start, self.end, self.running, self.peak, self.runs = {}, {}, 0, 0, []
        self.tasks = {n: self._make(n, sleep) for n in names}

    def _make(self, name, sleep):
        def task():
            with self.lock:
                self.start[name] = now()
                self.running += 1
                self.peak = max(self.peak, self.running)
                self.runs.append(name)
            time.sleep(sleep)
            with self.lock:
                self.running -= 1
                self.end[name] = now()
        return task


def check_graph(tr, deps, order, workers):
    names = list(tr.tasks)
    need(sorted(tr.runs) == sorted(names), "each task must run exactly one time")
    need(sorted(order) == sorted(names), "the result must list each task one time")
    pos = {n: i for i, n in enumerate(order)}
    for n, before in deps.items():
        for d in before:
            need(tr.end[d] <= tr.start[n], f"'{n}' started before its dependency '{d}' finished")
            need(pos[d] < pos[n], f"result: '{d}' must come before '{n}'")
    need(tr.peak <= workers, f"{tr.peak} tasks ran at the same time with num_workers={workers}")


def t04_small(m):
    need(m.run_all({}, {}, 3) == [], "no tasks: return []")
    tr = Tracker("abc")
    deps = {"b": ["a"], "c": ["b"]}
    order = m.run_all(tr.tasks, deps, 3)
    need(order == ["a", "b", "c"], f"chain a -> b -> c: got {order}")
    tr = Tracker(["top", "left", "right", "bottom"], 0.02)
    deps = {"left": ["top"], "right": ["top"], "bottom": ["left", "right"]}
    check_graph(tr, deps, m.run_all(tr.tasks, deps, 2), 2)


def t04_cycle(m):
    tr = Tracker("abcd")
    try:
        m.run_all(tr.tasks, {"a": ["c"], "b": ["a"], "c": ["b"]}, 2)
    except ValueError:
        need(tr.runs == [], f"cycle: no task may run, but {tr.runs} ran")
        return
    raise AssertionError("a dependency cycle must raise ValueError")


def t04_parallel(m):
    base = threading.active_count()
    tr = Tracker("abcdefgh", 0.1)
    t0 = now()
    order = m.run_all(tr.tasks, {}, 4)
    took = now() - t0
    check_graph(tr, {}, order, 4)
    need(took < 0.33, f"8 tasks of 0.1 s on 4 workers took {took:.2f} s (serial is 0.8 s). "
                      "Do not hold a lock while a task runs.")
    need(tr.peak >= 3, "the workers did not run tasks at the same time")
    need(threads_back_to(base), "run_all returned but a worker thread is still alive")


def t04_one_worker(m):
    tr = Tracker("abcde", 0.01)
    deps = {"e": ["a", "b"], "d": ["e"], "c": ["d"]}
    check_graph(tr, deps, m.run_all(tr.tasks, deps, 1), 1)


def t04_random(m):
    rng = random.Random(4)
    for _ in range(6):
        names = [f"t{i}" for i in range(40)]
        deps = {names[i]: rng.sample(names[:i], min(i, rng.randint(0, 3))) for i in range(1, 40)}
        shuffled = names[:]
        rng.shuffle(shuffled)
        tr = Tracker(shuffled, 0.002)
        check_graph(tr, deps, m.run_all(tr.tasks, deps, 4), 4)


# ---------------------------------------------------------------- 05 semaphore and barrier
def t05_rules(m):
    forbid(m, ["Semaphore(", "Barrier(", "import queue", "from queue"],
           "Build both classes from Lock/Condition (rename a call if this is a false alarm).")


def t05_sem_blocks(m):
    s = m.Semaphore(2)
    s.acquire(), s.acquire()
    t = spawn(s.acquire)
    need(not done_within(t, 0.15), "acquire with no permits must block")
    s.release()
    need(done_within(t, 1), "release must wake up a blocked acquire")
    z = m.Semaphore(0)
    ts = [spawn(z.acquire) for _ in range(3)]
    for _ in range(3):
        z.release()
    need(all(done_within(t, 1) for t in ts), "three releases must let three waiters continue")


def t05_sem_limit(m):
    s = m.Semaphore(3)
    lock, state = threading.Lock(), {"in": 0, "peak": 0}

    def work():
        for _ in range(20):
            s.acquire()
            with lock:
                state["in"] += 1
                state["peak"] = max(state["peak"], state["in"])
            time.sleep(0.001)
            with lock:
                state["in"] -= 1
            s.release()

    ts = [spawn(work) for _ in range(10)]
    need(all(done_within(t, 8) for t in ts), "threads did not finish")
    need(state["peak"] <= 3, f"{state['peak']} threads held the semaphore; the limit is 3")
    need(state["peak"] >= 2, "the semaphore let only one thread in")


def t05_barrier(m):
    b = m.Barrier(3)
    ts = [spawn(b.wait) for _ in range(2)]
    need(not any(done_within(t, 0.1) for t in ts), "two of three threads arrived: they must wait")
    ts.append(spawn(b.wait))
    need(all(done_within(t, 1) for t in ts), "the third thread must release all three")


def t05_barrier_reuse(m):
    b = m.Barrier(3)
    for _ in range(5):                              # used again and again
        ts = [spawn(b.wait) for _ in range(3)]
        need(all(done_within(t, 1) for t in ts), "the barrier must work again after a release")
    ts = [spawn(b.wait) for _ in range(8)]          # 8 = two full groups + 2 that must stay blocked
    time.sleep(0.3)
    alive = sum(t.is_alive() for t in ts)
    need(alive == 2, f"8 threads, groups of 3: expected 2 still waiting, got {alive}")
    spawn(b.wait)
    need(all(done_within(t, 1) for t in ts), "the ninth thread must complete the last group")


# ---------------------------------------------------------------- 06-10 algorithms
def ref(num):
    return load(num, True)


def t06_examples(m):
    b = [list("EEEEE"), list("EEMEE"), list("EEEEE"), list("EEEEE")]
    want = [list("B1E1B"), list("B1M1B"), list("B111B"), list("BBBBB")]
    need(m.reveal(b, (3, 0)) == want, "README example 1")
    need(m.reveal([row[:] for row in want], (1, 2))[1][2] == "X", "a click on a mine must give 'X'")
    need(m.reveal([list("E")], (0, 0)) == [list("B")], "1 x 1 board")
    need(m.reveal([list("ME")], (0, 1)) == [list("M1")], "a numbered cell must not spread")


def t06_reveal_all(m):
    b = [list("EEEEE"), list("EEMEE"), list("EEEEE"), list("EEEEE")]
    keep = [row[:] for row in b]
    want = [list("B111B"), list("B1M1B"), list("B111B"), list("BBBBB")]
    need(m.reveal_all(b) == want, "Part 1 README board")
    need(b == keep, "Part 1 must return a new board and leave the input as it was")
    need(m.reveal_all([list("M")]) == [list("M")] and m.reveal_all([list("E")]) == [list("B")], "1 x 1 boards")
    rng, r = random.Random(61), ref(6)
    for _ in range(200):
        rows, cols = rng.randint(1, 7), rng.randint(1, 7)
        b = [[rng.choice("EEEM") for _ in range(cols)] for _ in range(rows)]
        need(m.reveal_all([row[:] for row in b]) == r.reveal_all(b), f"Part 1 board {[''.join(x) for x in b]}")


def t06_random(m):
    rng, r = random.Random(6), ref(6)
    for _ in range(300):
        rows, cols = rng.randint(1, 8), rng.randint(1, 8)
        b = [[rng.choice("EEEEM") for _ in range(cols)] for _ in range(rows)]
        click = (rng.randrange(rows), rng.randrange(cols))
        want = r.reveal([row[:] for row in b], click)
        got = m.reveal([row[:] for row in b], click)
        need(got == want, f"board {[''.join(x) for x in b]} click {click}: expected "
                          f"{[''.join(x) for x in want]}, got {[''.join(map(str, x)) for x in got or []]}")


def t06_big(m):
    b = [["E"] * 300 for _ in range(300)]
    out = m.reveal(b, (150, 150))                   # deep recursion fails here
    need(all(c == "B" for row in out for c in row), "300 x 300 empty board must be all 'B'")


def t07_all(m):
    need(m.find_order(0, []) == [], "n = 0")
    need(m.find_order(2, [[1, 0]]) == [0, 1], "README example 1")
    need(m.find_order(2, [[0, 1], [1, 0]]) == [], "a cycle must give []")
    need(m.find_order(1, [[0, 0]]) == [], "a task that needs itself is a cycle")
    rng, r = random.Random(7), ref(7)
    for _ in range(300):
        n = rng.randint(1, 12)
        pre = [[rng.randrange(n), rng.randrange(n)] for _ in range(rng.randint(0, 14))]
        got = m.find_order(n, [p[:] for p in pre])
        if not r.find_order(n, pre):
            need(got == [], f"n={n} {pre}: there is a cycle, expected []")
            continue
        need(sorted(got) == list(range(n)), f"n={n} {pre}: {got} is not a list of all tasks")
        pos = {t: i for i, t in enumerate(got)}
        need(all(pos[b] < pos[a] for a, b in pre), f"n={n} {pre}: {got} breaks a prerequisite")
    n = 50000
    got = m.find_order(n, [[i + 1, i] for i in range(n - 1)])
    need(got == list(range(n)), "chain of 50000 tasks")


def t08_all(m):
    need(m.is_reflected([[1, 1], [-1, 1]]) is True, "README example 1")
    need(m.is_reflected([[1, 1], [-1, -1]]) is False, "README example 2")
    need(m.is_reflected([[0, 0], [1, 0]]) is True, "the line can be at x = 0.5")
    need(m.is_reflected([[1, 1], [1, 1], [3, 1]]) is True, "duplicate points count as one point")
    need(m.is_reflected([[5, 2]]) is True, "one point")
    need(m.is_reflected([[0, 0], [1, 0], [3, 0]]) is False, "three points, no line")
    rng, r = random.Random(8), ref(8)
    for _ in range(500):
        pts = [[rng.randint(-4, 4), rng.randint(0, 2)] for _ in range(rng.randint(1, 7))]
        if rng.random() < 0.5:
            line2 = rng.randint(-6, 6)              # two times the x of the line
            pts += [[line2 - x, y] for x, y in pts]
            rng.shuffle(pts)
        need(m.is_reflected([p[:] for p in pts]) is r.is_reflected(pts), f"points {pts}")


def t09_all(m):
    p = m.WeightedPicker()
    need(p.pick() is None, "empty picker: pick() returns None")
    need(p.remove("a") is False, "remove of an unknown item returns False")
    p.add("a", 5)
    need(all(p.pick() == "a" for _ in range(50)), "one item: always that item")

    def shares(n=40000):
        count = {}
        for _ in range(n):
            x = p.pick()
            count[x] = count.get(x, 0) + 1
        return {k: v / n for k, v in count.items()}

    def close(got, want):
        need(set(got) == set(want), f"picked items {sorted(got)}, expected {sorted(want)}")
        for k in want:
            need(abs(got[k] - want[k]) < 0.02, f"'{k}' was picked {got[k]:.3f} of the time, expected {want[k]:.3f}")

    p.add("a", 1), p.add("b", 2), p.add("c", 7)
    close(shares(), {"a": 0.1, "b": 0.2, "c": 0.7})
    need(p.remove("c") is True, "remove of a known item returns True")
    close(shares(), {"a": 1 / 3, "b": 2 / 3})
    p.add("a", 6)                                   # replaces the weight of 'a'
    close(shares(), {"a": 0.75, "b": 0.25})
    p.remove("a"), p.remove("b")
    need(p.pick() is None, "all items removed: pick() returns None")


def t10_all(m):
    need(m.free_intervals([[2, 4], [6, 8]], 0, 10) == [[0, 2], [4, 6], [8, 10]], "README example 1")
    need(m.free_intervals([], 3, 7) == [[3, 7]], "no busy intervals")
    need(m.free_intervals([[0, 10]], 2, 5) == [], "fully covered")
    need(m.free_intervals([[5, 9], [1, 3], [2, 6]], 0, 9) == [[0, 1]], "unsorted, overlapping input")
    need(m.free_intervals([[1, 2], [2, 3]], 1, 4) == [[3, 4]], "touching intervals leave no gap")
    rng = random.Random(10)
    for _ in range(500):
        start = rng.randint(-5, 5)
        end = start + rng.randint(1, 20)
        busy = []
        for _ in range(rng.randint(0, 6)):
            s = rng.randint(-10, 28)
            busy.append([s, s + rng.randint(1, 6)])
        free = [not any(s <= x < e for s, e in busy) for x in range(start, end)]   # unit cells
        want, x = [], start
        while x < end:
            if free[x - start]:
                y = x
                while y < end and free[y - start]:
                    y += 1
                want.append([x, y])
                x = y
            else:
                x += 1
        got = m.free_intervals([b[:] for b in busy], start, end)
        need([list(g) for g in got] == want, f"busy={busy} start={start} end={end}: expected {want}, got {got}")

# ---------------------------------------------------------------- 11 single-flight cache
class Slow:
    def __init__(self, seconds, fail_first=0):
        self.seconds, self.fail_first = seconds, fail_first
        self.lock, self.calls = threading.Lock(), []

    def __call__(self, key):
        with self.lock:
            self.calls.append(key)
            n = len(self.calls)
        time.sleep(self.seconds)
        if n <= self.fail_first:
            raise RuntimeError("compute failed (this error is part of the test)")
        return ("value", key)


def t11_basic(m):
    slow = Slow(0.01)
    c = m.Cache(slow)
    need(c.get("a") == ("value", "a"), "wrong value for a missing key")
    need(c.get("a") == ("value", "a") and slow.calls == ["a"], "the second get must come from the cache")
    c.get("b")
    need(slow.calls == ["a", "b"], "one compute per key")
    calls = []
    c = m.Cache(lambda k: calls.append(k) or (0 if k == "zero" else None))
    need(c.get("zero") == 0 and c.get("zero") == 0 and c.get("none") is None and c.get("none") is None,
         "0 and None are valid values")
    need(calls == ["zero", "none"], "0 and None must be cached too (test 'key in cache', not the value)")


def t11_single_flight(m):
    slow = Slow(0.15)
    c = m.Cache(slow)
    out = []
    t0 = now()
    ts = [spawn(lambda: out.append(c.get("k"))) for _ in range(8)]
    need(all(done_within(t, 2) for t in ts), "threads that wait for the same key did not finish")
    need(slow.calls == ["k"], f"8 threads asked for one key: compute ran {len(slow.calls)} times, expected 1")
    need(out == [("value", "k")] * 8, "every thread must get the computed value")
    need(now() - t0 < 0.4, "the waiting threads must continue when the value is ready")


def t11_keys_in_parallel(m):
    slow = Slow(0.2)
    c = m.Cache(slow)
    c.get("warm")
    t0 = now()
    ts = [spawn(c.get, k) for k in "abcd"]
    time.sleep(0.05)
    t1 = now()
    need(c.get("warm") == ("value", "warm") and now() - t1 < 0.05,
         "a get for a cached key waited for the computation of another key")
    need(all(done_within(t, 2) for t in ts), "threads did not finish")
    took = now() - t0
    need(took < 0.45, f"4 different keys of 0.2 s each took {took:.2f} s. Do not hold the lock during compute.")


def t11_failure(m):
    slow = Slow(0.1, fail_first=1)
    c = m.Cache(slow)
    res = []

    def get():
        try:
            res.append(c.get("k"))
        except RuntimeError:
            res.append("raised")

    first = spawn(get)
    time.sleep(0.03)
    others = [spawn(get) for _ in range(3)]
    need(all(done_within(t, 3) for t in [first] + others), "a thread is still blocked after compute raised")
    need(res.count("raised") == 1, f"only the thread that ran compute gets the exception; results: {res}")
    need(res.count(("value", "k")) == 3, f"the waiting threads must try again and get the value; results: {res}")
    need(len(slow.calls) == 2, f"compute must run 2 times (1 failure, 1 success), ran {len(slow.calls)}")


# ---------------------------------------------------------------- 12 versioned store
def t12_part1(m):
    s = m.VersionedStore()
    need(s.get("a") is None and s.latest_version("a") == 0, "an unknown key: get is None, latest_version is 0")
    need([s.put("a", "x"), s.put("b", "y"), s.put("a", "z")] == [1, 2, 3], "versions must be 1, 2, 3")
    need(s.get("a") == "z" and s.get("b") == "y", "get with no version returns the newest value")
    need([s.get("a", v) for v in (0, 1, 2, 3, 99)] == [None, "x", "x", "z", "z"], "get('a', version)")
    need([s.get("b", v) for v in (1, 2, 3)] == [None, "y", "y"], "get('b', version)")
    need(s.latest_version("a") == 3 and s.latest_version("b") == 2, "latest_version")
    rng = random.Random(12)
    s, log = m.VersionedStore(), []
    for i in range(2000):
        key = rng.choice("pqrs")
        need(s.put(key, i) == i + 1, "each put must return the next version")
        log.append(key)
    for _ in range(2000):
        key, v = rng.choice("pqrs"), rng.randint(0, 2100)
        want = next((i for i in range(min(v, 2000) - 1, -1, -1) if log[i] == key), None)
        need(s.get(key, v) == want, f"get({key!r}, {v}): expected {want}")


def t12_put_if(m):
    s = m.VersionedStore()
    need(s.put_if("a", 1, 5) is None and s.get("a") is None, "wrong expected version: no write")
    need(s.put_if("a", 1, 0) == 1, "expected version 0 writes a new key")
    need(s.put_if("a", 2, 0) is None, "the key now has version 1, so expected version 0 must fail")
    s.put("b", "other")
    need(s.put_if("a", 2, 1) == 3 and s.get("a") == 2, "a write to another key does not change the version of 'a'")
    need(s.latest_version("a") == 3 and s.get("a", 2) == 1, "history after put_if")


def t12_threads(m):
    import sys
    old = sys.getswitchinterval()
    sys.setswitchinterval(1e-6)                     # switch threads very often to make races show
    try:
        s = m.VersionedStore()
        got = [[] for _ in range(8)]

        def writer(w):
            for i in range(400):
                got[w].append(s.put(f"k{i % 5}", (w, i)))

        ts = [spawn(writer, w) for w in range(8)]
        need(all(done_within(t, 10) for t in ts), "writers did not finish")
        flat = sorted(v for g in got for v in g)
        need(flat == list(range(1, 3201)), "8 threads, 3200 puts: the versions must be exactly 1 to 3200")

        s = m.VersionedStore()
        s.put("n", 0)

        def increment():
            for _ in range(150):
                while True:                         # read, change, write; try again if another thread won
                    v = s.latest_version("n")
                    value = s.get("n", v)
                    if s.put_if("n", value + 1, v) is not None:
                        break

        ts = [spawn(increment) for _ in range(8)]
        need(all(done_within(t, 15) for t in ts), "increment threads did not finish")
        need(s.get("n") == 1200, f"8 threads x 150 increments with put_if: expected 1200, got {s.get('n')} "
                                 "(the check and the write in put_if must be one atomic step)")
    finally:
        sys.setswitchinterval(old)


# ---------------------------------------------------------------- 13-15 algorithms
def norm(groups):
    return sorted(sorted(g) for g in groups)


def t13_examples(m):
    need(m.clusters([], 3) == [], "no points")
    need(norm(m.clusters([(0, 0, 0), (2, 0, 0), (4, 0, 0), (7, 0, 0)], 3)) == [[0, 1, 2], [3]], "README example 1")
    need(norm(m.clusters([(0, 0, 0), (3, 4, 0)], 5)) == [[0], [1]], "distance exactly d is not linked")
    need(norm(m.clusters([(0, 0, 0), (3, 4, 0)], 6)) == [[0, 1]], "distance less than d is linked")
    need(norm(m.clusters([(0, 0, 0), (0, 0, 2)], 3)) == [[0, 1]], "use all three coordinates")
    need(norm(m.clusters([(-1, -1, -1), (0, 0, 0)], 2)) == [[0, 1]], "negative coordinates")
    need(norm(m.clusters([(5, 5, 5)] * 3, 1)) == [[0, 1, 2]], "duplicate points are separate points, always linked")


def brute_clusters(points, d):
    n, seen, out = len(points), set(), []
    for i in range(n):
        if i in seen:
            continue
        seen.add(i)
        stack, group = [i], []
        while stack:
            a = stack.pop()
            group.append(a)
            for b in range(n):
                if b not in seen and sum((p - q) ** 2 for p, q in zip(points[a], points[b])) < d * d:
                    seen.add(b)
                    stack.append(b)
        out.append(group)
    return out


def t13_random(m):
    rng = random.Random(13)
    for _ in range(200):
        d = rng.randint(1, 5)
        pts = [tuple(rng.randint(-6, 6) for _ in range(3)) for _ in range(rng.randint(1, 25))]
        want = norm(brute_clusters(pts, d))
        got = m.clusters(list(pts), d)
        need(sorted(i for g in got for i in g) == list(range(len(pts))),
             f"points={pts} d={d}: each index must be in exactly one cluster")
        need(norm(got) == want, f"points={pts} d={d}: expected {want}, got {norm(got)}")


def t13_large(m):
    rng = random.Random(131)
    pts = [tuple(rng.randint(0, 300) for _ in range(3)) for _ in range(20000)]
    need(norm(m.clusters(pts, 6)) == norm(ref(13).clusters(pts, 6)), "wrong answer on 20,000 points")


def t14_all(m):
    g = [[0, 0, 0], [1, 1, 0], [0, 0, 0], [0, 1, 1], [0, 0, 0]]
    need(m.shortest_path(g, 1) == 6, "README example 1")
    need(m.shortest_path([[0, 1, 1], [1, 1, 1], [1, 0, 0]], 1) == -1, "README example 2")
    need(m.shortest_path([[0]], 0) == 0, "1 x 1 grid")
    need(m.shortest_path(g, 0) == 10, "k = 0: the long way round")
    rng, r = random.Random(14), ref(14)
    for _ in range(400):
        rows, cols = rng.randint(1, 7), rng.randint(1, 7)
        grid = [[int(rng.random() < 0.4) for _ in range(cols)] for _ in range(rows)]
        grid[0][0] = grid[-1][-1] = 0
        k = rng.randint(0, 5)
        want = r.shortest_path(grid, k)
        need(m.shortest_path([row[:] for row in grid], k) == want, f"grid={grid} k={k}: expected {want}")
    grid = [[int(rng.random() < 0.55) for _ in range(40)] for _ in range(40)]
    grid[0][0] = grid[-1][-1] = 0
    for k in (0, 3, 20, 1600):
        need(m.shortest_path(grid, k) == r.shortest_path(grid, k), f"40 x 40 grid, k={k}")


def t15_all(m):
    t = m.FrequencyTracker()
    need(t.has_frequency(1) is False, "empty tracker")
    t.add(3), t.add(3)
    need(t.has_frequency(2) is True and t.has_frequency(1) is False, "README example")
    t.delete_one(3)
    need(t.has_frequency(2) is False and t.has_frequency(1) is True, "README example after delete_one")
    t.delete_one(7)                                 # not present: nothing happens
    need(t.has_frequency(1) is True and t.has_frequency(0) is False, "delete_one of a missing number")
    rng = random.Random(15)
    t, count = m.FrequencyTracker(), {}
    for step in range(20000):
        op, x = rng.random(), rng.randint(1, 12)
        if op < 0.45:
            t.add(x)
            count[x] = count.get(x, 0) + 1
        elif op < 0.75:
            t.delete_one(x)
            if count.get(x):
                count[x] -= 1
        else:
            f = rng.randint(1, 8)
            want = any(c == f for c in count.values())
            need(bool(t.has_frequency(f)) is want, f"step {step}: has_frequency({f}) expected {want}")
    t = m.FrequencyTracker()
    t0 = now()
    for i in range(200000):
        t.add(i % 1000)
        t.has_frequency(i % 50)
    need(now() - t0 < 2, "200,000 operations took too long: each operation must be O(1)")

# ---------------------------------------------------------------- 16 single-worker scheduler
def with_timer(fn):
    def test(m):
        s = m.TimerScheduler()
        try:
            fn(m, s)
        finally:
            try:
                s.close()
            except Exception:
                pass
    return test


@with_timer
def t16_rate(m, s):
    calls = []
    t0 = now()
    s.schedule(lambda: calls.append(now()), 50)
    need(now() - t0 < 0.01, "schedule must return immediately")
    time.sleep(0.5)
    need(21 <= len(calls) <= 26, f"50 Hz for 0.5 s: expected about 25 calls, got {len(calls)}")
    for k, c in enumerate(calls):
        off = (c - t0 - (k + 1) * 0.02) * 1000
        need(-3 <= off <= 25, f"call {k} was {off:+.0f} ms from its time (schedule time + (k + 1) * period)")


def t16_one_worker(m):
    base = threading.active_count()
    s = m.TimerScheduler()
    try:
        counts = [0] * 50
        names = set()

        def make(i):
            def fn():
                counts[i] += 1
                names.add(threading.get_ident())
            return fn

        for i in range(50):
            s.schedule(make(i), 20)
        time.sleep(0.3)
        need(threading.active_count() <= base + 1,
             f"50 jobs use {threading.active_count() - base} threads; this problem allows one worker")
        need(len(names) == 1, "all callbacks must run on the one worker thread")
        need(all(4 <= c <= 7 for c in counts), f"20 Hz for 0.3 s: each job about 6 runs, got {sorted(set(counts))}")
    finally:
        s.close()
    need(threads_back_to(base), "the worker thread is still alive after close")


@with_timer
def t16_wakes_for_earlier_job(m, s):
    slow, fast = [], []
    s.schedule(lambda: slow.append(now()), 1)
    time.sleep(0.1)
    t0 = now()
    s.schedule(lambda: fast.append(now()), 50)
    time.sleep(0.2)
    need(fast, "a job scheduled while the worker sleeps for a later job never ran. schedule must wake the worker.")
    first = (fast[0] - t0) * 1000
    need(first <= 40, f"the new 50 Hz job first ran after {first:.0f} ms, expected about 20 ms")
    need(len(fast) >= 7 and not slow, "the 50 Hz job must keep its rate while the 1 Hz job waits")


@with_timer
def t16_no_spin(m, s):
    s.schedule(lambda: None, 2)
    time.sleep(0.05)
    cpu0 = time.process_time()
    time.sleep(0.4)
    used = time.process_time() - cpu0
    need(used < 0.08, f"the idle scheduler used {used:.2f} s of CPU in 0.4 s. Sleep until the next due time; do not poll.")


@with_timer
def t16_cancel(m, s):
    calls, box = [], {}
    j = s.schedule(lambda: calls.append(1), 100)
    k = s.schedule(lambda: None, 5)
    need(j != k, "job ids must be different")
    time.sleep(0.1)
    need(s.cancel(j) is True, "cancel of an active job returns True")
    time.sleep(0.03)
    n = len(calls)
    need(n >= 5, "the job did not run before cancel")
    time.sleep(0.15)
    need(len(calls) == n, "the job ran again after cancel")
    need(s.cancel(j) is False and s.cancel(424242) is False, "cancel of a stopped or unknown job returns False")
    own = []

    def fn():
        own.append(1)
        if len(own) == 3:
            box["r"] = s.cancel(box["id"])

    box["id"] = s.schedule(fn, 50)
    time.sleep(0.25)
    need(box.get("r") is True and len(own) == 3, f"a job must be able to cancel itself; it ran {len(own)} times")


@with_timer
def t16_slow_callback(m, s):
    starts, ok = [], []

    def fn():
        starts.append(now())
        if len(starts) == 3:
            time.sleep(0.11)                        # more than five periods
        if len(starts) == 6:
            raise RuntimeError("job failed (this error is part of the test)")

    s.schedule(fn, 50)
    time.sleep(0.45)
    gaps = [b - a for a, b in zip(starts, starts[1:])]
    need(len(starts) >= 12, f"the worker stopped after a slow or failed callback ({len(starts)} runs)")
    need(min(gaps) >= 0.004, "after a slow callback the missed runs came in a burst; skip the missed slots")
    need(len(starts) <= 20, f"{len(starts)} runs in 0.45 s with one 0.11 s callback: missed slots must be skipped")


def t16_close(m):
    base = threading.active_count()
    s = m.TimerScheduler()
    calls = []
    s.schedule(lambda: calls.append(1), 50)
    s.schedule(lambda: None, 0.2)                   # the worker sleeps a long time for this one
    time.sleep(0.1)
    t = spawn(s.close)
    need(done_within(t, 1), "close did not return (is the worker asleep with nobody to wake it?)")
    n = len(calls)
    time.sleep(0.1)
    need(len(calls) == n, "a job ran after close")
    need(threads_back_to(base), "the worker thread is still alive after close")
    try:
        s.schedule(lambda: None, 10)
    except RuntimeError:
        return
    raise AssertionError("schedule after close must raise RuntimeError")


# ---------------------------------------------------------------- 17 thread pool
def t17_rules(m):
    forbid(m, ["concurrent", "import queue", "from queue"], "Build the pool from threading only.")


def t17_results(m):
    base = threading.active_count()
    pool = m.ThreadPool(3)
    try:
        fs = [pool.submit(pow, 2, i) for i in range(20)]
        need([f.result() for f in fs] == [2 ** i for i in range(20)], "result() must return the value of each task")
        need(all(f.done() for f in fs), "done() must be True after result()")
        gate = threading.Event()
        f = pool.submit(gate.wait)
        out = []
        waiters = [spawn(lambda: out.append(f.result())) for _ in range(3)]
        need(f.done() is False and not any(done_within(t, 0.1) for t in waiters), "result() must block until the task ends")
        gate.set()
        need(all(done_within(t, 1) for t in waiters) and out == [True] * 3, "all threads that wait for one future get the value")
    finally:
        pool.shutdown()
    need(threads_back_to(base), "worker threads are still alive after shutdown")


def t17_parallel(m):
    pool = m.ThreadPool(4)
    lock, st = threading.Lock(), {"in": 0, "peak": 0}

    def task():
        with lock:
            st["in"] += 1
            st["peak"] = max(st["peak"], st["in"])
        time.sleep(0.1)
        with lock:
            st["in"] -= 1

    try:
        t0 = now()
        for f in [pool.submit(task) for _ in range(8)]:
            f.result()
        took = now() - t0
        need(took < 0.33, f"8 tasks of 0.1 s on 4 workers took {took:.2f} s. Do not hold the lock while a task runs.")
        need(st["peak"] <= 4, f"{st['peak']} tasks ran at the same time on 4 workers")
    finally:
        pool.shutdown()


def t17_exception(m):
    pool = m.ThreadPool(1)
    try:
        def bad():
            raise KeyError("task failed (this error is part of the test)")

        f = pool.submit(bad)
        try:
            f.result()
            raise AssertionError("result() must raise the exception of the task")
        except KeyError:
            pass
        need(f.done() is True, "a failed task is done")
        need(pool.submit(lambda: "alive").result() == "alive", "a task that raises must not stop its worker")
    finally:
        pool.shutdown()


def t17_shutdown(m):
    pool = m.ThreadPool(2)
    done = []
    fs = [pool.submit(lambda i=i: (time.sleep(0.02), done.append(i))) for i in range(12)]
    t = spawn(pool.shutdown)
    need(done_within(t, 3), "shutdown did not return")
    need(sorted(done) == list(range(12)), f"shutdown must let the queued tasks finish: {len(done)} of 12 ran")
    need(all(f.done() for f in fs), "every future must be done after shutdown")
    try:
        pool.submit(lambda: None)
    except RuntimeError:
        return
    raise AssertionError("submit after shutdown must raise RuntimeError")


# ---------------------------------------------------------------- 18 ring buffer
def t18_rules(m):
    forbid(m, ["deque", "pop(0)", ".insert(", "del "], "Use one fixed list with a head index and a count.")


def t18_basic(m):
    rb = m.RingBuffer(3)
    need(rb.snapshot() == [] and rb.dropped == 0, "new buffer: empty, dropped is 0")
    for x in "abcde":
        need(rb.push(x) is True, "push returns True")
    need(rb.snapshot() == ["c", "d", "e"] and rb.dropped == 2, "README example: the oldest items are written over")
    need(rb.pop() == "c" and rb.snapshot() == ["d", "e"], "pop returns the oldest item")
    rb.push("f"), rb.push("g")
    need(rb.snapshot() == ["e", "f", "g"] and rb.dropped == 3, "push after pop, with wrap-around")
    rng = random.Random(18)
    rb, model, dropped = m.RingBuffer(5), [], 0
    for i in range(5000):
        if rng.random() < 0.6 or not model:
            rb.push(i)
            model.append(i)
            if len(model) > 5:
                model.pop(0)
                dropped += 1
        else:
            need(rb.pop() == model.pop(0), f"step {i}: pop returned the wrong item")
        if i % 97 == 0:
            need(rb.snapshot() == model and rb.dropped == dropped, f"step {i}: snapshot or dropped is wrong")


def t18_blocking(m):
    rb = m.RingBuffer(2)
    out = []
    t = spawn(lambda: out.append(rb.pop()))
    need(not done_within(t, 0.15), "pop on an empty buffer must block")
    rb.push("x")
    need(done_within(t, 1) and out == ["x"], "push must wake up a blocked pop")
    rb.push("y")
    ts = [spawn(lambda: out.append(rb.pop())) for _ in range(3)]
    time.sleep(0.1)
    rb.close()
    need(all(done_within(t, 1) for t in ts), "close must wake up every blocked pop")
    need(sorted(out, key=str) == sorted(["x", "y", None, None], key=str), f"after close: the item, then None; got {out}")
    need(rb.push("z") is False and rb.snapshot() == [], "push after close returns False and stores nothing")


def t18_threads(m):
    rb = m.RingBuffer(8)
    got = [[] for _ in range(3)]

    def produce(p):
        for i in range(3000):
            rb.push((p, i))

    def consume(c):
        while (x := rb.pop()) is not None:
            got[c].append(x)

    cons = [spawn(consume, c) for c in range(3)]
    prods = [spawn(produce, p) for p in range(3)]
    need(all(done_within(t, 10) for t in prods), "producers did not finish (push must never block)")
    time.sleep(0.05)
    rb.close()
    need(all(done_within(t, 3) for t in cons), "consumers did not stop after close")
    flat = [x for g in got for x in g]
    need(len(set(flat)) == len(flat), "an item was delivered two times")
    need(len(flat) + rb.dropped == 9000, f"delivered {len(flat)} + dropped {rb.dropped} must be 9000")
    for g in got:
        last = {}
        for p, i in g:
            need(last.get(p, -1) < i, "items of one producer came out in the wrong order")
            last[p] = i


TESTS = {
    1: [("rules", t01_rules, 2), ("FIFO order", t01_fifo, 2), ("put blocks when full", t01_put_blocks, 4),
        ("get blocks when empty", t01_get_blocks, 4), ("close", t01_close, 6), ("woken up but the item is gone", t01_stolen_item, 15), ("4 producers, 4 consumers", t01_stress, 15)],
    2: [("Part 1: playback at 25 fps", t02_basic, 6), ("Part 1: empty video, one frame", t02_edges, 4),
        ("Part 1: bounded read-ahead", t02_bounded, 6), ("Part 1: 50 fps", t02_other_fps, 6),
        ("Part 2: slow reads, overlap allowed", t02_slow_reads, 8)],
    3: [("rate and no drift", t03_rate, 4), ("two jobs", t03_two_jobs, 4), ("deschedule", t03_deschedule, 4),
        ("slow job does not delay others", t03_slow_job, 4), ("job deschedules itself", t03_self_deschedule, 4),
        ("job raises", t03_exception, 4), ("shutdown", t03_shutdown, 5)],
    4: [("small graphs", t04_small, 4), ("cycle", t04_cycle, 4), ("runs in parallel", t04_parallel, 5),
        ("one worker", t04_one_worker, 4), ("random graphs", t04_random, 15)],
    5: [("rules", t05_rules, 2), ("semaphore blocks and wakes", t05_sem_blocks, 5),
        ("semaphore limit", t05_sem_limit, 12), ("barrier", t05_barrier, 4), ("barrier reuse", t05_barrier_reuse, 12)],
    6: [("Part 1: complete board", t06_reveal_all, 5), ("Part 2: examples", t06_examples, 3), ("random boards", t06_random, 10), ("large board", t06_big, 10)],
    7: [("all", t07_all, 10)],
    8: [("all", t08_all, 10)],
    9: [("all", t09_all, 20)],
    10: [("all", t10_all, 10)],
    11: [("hit and miss", t11_basic, 3), ("one compute for 8 threads", t11_single_flight, 5),
         ("different keys in parallel", t11_keys_in_parallel, 5), ("compute raises", t11_failure, 6)],
    12: [("Part 1: versions", t12_part1, 10), ("Part 2: put_if", t12_put_if, 3), ("Part 2: threads", t12_threads, 30)],
    13: [("examples", t13_examples, 3), ("random points", t13_random, 15),
         ("20,000 points (all pairs is too slow)", t13_large, 12)],
    14: [("all", t14_all, 15)],
    15: [("all", t15_all, 15)],
    16: [("rate and no drift", t16_rate, 4), ("50 jobs, one worker thread", t16_one_worker, 5),
         ("new earlier job wakes the worker", t16_wakes_for_earlier_job, 4), ("no polling", t16_no_spin, 4),
         ("cancel", t16_cancel, 5), ("slow callback, callback raises", t16_slow_callback, 4), ("close", t16_close, 5)],
    17: [("rules", t17_rules, 2), ("results", t17_results, 6), ("runs in parallel", t17_parallel, 5),
         ("task raises", t17_exception, 4), ("shutdown", t17_shutdown, 6)],
    18: [("rules", t18_rules, 2), ("order and overwrite", t18_basic, 5), ("blocking pop and close", t18_blocking, 5),
         ("3 producers, 3 consumers", t18_threads, 20)],
}


def run_test(fn, mod, timeout):
    box = {}

    def target():
        try:
            fn(mod)
            box["v"] = ("PASS", "")
        except NotImplementedError:
            box["v"] = ("NOT IMPLEMENTED", "")
        except RuleBroken as e:
            box["v"] = ("RULE BROKEN", str(e))
        except AssertionError as e:
            box["v"] = ("FAIL", str(e))
        except Exception:
            box["v"] = ("ERROR", traceback.format_exc(limit=-3).strip())

    t = threading.Thread(target=target, daemon=True)
    t.start()
    t.join(timeout)
    return box.get("v", ("TIMEOUT", f"no result after {timeout} s: deadlock, or a thread that was never woken up?"))


def run_problem(num, use_ref=False, quiet=False):
    try:
        mod = load(num, use_ref)
    except Exception:
        if not quiet:
            print(traceback.format_exc(limit=-2))
        return 0, len(TESTS[num]), "ERROR"
    passed, status = 0, "PASS"
    for name, fn, timeout in TESTS[num]:
        verdict, detail = run_test(fn, mod, timeout)
        passed += verdict == "PASS"
        if not quiet:
            print(f"  {verdict:<16}{name}" + (f"\n      {detail}" if detail else ""))
        if verdict != "PASS" and status == "PASS":
            status = verdict
        if verdict in ("TIMEOUT", "NOT IMPLEMENTED"):
            if not quiet and verdict == "TIMEOUT":
                print("  (stopped: a stuck thread can break the next tests)")
            break
    return passed, len(TESTS[num]), status


def main():
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    use_ref = "--ref" in sys.argv
    if args:
        num = int(args[0].split("-")[0])
        if "--line" not in sys.argv:
            print(f"{FOLDERS[num]}" + ("  (reference)" if use_ref else ""))
        passed, total, status = run_problem(num, use_ref, quiet="--line" in sys.argv)
        print(f"{FOLDERS[num]:<30}{passed}/{total}  {status}" if "--line" in sys.argv else f"  {passed}/{total} tests passed")
        sys.stdout.flush()
        os._exit(0 if passed == total else 1)       # stuck daemon threads must not keep the process alive
    for num in FOLDERS:                             # one process per problem: stuck threads stay isolated
        cmd = [sys.executable, os.path.abspath(__file__), str(num), "--line"] + (["--ref"] if use_ref else [])
        out = subprocess.run(cmd, capture_output=True, text=True).stdout.strip().splitlines()
        print(out[-1] if out else f"{FOLDERS[num]:<30}ERROR")


if __name__ == "__main__":
    main()
