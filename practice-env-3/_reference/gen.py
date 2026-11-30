"""
Rebuild every tests.json.gz in practice-env-3. SPOILERS (the test cases are generated here).

Usage: python3 practice-env-3/_reference/gen.py

Expected answers come from reference.py. Every small case is also checked against brute.py,
and every README example is checked against the answer written in the README.
"""
import gzip
import itertools
import json
import os
import random
import sys
import types

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path[:0] = [ROOT, HERE]

import brute  # noqa: E402
import judge  # noqa: E402
import reference as ref  # noqa: E402

BRUTE = types.SimpleNamespace(
    EventLoop=brute.EventLoopBrute, LRUCache=brute.LRUCacheBrute, get_order=brute.get_order_brute,
    plan_transfers=brute.plan_transfers_brute, busy_time=brute.busy_time_brute,
    exclusive_time=brute.exclusive_time_brute, count_xor_subarrays=brute.count_xor_subarrays_brute)


def tolist(x):
    return json.loads(json.dumps(x))


class Suite:
    def __init__(self, folder, kind, parts=1, **meta):
        self.folder, self.cases = folder, []
        self.meta = dict(kind=kind, parts=parts, **meta)
        self.counter = itertools.count(1)

    def add(self, args, *, sample=None, hidden=True, part=1, check=None, name=None):
        """sample: the answer printed in the README (asserted). check: brute-force runner."""
        got = tolist(judge.DRIVERS[self.meta["kind"]](ref, self.meta, tolist(args)))
        if sample is not None:
            assert got == tolist(sample), (self.folder, args, got, sample)
            hidden = False
        if check is not None:
            assert got == tolist(check(tolist(args))), (self.folder, args, got)
        if name is None:
            name = f"sample{next(self.counter)}" if not hidden else f"hidden{next(self.counter)}"
        case = {"name": name, "hidden": hidden, "args": tolist(args), "expected": got}
        if self.meta["parts"] > 1:
            case["part"] = part
        self.cases.append(case)

    def write(self):
        path = os.path.join(ROOT, self.folder, "tests.json.gz")
        data = json.dumps({**self.meta, "cases": self.cases}, separators=(",", ":")).encode()
        with open(path, "wb") as raw, gzip.GzipFile(fileobj=raw, mode="wb", compresslevel=9, mtime=0) as f:
            f.write(data)    # mtime=0: rebuilding gives byte-identical files
        print(f"  {self.folder:<34} {len(self.cases):>3} cases  {os.path.getsize(path) // 1024:>5} KiB")


def brute_driver(kind, meta):
    return lambda args: judge.DRIVERS[kind](BRUTE, meta, args)


# ------------------------------------------------------------------ 01 event loop

