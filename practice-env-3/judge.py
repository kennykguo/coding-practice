"""
Local judge for practice-env-3.

  python3 judge.py 01               # judge one problem (number or folder name)
  python3 judge.py                  # judge every problem, print a scoreboard
  python3 judge.py 01 --samples     # only the examples from the README
  python3 judge.py 01 --part 1      # only Part 1 tests (problems that have a Part 2)
  python3 judge.py 01 --reveal      # also show input/expected/got for failing hidden tests
  python3 judge.py 01 --time-limit 0   # no per-test time limit (default 10 s)

Each problem folder holds solution.py (yours) and tests.json.gz (examples + hidden tests).
"""
import argparse
import copy
import gzip
import importlib.util
import json
import os
import signal
import sys
import time
import traceback

ROOT = os.path.dirname(os.path.abspath(__file__))
DEFAULT_TIME_LIMIT = 10.0  # seconds per test; stops infinite loops
SLOW_WARNING = 1.0         # the reference runs every test in < 0.1 s; slower means a worse complexity


class TimeLimitExceeded(Exception):
    pass


class RuleBroken(Exception):
    """The solution broke a rule that the problem README states."""


def _on_alarm(signum, frame):
    raise TimeLimitExceeded()


# ---------------------------------------------------------------- drivers
# A driver turns one JSON test case into calls on your code and returns the output to compare.

def drive_function(mod, suite, args):
    return getattr(mod, suite["function"])(*args)


def drive_class_ops(mod, suite, args):
    """args = [constructor_args, [[method, *method_args], ...]] -> list of return values."""
    ctor_args, ops = args
    obj = getattr(mod, suite["class"])(*ctor_args)
    out = []
    for name, *a in ops:
        got = getattr(obj, name)(*a)
        out.append(None if name in suite.get("void", ()) else got)
    return out


def drive_event_loop(mod, suite, args):
    """The judge supplies the callbacks. Each one logs [now, name] when it runs.

    Callback spec: {"name": str, "times": int or absent (repeat forever),
                    "on_run": {"<run number>": [action, ...]}}
    action: ["register", offset, period, child_spec]  -> loop.register(now + offset, period, child)
            ["cancel", event_id] or ["cancel", "self"] -> loop.cancel(...)
    Output: one entry per op: register -> id, cancel -> bool, run_until -> runs during that call.
    """
    (ops,) = args
    loop = getattr(mod, suite["class"])()
    log = []

    def make_callback(spec):
        state = {"runs": 0, "id": None}

        def callback(now):
            state["runs"] += 1
            log.append([now, spec["name"]])
            for action in spec.get("on_run", {}).get(str(state["runs"]), []):
                if action[0] == "register":
                    _, offset, period, child_spec = action
                    child, child_state = make_callback(child_spec)
                    child_state["id"] = loop.register(now + offset, period, child)
                else:
                    loop.cancel(state["id"] if action[1] == "self" else action[1])
            times = spec.get("times")
            return times is None or state["runs"] < times

        return callback, state

    out = []
    for op in ops:
        if op[0] == "register":
            callback, state = make_callback(op[3])
            state["id"] = loop.register(op[1], op[2], callback)
            out.append(state["id"])
        elif op[0] == "run_until":
            start = len(log)
            loop.run_until(op[1])
            out.append(log[start:])
        else:
            out.append(loop.cancel(op[1]))
    return out


def drive_reader(mod, suite, args):
    """args = [file_content, [[method, *method_args], ...]]. Checks the read-ahead rule."""
    content, ops = args
    fetched = 0

    def read4():
        nonlocal fetched
        chunk = content[fetched:fetched + 4]
        fetched += len(chunk)
        return chunk

    reader = getattr(mod, suite["class"])(read4)
    if fetched > 3:
        raise RuleBroken(f"__init__ fetched {fetched} chars before anyone asked for data")
    out, returned = [], 0
    for name, *a in ops:
        got = getattr(reader, name)(*a)
        out.append(got)
        returned += len(got) if isinstance(got, str) else 0
        if fetched - returned > 3:
            call = f"{name}({', '.join(map(repr, a))})"
            raise RuleBroken(f"after {call}: read4 had delivered {fetched} chars but the reader had "
                             f"returned only {returned}. Call read4 only when the chars you hold "
                             f"can't finish the current call.")
    return out


