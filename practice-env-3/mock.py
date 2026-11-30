"""
Mock-interview timer for practice-env-3.

  python3 mock.py               # a problem you have not started yet, picked at random
  python3 mock.py 07            # a problem you choose
  python3 mock.py 07 --minutes 30

Phases (scaled to --minutes): 5 clarify + example, 25 implement, 10 test, 5 complexity + follow-ups.
Ctrl-C stops the timer early. Either way, the judge runs at the end.
"""
import argparse
import os
import random
import sys
import time

import judge

PHASES = [  # (share of the total time, what to do)
    (5, "CLARIFY  Read the README once. Ask your questions out loud. Work one example by hand."),
    (25, "IMPLEMENT  Talk while you type. Get a simple correct version first."),
    (10, "TEST  Run the README examples yourself, then edge cases. Then: python3 test.py"),
    (5, "EXPLAIN  State time and space complexity. Answer one follow-up from the README."),
]


def pick_problem():
    fresh = [d for d in judge.problem_dirs()
             if judge.judge(d, samples_only=True, quiet=True)[2] == "not attempted"]
    if not fresh:
        sys.exit("Every problem has been started. Choose one: python3 mock.py 07")
    return random.choice(fresh)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("problem", nargs="?")
    ap.add_argument("--minutes", type=float, default=45)
    a = ap.parse_args()

    folder = judge.resolve(a.problem) if a.problem else pick_problem()
    total = a.minutes * 60
    print(f"\nMock: {folder}   ({a.minutes:g} min)")
    print(f"  problem:  {os.path.join(judge.ROOT, folder, 'README.md')}")
    print(f"  code:     {os.path.join(judge.ROOT, folder, 'solution.py')}")
    print("  No AI and no solutions. A Python docs tab is fine if you'd tell the interviewer.\n")

    start = time.monotonic()
    try:
        for share, text in PHASES:
            seconds = total * share / 45
            print(f"\a[{(time.monotonic() - start) / 60:4.1f} min] {text}  ({seconds / 60:g} min)", flush=True)
            end = time.monotonic() + seconds
            while time.monotonic() < end:
                time.sleep(min(30, end - time.monotonic()))
        print(f"\a\nTime. {a.minutes:g} minutes are up.")
    except KeyboardInterrupt:
        print(f"\nStopped after {(time.monotonic() - start) / 60:.1f} min.")
    judge.judge(folder)


if __name__ == "__main__":
    main()