def gen_event_loop(rng):
    s = Suite("01-periodic-event-loop", "event_loop", parts=2, **{"class": "EventLoop"})
    check = brute_driver("event_loop", s.meta)
    ping, once = {"name": "ping"}, {"name": "once", "times": 1}

    # README examples
    s.add([[["register", 0, 3, ping], ["register", 3, 10, once], ["run_until", 7], ["run_until", 9]]],
          sample=[0, 1, [[0, "ping"], [3, "ping"], [3, "once"], [6, "ping"]], [[9, "ping"]]], check=check)
    parent = {"name": "parent", "times": 1, "on_run": {"1": [["register", 1, 5, {"name": "child"}]]}}
    s.add([[["register", 2, 4, parent], ["run_until", 12]]],
          sample=[0, [[2, "parent"], [3, "child"], [8, "child"]]], check=check)
    s.add([[["register", 0, 2, ping], ["run_until", 4], ["cancel", 0], ["cancel", 0], ["run_until", 10]]],
          sample=[0, [[0, "ping"], [2, "ping"], [4, "ping"]], True, False, []], part=2, check=check)

    # Part 1 edge cases
    edge1 = [
        [["run_until", 0], ["run_until", 5]],                                         # no events
        [["register", 0, 1, {"name": "a", "times": 3}], ["run_until", 0], ["run_until", 0],
         ["run_until", 10]],                                                          # t == now
        [["register", 5, 2, {"name": "c"}], ["register", 5, 3, {"name": "b"}],
         ["register", 5, 1, {"name": "a"}], ["run_until", 9]],                       # ties by id
        [["register", 4, 2, {"name": "late"}], ["register", 1, 3, {"name": "early"}],
         ["run_until", 10]],                                                          # id order != due order
        [["register", 0, 5, {"name": "x"}], ["run_until", 5], ["register", 5, 5, {"name": "y"}],
         ["run_until", 5], ["run_until", 15]],                                        # register due at now
        [["register", 3, 1000, {"name": "rare"}], ["run_until", 2], ["run_until", 3],
         ["run_until", 999], ["run_until", 1003]],                                    # period past horizon
        [["register", 0, 1, {"name": "p", "times": 2,
                             "on_run": {"1": [["register", 0, 1, {"name": "same-time", "times": 2}]]}}],
         ["register", 0, 1, {"name": "q", "times": 2}], ["run_until", 3]],           # child due at now
        [["register", 1, 2, {"name": "spawner", "times": 4, "on_run": {
            "2": [["register", 1, 1, {"name": "kid", "times": 3, "on_run": {
                "3": [["register", 0, 4, {"name": "grandkid", "times": 2}]]}}]]}}],
         ["run_until", 6], ["run_until", 20]],                                        # nested spawns
        [["register", 10, 1, {"name": "one-shot", "times": 1}], ["run_until", 100]],
    ]
    for ops in edge1:
        s.add([ops], check=check)

    # Part 2 edge cases
    edge2 = [
        [["register", 0, 1, {"name": "a"}], ["cancel", 0], ["run_until", 5], ["cancel", 0]],
        [["cancel", 0], ["cancel", 1000000], ["register", 0, 1, {"name": "a", "times": 1}],
         ["run_until", 3], ["cancel", 0]],                                            # finished -> False
        [["register", 0, 2, {"name": "self-cancel", "on_run": {"3": [["cancel", "self"]]}}],
         ["run_until", 20], ["cancel", 0]],
        [["register", 5, 5, {"name": "killer", "times": 1, "on_run": {"1": [["cancel", 1]]}}],
         ["register", 5, 5, {"name": "victim"}], ["run_until", 30]],                  # same-time cancel
        [["register", 0, 3, {"name": "victim"}],
         ["register", 4, 3, {"name": "killer", "times": 2, "on_run": {"2": [["cancel", 0]]}}],
         ["run_until", 20], ["cancel", 0], ["cancel", 1]],
        [["register", 0, 1, {"name": "a"}], ["register", 0, 1, {"name": "b"}], ["run_until", 2],
         ["cancel", 1], ["run_until", 4], ["cancel", 0], ["run_until", 6]],
        [["register", 0, 2, {"name": "spawner", "times": 1, "on_run": {
            "1": [["register", 3, 2, {"name": "child", "on_run": {"2": [["cancel", "self"]]}}]]}}],
         ["run_until", 20], ["cancel", 1]],
    ]
    for ops in edge2:
        s.add([ops], part=2, check=check)

    for i in range(70):
        ops = random_event_loop_ops(rng, allow_cancel=i >= 35)
        s.add([ops], part=2 if '"cancel"' in json.dumps(ops) else 1, check=check)

    # Large: 2000 events, ~8e4 runs. Scanning every event on each run is too slow.
    for allow_cancel in (False, True):
        ops, now = [], 0
        for step in range(8):
            for _ in range(250):
                spec = {"name": f"e{len(ops)}"}
                if rng.random() < 0.3:
                    spec["times"] = rng.randint(1, 60)
                ops.append(["register", now + rng.randint(0, 2000), rng.randint(100, 1200), spec])
            if allow_cancel:
                for _ in range(80):
                    ops.append(["cancel", rng.randrange(0, 250 * (step + 1))])
            now += 5000
            ops.append(["run_until", now])
        s.add([ops], part=2 if allow_cancel else 1, name="large-cancel" if allow_cancel else "large")
    s.write()


