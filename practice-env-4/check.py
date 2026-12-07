"""
After-the-rep checker for practice-env-4. Nothing like this exists in the real session:
run it only when the timer has stopped.

  python3 check.py 01            # one problem (number or folder name)
  python3 check.py               # scoreboard for every problem
  python3 check.py 01 --reveal   # also show why a hidden check failed and which seeded bugs got past your tests

It grades two things:
  1. your solution.py against hidden checks, by part;
  2. your test_solution.py: it must pass on your code and on the reference, and it should FAIL
     on each seeded bug (a copy of the reference with one mistake in it).
"""
import argparse
import importlib.util
import os
import shutil
import signal
import subprocess
import sys
import tempfile
import traceback

ROOT = os.path.dirname(os.path.abspath(__file__))
REF = os.path.join(ROOT, "_reference")
sys.path.insert(0, REF)
TIME_LIMIT = 20          # seconds per hidden check
TEST_TIME_LIMIT = 60     # seconds per run of your test file


def problem_dirs():
    return sorted(d for d in os.listdir(ROOT) if d[:2].isdigit() and os.path.isdir(os.path.join(ROOT, d)))


def resolve(arg):
    hits = [d for d in problem_dirs() if d == arg.strip("/") or d.startswith(arg.zfill(2) + "-")]
    if len(hits) != 1:
        sys.exit(f"No problem matches {arg!r}. Choices: {', '.join(problem_dirs())}")
    return hits[0]


def solution_path(folder):
    """solution.py, or solution/__init__.py when the solution is a package."""
    single = os.path.join(ROOT, folder, "solution.py")
    package = os.path.join(ROOT, folder, "solution", "__init__.py")
    return package if os.path.exists(package) and not os.path.exists(single) else single


def load(path, name):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


class _Timeout(Exception):
    pass


def _alarm(signum, frame):
    raise _Timeout()


def run_hidden(folder, reveal):
    """-> {part: (passed, total)}; prints the failing checks."""
    import checks
    path = solution_path(folder)
    try:
        mod = load(path, f"solution_{folder[:2]}")
    except Exception:
        print("  your solution does not import:\n" + traceback.format_exc(limit=-1))
        return {}
    score, started = {}, False
    signal.signal(signal.SIGALRM, _alarm)
    for part, desc, fn in checks.CHECKS[folder[:2]](mod):
        ok, why = False, ""
        signal.alarm(TIME_LIMIT)
        try:
            fn()
            ok = started = True
        except NotImplementedError:
            why = "not implemented"
        except _Timeout:
            started, why = True, f"no result after {TIME_LIMIT} s"
        except RecursionError:
            started, why = True, "RecursionError"
        except BaseException as e:   # noqa: BLE001  (a solution may raise anything)
            started = True
            why = f"{type(e).__name__}: {e}"[:300]
        finally:
            signal.alarm(0)
        passed, total = score.get(part, (0, 0))
        score[part] = (passed + ok, total + 1)
        if not ok and why != "not implemented":
            print(f"  FAIL part {part}: {desc}" + (f"\n         {why}" if reveal else ""))
    if not started:
        return {}
    return score


def _run_tests(test_file, solution_source):
    """Run a copy of the test file next to the given solution. -> (exit code, tail of output)."""
    with tempfile.TemporaryDirectory() as tmp:
        shutil.copy(test_file, os.path.join(tmp, "test_solution.py"))
        with open(os.path.join(tmp, "solution.py"), "w") as f:
            f.write(solution_source)
        try:
            p = subprocess.run([sys.executable, "test_solution.py"], cwd=tmp, capture_output=True,
                               text=True, timeout=TEST_TIME_LIMIT)
        except subprocess.TimeoutExpired:
            return 1, f"no result after {TEST_TIME_LIMIT} s"
        return p.returncode, (p.stdout + p.stderr).strip()[-600:]


def run_test_grading(folder, reveal):
    """-> (caught, total) or None when there are no tests to grade."""
    test_file = os.path.join(ROOT, folder, "test_solution.py")
    with open(test_file) as f:
        count = sum(line.startswith("def test_") for line in f)
    if count == 0:
        print("  Your tests: none yet. Writing them is part of the exercise.")
        return None
    with open(solution_path(folder)) as f:
        mine = f.read()
    ref_mod = load(os.path.join(REF, f"ref_{folder[:2]}.py"), f"ref_{folder[:2]}")
    with open(ref_mod.__file__) as f:
        ref = f.read()
    code, out = _run_tests(test_file, mine)
    print(f"  Your tests: {count} test function(s). On your code: {'pass' if code == 0 else 'FAIL'}")
    code, out = _run_tests(test_file, ref)
    if code != 0:
        print("  Your tests FAIL on the reference solution. A test asserts something the README does not")
        print("  promise (for example an exact directory digest), or it needs a part the stub does not have.")
        print("    " + out.replace("\n", "\n    "))
        return None
    missed = []
    for bug in ref_mod.BUGS:
        code, _ = _run_tests(test_file, ref.replace("BUG = None", f"BUG = {bug!r}", 1))
        if code == 0:
            missed.append(bug)
    total = len(ref_mod.BUGS)
    print(f"  Your tests caught {total - len(missed)} of {total} seeded bugs.")
    if missed:
        print("    got past your tests: " + (", ".join(missed) if reveal else "(--reveal to list them)"))
    return total - len(missed), total


def check(folder, reveal=False, quiet=False):
    if not quiet:
        print(f"\n{folder}")
    devnull = open(os.devnull, "w")
    real = sys.stdout
    if quiet:
        sys.stdout = devnull
    try:
        score = run_hidden(folder, reveal)
        tests = run_test_grading(folder, reveal) if score else None
    finally:
        sys.stdout = real
        devnull.close()
    if not score:
        summary = "not started"
    else:
        summary = "   ".join(f"part {p}: {a}/{b}" for p, (a, b) in sorted(score.items()))
    if tests:
        summary += f"   tests: {tests[0]}/{tests[1]} bugs caught"
    elif score:
        summary += "   tests: none graded"
    if not quiet:
        print(f"  {summary}")
        if score and all(a == b for p, (a, b) in score.items() if p <= 2):
            print("  Parts 1 and 2 pass every hidden check.")
    return summary


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("problem", nargs="?")
    ap.add_argument("--reveal", action="store_true")
    a = ap.parse_args()
    if a.problem:
        check(resolve(a.problem), a.reveal)
    else:
        for folder in problem_dirs():
            print(f"{folder:28} {check(folder, quiet=True)}")


if __name__ == "__main__":
    main()
