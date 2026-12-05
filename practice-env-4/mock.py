"""
40-minute rep timer for practice-env-4.

  python3 mock.py 01                # timed rep, then the checker
  python3 mock.py 01 --minutes 30
  python3 mock.py 01 --no-change    # without the mid-rep change request

Press Enter each time a part passes YOUR OWN tests. After Part 1 the timer gives you one change
request, the way an interviewer would. Restate it aloud, add a test for it, then make the change.
The hidden checks do not cover the change request: your own test is the only proof.
Ctrl-C stops early. The checker runs at the end either way.
"""
import argparse
import os
import random
import threading
import time

import check

# Each change keeps the old behaviour as the default, so the hidden checks still apply.
CHANGES = {
    "01": [
        "build(path, ignore=()) : skip every entry whose NAME is in `ignore`, at any depth (think '.git').",
        "get_hash should accept sloppy paths: 'docs/', '/docs', 'docs//deep' all mean the same as the clean form.",
        "build(path, follow_symlinks=False) : when True, hash a symlinked FILE as its target's bytes. Directory links stay skipped.",
    ],
    "02": [
        "snapshot(root, ignore=()) : skip every file or directory whose NAME is in `ignore`, at any depth.",
        "snapshot(root, algorithm='sha256') : accept any name hashlib.new() knows, for example 'md5'.",
        "diff_snapshots: add a fourth key, 'unchanged', with the sorted paths whose digests match.",
    ],
    "03": [
        "over_threshold(tree, limit, top=None) : when `top` is a number, return only the first `top` rows.",
        "build_tree(root, ignore=()) : skip every entry whose NAME is in `ignore`, at any depth.",
        "Add file_counts(tree) : path -> number of files under that directory, at every depth. Root is ''.",
    ],
    "04": [
        "flatten(obj, max_depth=None) : containers deeper than max_depth are returned as leaves. flatten(x, 0) == [x].",
        "rebuild(obj, leaves, strict=True) : with strict=False, extra leaves are ignored instead of an error.",
        "Add map_leaves(obj, fn) : the same shape with fn applied to every leaf.",
    ],
    "05": [
        "Add count(value) : how many keys hold this value right now. It must respect open transactions.",
        "Add depth() : the number of open transactions.",
        "Add keys() : the sorted list of keys that exist right now.",
    ],
}

MARKS = [  # (share of the total time, alert)
    (0.10, "You should be past clarifying: one example by hand, decisions stated. Start Part 1."),
    (0.45, "Part 1 should be running against your own tests by now."),
    (0.80, "Part 2 should be running by now. If it is not, cut scope and say so."),
    (0.925, "Three minutes. Stop adding code. Run everything once more and say what is left."),
]


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("problem")
    ap.add_argument("--minutes", type=float, default=40)
    ap.add_argument("--no-change", action="store_true")
    a = ap.parse_args()

    folder = check.resolve(a.problem)
    total = a.minutes * 60
    start = time.monotonic()
    stop = threading.Event()

    def elapsed():
        return f"[{(time.monotonic() - start) / 60:4.1f} min]"

    def alerts():
        for share, text in MARKS:
            if stop.wait(max(0, start + total * share - time.monotonic())):
                return
            print(f"\a\n{elapsed()} {text}", flush=True)
        if not stop.wait(max(0, start + total - time.monotonic())):
            print(f"\a\n{elapsed()} TIME. Stop typing. Press Enter until the checker runs.", flush=True)

    print(f"\nRep: {folder}   ({a.minutes:g} min)")
    print(f"  spec:   {os.path.join(check.ROOT, folder, 'README.md')}  (stop before 'Decisions')")
    print(f"  code:   {os.path.join(check.ROOT, folder, 'solution.py')}")
    print(f"  tests:  {os.path.join(check.ROOT, folder, 'test_solution.py')}")
    print("  Autocomplete and AI off. Talk aloud. Run Part 1 before you start Part 2.\n")
    threading.Thread(target=alerts, daemon=True).start()
    try:
        input("Press Enter when Part 1 passes your own tests. ")
        print(f"{elapsed()} Part 1 done.")
        if not a.no_change:
            print("\n  CHANGE REQUEST: " + random.choice(CHANGES[folder[:2]]))
            print("  Restate it aloud. Add a test. Make the change. Then go on.\n")
        input("Press Enter when Part 2 passes your own tests. ")
        print(f"{elapsed()} Part 2 done. Part 3: code it if there is time, otherwise explain it aloud.")
        input("Press Enter when you are finished. ")
    except (KeyboardInterrupt, EOFError):
        print()
    stop.set()
    print(f"{elapsed()} Stopped.")
    check.check(folder)


if __name__ == "__main__":
    main()