def random_event_loop_ops(rng, allow_cancel):
    names = (f"e{i}" for i in itertools.count())
    ops, now = [], 0

    def known_ids():
        holder = {}

        class Tracking(ref.EventLoop):
            def __init__(self):
                super().__init__()
                holder["loop"] = self

        judge.drive_event_loop(types.SimpleNamespace(Tracking=Tracking), {"class": "Tracking"}, [ops])
        return holder["loop"]._next_id

    def spec(depth, known):
        sp = {"name": next(names)}
        if rng.random() < 0.6:
            sp["times"] = rng.randint(1, 4)
        on_run = {}
        if depth < 2 and rng.random() < 0.35:
            run = str(rng.randint(1, sp.get("times", 4)))
            on_run.setdefault(run, []).append(
                ["register", rng.randint(0, 4), rng.randint(1, 5), spec(depth + 1, known)])
        if allow_cancel and rng.random() < 0.3:
            run = str(rng.randint(1, sp.get("times", 4)))
            target = rng.choice(["self"] + list(range(known)) + [1000000])
            on_run.setdefault(run, []).append(["cancel", target])
        if on_run:
            sp["on_run"] = on_run
        return sp

    for _ in range(rng.randint(1, 4)):
        for _ in range(rng.randint(0, 3)):
            ops.append(["register", now + rng.randint(0, 6), rng.randint(1, 6), spec(0, known_ids())])
        if allow_cancel and rng.random() < 0.5:
            ops.append(["cancel", rng.choice(list(range(known_ids())) + [1000000])])
        now += rng.randint(0, 10)
        ops.append(["run_until", now])
    return ops


# ------------------------------------------------------------------ 02 LRU cache

def gen_lru(rng):
    s = Suite("02-lru-cache", "class_ops", **{"class": "LRUCache", "void": ["put"], "source_notes": {
        "OrderedDict": "solved with OrderedDict? Good. Now do Part 2: dict + your own doubly linked list."}})
    check = brute_driver("class_ops", s.meta)
    s.add([[2], [["put", 1, 1], ["put", 2, 2], ["get", 1], ["put", 3, 3], ["get", 2], ["put", 4, 4],
                 ["get", 1], ["get", 3], ["get", 4]]],
          sample=[None, None, 1, None, -1, None, -1, 3, 4], check=check)
    s.add([[2], [["put", 1, 1], ["put", 2, 2], ["put", 1, 10], ["put", 3, 3], ["get", 1], ["get", 2]]],
          sample=[None, None, None, None, 10, -1], check=check)
    s.add([[1], [["put", 1, 1], ["put", 2, 2], ["get", 1], ["get", 2], ["put", 2, 3], ["get", 2]]],
          sample=[None, None, -1, 2, None, 3], check=check)
    s.add([[3], [["get", 7]]], check=check)
    s.add([[2], [["put", 0, 0], ["get", 0], ["put", 1, 0], ["get", 1]]], check=check)       # value 0
    s.add([[2], [["put", 1, 1], ["put", 2, 2], ["get", 1], ["put", 3, 3], ["get", 1], ["get", 2],
                 ["get", 3]]], check=check)                                               # get refreshes
    for _ in range(40):
        cap = rng.randint(1, 4)
        ops = [["put", rng.randint(0, 5), rng.randint(0, 9)] if rng.random() < 0.5
               else ["get", rng.randint(0, 5)] for _ in range(rng.randint(5, 40))]
        s.add([[cap], ops], check=check)
    ops = [["put", rng.randint(0, 10 ** 4), rng.randint(0, 10 ** 5)] if rng.random() < 0.5
           else ["get", rng.randint(0, 10 ** 4)] for _ in range(5 * 10 ** 4)]
    s.add([[3000], ops], name="large")
    ops = [["put", rng.randint(0, 10 ** 5), rng.randint(0, 10 ** 5)] if rng.random() < 0.5
           else ["get", rng.randint(0, 10 ** 5)] for _ in range(10 ** 5)]
    s.add([[5 * 10 ** 4], ops], name="large-capacity")
    s.write()


# ------------------------------------------------------------------ 03 buffered reader

