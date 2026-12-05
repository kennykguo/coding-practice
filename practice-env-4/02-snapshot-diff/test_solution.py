"""Your tests. Plain functions named test_*, plain assert, no arguments.

  python3 test_solution.py        # runs every test_* function below

Build real files with tempfile.TemporaryDirectory(). Nothing is provided on purpose.
"""
from solution import snapshot, diff_snapshots, find_renames


if __name__ == "__main__":
    for name, fn in list(globals().items()):
        if name.startswith("test_") and callable(fn):
            fn()
            print("ok  ", name)