def drive_lazy_merge(mod, suite, args):
    """args = [streams]. Streams are passed as iterators; output must be produced lazily."""
    (streams,) = args
    k = len(streams)
    pulled = 0

    def source(events):
        nonlocal pulled
        for ts, name in events:
            pulled += 1
            yield (ts, name)

    result = getattr(mod, suite["function"])([source(s) for s in streams])
    out = []
    for item in result:
        out.append(item)
        if pulled > k + len(out):
            raise RuleBroken(f"when event #{len(out)} came out, {pulled} events had already been "
                             f"pulled from {k} streams (limit {k + len(out)}). Merge lazily: "
                             f"yield events instead of collecting and sorting them.")
    return out


DRIVERS = {
    "function": drive_function,
    "class_ops": drive_class_ops,
    "event_loop": drive_event_loop,
    "reader": drive_reader,
    "lazy_merge": drive_lazy_merge,
}


# ---------------------------------------------------------------- judging

def problem_dirs():
    return sorted(d for d in os.listdir(ROOT)
                  if os.path.isdir(os.path.join(ROOT, d)) and d[:2].isdigit())


def resolve(name):
    name = name.rstrip("/").split("/")[-1]
    for d in problem_dirs():
        if d == name or d.startswith(name.zfill(2) + "-"):
            return d
    sys.exit(f"No problem matching '{name}'. Options:\n  " + "\n  ".join(problem_dirs()))