def gen_reader(rng):
    s = Suite("03-buffered-file-reader", "reader", parts=2, **{"class": "BufferedReader"})

    def check(args):
        return brute.reader_brute(*args)

    s.add(["abcdef", [["read", 1], ["read", 3], ["read", 5], ["read", 2]]],
          sample=["a", "bcd", "ef", ""], check=check)
    s.add(["ab\ncd\n\nlast", [["read_line"], ["read", 1], ["read_line"], ["read_line"], ["read_line"],
                              ["read_line"]]],
          sample=["ab\n", "c", "d\n", "\n", "last", ""], part=2, check=check)
    edge1 = [
        ["", [["read", 5], ["read", 0]]],
        ["abcd", [["read", 0], ["read", 4], ["read", 1]]],
        ["abcdefgh", [["read", 4], ["read", 4], ["read", 4]]],
        ["abcdefghij", [["read", 100]]],
        ["xyz", [["read", 1], ["read", 1], ["read", 1], ["read", 1], ["read", 1]]],
        ["0123456789", [["read", 3], ["read", 0], ["read", 3], ["read", 3], ["read", 3]]],
        ["abcdefghijklm", [["read", 5], ["read", 5], ["read", 5]]],
    ]
    for content, ops in edge1:
        s.add([content, ops], check=check)
    edge2 = [
        ["", [["read_line"]]],
        ["\n\n\n", [["read_line"], ["read_line"], ["read_line"], ["read_line"]]],
        ["no newline", [["read_line"], ["read_line"]]],
        ["abc\n", [["read_line"], ["read", 1], ["read_line"]]],
        ["abcdefgh\nij", [["read", 2], ["read_line"], ["read_line"]]],
        ["a\nbcdefghijklmnop\nq", [["read_line"], ["read", 3], ["read_line"], ["read", 9]]],
    ]
    for content, ops in edge2:
        s.add([content, ops], part=2, check=check)
    for i in range(50):
        part = 2 if i >= 25 else 1
        content = "".join(rng.choice("abc\n" if part == 2 else "abcde") for _ in range(rng.randint(0, 25)))
        ops = [["read_line"] if part == 2 and rng.random() < 0.5 else ["read", rng.randint(0, 9)]
               for _ in range(rng.randint(1, 12))]
        s.add([content, ops], part=2 if ["read_line"] in ops else 1, check=check)
    for part in (1, 2):
        lines = [("x" * 100000 if j == 7 else "".join(rng.choice("abcdef") for _ in range(rng.randint(0, 40))))
                 for j in range(3000)]
        content = "\n".join(lines)
        ops = [["read_line"] if part == 2 and rng.random() < 0.5 else ["read", rng.randint(0, 50)]
               for _ in range(20000)]
        s.add([content, ops], part=part, check=check, name=f"large-part{part}")
    s.write()


# ------------------------------------------------------------------ 04 single-threaded CPU

def gen_cpu(rng):
    s = Suite("04-single-threaded-cpu", "function", function="get_order")
    check = brute_driver("function", s.meta)
    s.add([[[1, 2], [2, 4], [3, 2], [4, 1]]], sample=[0, 2, 3, 1], check=check)
    s.add([[[7, 10], [7, 12], [7, 5], [7, 4], [7, 2]]], sample=[4, 3, 2, 0, 1], check=check)
    s.add([[[5, 2], [1, 1], [10, 3]]], sample=[1, 0, 2], check=check)
    for tasks in ([[1, 1]], [[3, 3], [3, 3], [3, 3]], [[0, 5], [1, 1], [1, 1], [100, 1]],
                  [[10 ** 9, 10 ** 9], [1, 10 ** 9]]):
        s.add([tasks], check=check)
    for _ in range(40):
        s.add([[[rng.randint(1, 10), rng.randint(1, 5)] for _ in range(rng.randint(1, 8))]], check=check)
    n = 5 * 10 ** 4
    s.add([[[rng.randint(1, 10 ** 9), rng.randint(1, 10 ** 9)] for _ in range(n)]], name="large-random")
    s.add([[[1, rng.randint(1, 10)] for _ in range(n)]], name="large-same-time")
    s.add([[[i * 3 + 1, rng.randint(1, 6)] for i in range(n)]], name="large-steady")
    s.write()


# ------------------------------------------------------------------ 05 DMA transfer planner

