"""
Mock timer for practice-env-5.

  python3 mock.py 3            # 45 minutes on problem 03, then the checker
  python3 mock.py 2 6          # two rounds with no break (90 minutes), as in a two-part live screen
  python3 mock.py 3 --minutes 30

Ctrl-C ends the current round early. The checker runs after each round.
"""
import argparse
import os
import subprocess
import sys
import time

import check

PHASES = [  # (share of 45 minutes, what to do)
    (7, "CLARIFY  Say the problem again in your words. Ask the 'Clarify first' questions. Name the shared "
        "state, the lock that guards it, and what each thread waits for."),
    (23, "IMPLEMENT  Talk while you type. A simple correct version first."),
    (10, "TEST  Write and run your own cases: empty, one item, the blocking case, shutdown."),
    (5, "EXPLAIN  Complexity or timing limits. Answer one follow-up from the README."),
]


def round_(num, minutes):
    folder = check.FOLDERS[num]
    print(f"\nMock: {folder}   ({minutes:g} min)")
    print(f"  problem:  {os.path.join(check.ROOT, folder, 'README.md')}")
    print(f"  code:     {os.path.join(check.ROOT, folder, 'solution.py')}")
    print("  No AI tools and no reference solutions. Say so if you open the Python docs.\n")
    start = time.monotonic()
    try:
        for share, text in PHASES:
            seconds = minutes * 60 * share / 45
            print(f"\a[{(time.monotonic() - start) / 60:4.1f} min] {text}  ({seconds / 60:.0f} min)", flush=True)
            end = time.monotonic() + seconds
            while time.monotonic() < end:
                time.sleep(min(30, end - time.monotonic()))
        print(f"\a\nTime. {minutes:g} minutes are up.")
    except KeyboardInterrupt:
        print(f"\nStopped after {(time.monotonic() - start) / 60:.1f} min.")
    subprocess.run([sys.executable, os.path.join(check.ROOT, "check.py"), str(num)])


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("problems", nargs="+", type=int)
    ap.add_argument("--minutes", type=float, default=45)
    a = ap.parse_args()
    for num in a.problems:
        round_(num, a.minutes)


if __name__ == "__main__":
    main()