def load_module(path, tag):
    spec = importlib.util.spec_from_file_location(f"solution_{tag}", path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def same(expected, got):
    if isinstance(got, tuple):
        got = list(got)
    if isinstance(expected, list) and isinstance(got, list):
        return len(expected) == len(got) and all(same(e, g) for e, g in zip(expected, got))
    if isinstance(expected, bool) or isinstance(got, bool):
        return type(expected) is type(got) and expected == got
    return expected == got


def short(x, limit=600):
    try:
        s = json.dumps(x) if not isinstance(x, str) else repr(x)
    except TypeError:
        s = repr(x)
    return s if len(s) <= limit else s[:limit] + f"... ({len(s)} chars)"


def judge(folder, samples_only=False, part=None, reveal=False, time_limit=DEFAULT_TIME_LIMIT,
          quiet=False, solution_path=None):
    with gzip.open(os.path.join(ROOT, folder, "tests.json.gz"), "rt") as f:
        suite = json.load(f)
    cases = [c for c in suite["cases"]
             if not (samples_only and c["hidden"]) and (part is None or c.get("part", 1) == part)]
    log = (lambda *a: None) if quiet else print
    log(f"\n== {folder} ==")

    path = solution_path or os.path.join(ROOT, folder, "solution.py")
    try:
        mod = load_module(path, folder[:2])
        with open(path) as f:
            source = f.read()
    except Exception:
        log("  Could not load solution.py:\n" + traceback.format_exc())
        return 0, len(cases), "load error"

    drive = DRIVERS[suite["kind"]]
    signal.signal(signal.SIGALRM, _on_alarm)
    results = []  # (part, verdict)
    total_time, slow_tests = 0.0, 0
    for case in cases:
        args = copy.deepcopy(case["args"])
        verdict, got, err = "PASS", None, None
        start = time.perf_counter()
        try:
            if time_limit > 0:
                signal.setitimer(signal.ITIMER_REAL, time_limit)
            got = drive(mod, suite, args)
        except TimeLimitExceeded:
            verdict = "TIME LIMIT EXCEEDED"
        except NotImplementedError:
            verdict = "NOT IMPLEMENTED"
        except RuleBroken as e:
            verdict, err = "RULE BROKEN", str(e)
        except RecursionError:
            verdict, err = "RUNTIME ERROR", "RecursionError: maximum recursion depth exceeded"
        except Exception:
            verdict, err = "RUNTIME ERROR", traceback.format_exc(limit=-3)
        finally:
            signal.setitimer(signal.ITIMER_REAL, 0)
        elapsed = time.perf_counter() - start
        total_time += elapsed
        if verdict == "PASS" and not same(case["expected"], got):
            verdict = "WRONG ANSWER"
        slow = ""
        if elapsed > SLOW_WARNING and verdict == "PASS":
            slow, slow_tests = "  (slow)", slow_tests + 1
        results.append((case.get("part", 1), verdict if not slow else "SLOW"))
        if verdict == "NOT IMPLEMENTED":
            continue
        tag = f"p{case['part']} " if "part" in case and suite.get("parts", 1) > 1 else ""
        log(f"  {tag}{case['name']:<18} {verdict:<20} {elapsed * 1000:8.1f} ms{slow}")
        if verdict == "RULE BROKEN":
            log(f"      {err}")
        elif verdict not in ("PASS", "NOT IMPLEMENTED") and (not case["hidden"] or reveal):
            log(f"      input:    {short(case['args'])}")
            log(f"      expected: {short(case['expected'])}")
            if verdict == "WRONG ANSWER":
                log(f"      got:      {short(got)}")
            if err:
                log("      " + err.strip().replace("\n", "\n      "))

    passed = sum(v in ("PASS", "SLOW") for _, v in results)
    missing = sorted({p for p, v in results if v == "NOT IMPLEMENTED"})
    if missing:
        which = f" (part {', '.join(map(str, missing))})" if suite.get("parts", 1) > 1 else ""
        log(f"  {sum(v == 'NOT IMPLEMENTED' for _, v in results)} tests hit NotImplementedError{which}")
    if results and all(v == "NOT IMPLEMENTED" for _, v in results):
        status = "not attempted"
    elif passed == len(results):
        status = "ACCEPTED" if not slow_tests else "TOO SLOW"
        if slow_tests:
            log(f"  every answer is right, but {slow_tests} test(s) took over {SLOW_WARNING:g} s "
                f"(an efficient solution needs < 0.1 s). Improve the complexity.")
    else:
        status = "FAILED"
        parts = sorted({p for p, _ in results})
        if len(parts) > 1:
            done = [p for p in parts if all(v == "PASS" for q, v in results if q == p)]
            if done:
                status = f"FAILED (part {', '.join(map(str, done))} accepted)"
    for word, note in suite.get("source_notes", {}).items():
        if word in source:
            log(f"  note: {note}")
    log(f"  -> {passed}/{len(results)} passed  [{status}]  total {total_time:.2f}s")
    return passed, len(results), status


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("problem", nargs="?", help="problem number (e.g. 1) or folder name; omit to run all")
    ap.add_argument("--samples", action="store_true", help="run only the README examples")
    ap.add_argument("--part", type=int, help="run only the tests for this part")
    ap.add_argument("--reveal", action="store_true", help="show details of failing hidden tests")
    ap.add_argument("--time-limit", type=float, default=DEFAULT_TIME_LIMIT,
                    help=f"seconds per test, 0 = none (default {DEFAULT_TIME_LIMIT:g})")
    ap.add_argument("--solution", help=argparse.SUPPRESS)  # judge another file (used for the reference)
    a = ap.parse_args()

    if a.problem:
        _, _, status = judge(resolve(a.problem), a.samples, a.part, a.reveal, a.time_limit,
                             solution_path=a.solution)
        sys.exit(0 if status == "ACCEPTED" else 1)

    board = [(d, *judge(d, a.samples, a.part, a.reveal, a.time_limit, quiet=True,
                        solution_path=a.solution)) for d in problem_dirs()]
    print()
    for d, p, t, s in board:
        print(f"  {d:<34} {p:>3}/{t:<3} {s}")
    print(f"\n  solved {sum(s == 'ACCEPTED' for *_, s in board)}/{len(board)}")


if __name__ == "__main__":
    main()