def gen_dma(rng):
    s = Suite("05-dma-transfer-planner", "function", parts=2, function="plan_transfers")
    check = brute_driver("function", s.meta)
    s.add([[8, 4], [5, 5, 2]], sample=[(0, 0, 0, 0, 5), (0, 5, 1, 0, 3), (1, 0, 1, 3, 2), (1, 2, 2, 0, 2)],
          check=check)
    s.add([[3, 0, 6], [4, 0]], sample=[(0, 0, 0, 0, 3), (2, 0, 0, 3, 1)], check=check)
    s.add([[10], [7, 7], 4], sample=[(0, 0, 0, 0, 4), (0, 4, 0, 4, 3), (0, 7, 1, 0, 3)], part=2, check=check)
    for src, dst in (([], [4]), ([4], []), ([0, 0], [0, 3]), ([5, 5], [5, 5]), ([12], [1, 2, 3, 4, 5]),
                     ([1, 1, 1, 1], [4]), ([2, 3], [1, 0, 0, 9]), ([6], [6]), ([0], [0])):
        s.add([src, dst], check=check)
    for src, dst, burst in (([9], [9], 3), ([9], [9], 100), ([7, 1], [3, 5], 2), ([5], [5], 1)):
        s.add([src, dst, burst], part=2, check=check)
    for i in range(70):
        src = [rng.choice([0, rng.randint(1, 8)]) for _ in range(rng.randint(0, 5))]
        dst = [rng.choice([0, rng.randint(1, 8)]) for _ in range(rng.randint(0, 5))]
        if i < 35:
            s.add([src, dst], check=check)
        else:
            s.add([src, dst, rng.randint(1, 6)], part=2, check=check)
    big = 2 * 10 ** 4
    s.add([[rng.randint(0, 10 ** 9) for _ in range(big)], [rng.randint(0, 10 ** 9) for _ in range(big)]],
          name="large")
    s.add([[rng.randint(0, 10 ** 4) for _ in range(10 ** 4)],
           [rng.randint(0, 10 ** 4) for _ in range(10 ** 4)], 5000], part=2, name="large-burst")
    s.write()


# ------------------------------------------------------------------ 06 kernel busy time

def gen_busy(rng):
    s = Suite("06-kernel-busy-time", "function", function="busy_time")
    check = brute_driver("function", s.meta)
    s.add([[[0, 4], [2, 6], [8, 10]]], sample=8, check=check)
    s.add([[[1, 3], [3, 5]]], sample=4, check=check)
    s.add([[[0, 10], [2, 3], [4, 5]]], sample=10, check=check)
    s.add([[]], sample=0, check=check)
    for iv in ([[5, 5]], [[2, 4], [2, 4]], [[9, 12], [0, 1], [5, 7]], [[0, 3], [1, 2], [2, 6], [6, 6]],
               [[4, 9], [0, 4]]):
        s.add([iv], check=check)
    for _ in range(40):
        iv = []
        for _ in range(rng.randint(0, 8)):
            a = rng.randint(0, 30)
            iv.append([a, a + rng.randint(0, 8)])
        s.add([iv], check=check)
    iv = []
    for _ in range(5 * 10 ** 4):
        a = rng.randint(0, 10 ** 9)
        iv.append([a, min(10 ** 9, a + rng.randint(0, 5000))])
    s.add([iv], name="large")
    s.write()


# ------------------------------------------------------------------ 07 exclusive time

def random_logs(rng, n, calls, max_depth, gap, p_push=0.55):
    logs, stack, ts, last, started = [], [], 0, None, 0
    while started < calls or stack:
        push = started < calls and (not stack or (len(stack) < max_depth and rng.random() < p_push))
        if push:
            if last is not None:
                ts += 1 + rng.randint(0, gap)
            fid = rng.randrange(n)
            stack.append(fid)
            logs.append(f"{fid}:start:{ts}")
            started += 1
            last = "start"
        else:
            ts += (0 if last == "start" else 1) + rng.randint(0, gap)
            logs.append(f"{stack.pop()}:end:{ts}")
            last = "end"
    return logs


def gen_exclusive(rng):
    s = Suite("07-exclusive-time-of-functions", "function", function="exclusive_time")
    check = brute_driver("function", s.meta)
    s.add([2, ["0:start:0", "1:start:2", "1:end:5", "0:end:6"]], sample=[3, 4], check=check)
    s.add([1, ["0:start:0", "0:start:2", "0:end:5", "0:start:6", "0:end:6", "0:end:7"]], sample=[8], check=check)
    s.add([2, ["0:start:0", "0:start:2", "0:end:5", "1:start:6", "1:end:6", "0:end:7"]], sample=[7, 1],
          check=check)
    s.add([1, ["0:start:0", "0:end:0"]], check=check)
    s.add([3, ["0:start:0", "0:end:3", "2:start:4", "2:end:4", "1:start:9", "1:end:12"]], check=check)
    s.add([2, ["1:start:5", "0:start:6", "0:start:7", "0:start:8", "0:end:8", "0:end:9", "0:end:10",
               "1:end:11"]], check=check)
    for _ in range(40):
        n = rng.randint(1, 4)
        s.add([n, random_logs(rng, n, rng.randint(1, 8), 4, 3)], check=check)
    s.add([100, random_logs(rng, 100, 3 * 10 ** 4, 1000, 5)], name="large")
    s.add([3, random_logs(rng, 3, 2 * 10 ** 4, 10 ** 6, 2, p_push=0.95)], name="large-deep")
    s.write()


# ------------------------------------------------------------------ 08 merge trace streams

def gen_merge(rng):
    s = Suite("08-merge-trace-streams", "lazy_merge", function="merge_streams")

    def check(args):
        return brute.merge_streams_brute(args[0])

    s.add([[[[0, "dma"], [5, "matmul"]], [[1, "load"], [5, "store"], [5, "sync"]], []]],
          sample=[(0, 0, "dma"), (1, 1, "load"), (5, 0, "matmul"), (5, 1, "store"), (5, 1, "sync")],
          check=check)
    for streams in ([], [[], []], [[[3, "only"]]], [[[1, "a"], [1, "b"]], [[1, "c"]], [[0, "d"], [1, "e"]]],
                    [[], [[2, "x"]], [], [[1, "y"], [2, "z"]]]):
        s.add([streams], check=check)

    def stream(length, t_max):
        ts = sorted(rng.randint(0, t_max) for _ in range(length))
        return [[t, rng.choice(["dma", "mm", "ld", "st", "sync"])] for t in ts]

    for _ in range(40):
        s.add([[stream(rng.randint(0, 5), 10) for _ in range(rng.randint(1, 5))]], check=check)
    s.add([[stream(30, 10 ** 6) for _ in range(2000)]], name="large", check=check)
    s.add([[stream(3 * 10 ** 4, 10 ** 9)]], name="large-one-stream", check=check)
    s.add([[stream(rng.choice([0, 0, 0, 100]), 50) for _ in range(600)]], name="large-ties", check=check)
    s.write()


# ------------------------------------------------------------------ 09 XOR subarrays

def gen_xor(rng):
    s = Suite("09-xor-subarray-count", "function", function="count_xor_subarrays")
    check = brute_driver("function", s.meta)
    s.add([[4, 2, 2, 6, 4], 6], sample=4, check=check)
    s.add([[5, 6, 7, 8, 9], 5], sample=2, check=check)
    s.add([[0, 0, 0], 0], sample=6, check=check)
    for nums, k in (([], 0), ([7], 7), ([7], 3), ([1, 1, 1, 1], 0), ([1, 2, 3], 0), ([2 ** 19, 2 ** 19], 0)):
        s.add([nums, k], check=check)
    for _ in range(40):
        s.add([[rng.randint(0, 7) for _ in range(rng.randint(1, 12))], rng.randint(0, 7)], check=check)
    n = 10 ** 5
    s.add([[rng.randrange(2 ** 20) for _ in range(n)], rng.randrange(2 ** 20)], name="large-random")
    s.add([[rng.randint(0, 3) for _ in range(n)], 2], name="large-small-values")
    s.add([[0] * n, 0], name="large-zeros")
    s.write()


def main():
    rng = random.Random(20261203)
    for gen in (gen_event_loop, gen_lru, gen_reader, gen_cpu, gen_dma, gen_busy, gen_exclusive, gen_merge,
                gen_xor):
        gen(rng)


if __name__ == "__main__":
    main()
