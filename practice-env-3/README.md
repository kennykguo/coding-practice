# practice-env-3 · Coding screen prep (Python)

Prep for a 45-minute live coding screen in a shared online editor, in Python, for a software engineering role
on performance tools. Screen date: Thursday, December 3, 2026.

## What has been asked (public reports)

| Report | Weight |
|--------|--------|
| A 2026 software-engineer candidate had a live coding screen: implement an **event loop** that accepts new events, runs each one on its own period, and uses the callback's return value to decide if it runs again. | Highest: same format as this screen → **01** |
| An interview-report site lists **Event Loop, Hash Cache, File IO, XOR** as phone-screen topics (9 candidates). The full prompts are behind a login. | Topics only → **01, 02, 03, 09** are practice versions |
| An embedded-SWE candidate copied data with **DMA** across write streams and destination regions of different sizes. | Adjacent role → **05** |
| A question bank lists an event loop with a **thread pool**, and a quadtree point query. | Lower confidence. Prepare the thread-pool follow-up aloud (01). Skip quadtrees. |

Nothing public is specific to this team. The best bet is a small systems component that
you build, test and explain in 45 minutes. So the core set is components, not puzzles.

## Plan

| Day | Problem | Time |
|-----|---------|------|
| Mon | **01** Periodic event loop | 45 min |
| Mon | **02** LRU cache | 35 min |
| Tue | **03** Buffered file reader | 35 min |
| Tue | **04** Single-threaded CPU | 40 min |
| Wed | **05** DMA transfer planner, as a timed mock: `python3 mock.py 05` | 45 min |
| Wed | Rebuild **01** in a blank file from memory, then answer its follow-ups aloud | 40 min |

If time is short, do 01, 02 and 03 (1 h 55 min): they cover the best-supported topics.
06 to 09 are optional. Use one of them for an unseen mock: `python3 mock.py` picks one you haven't started.

## Problems

| # | Problem | Signature | Why it's here |
|---|---------|-----------|---------------|
| 01 | [Periodic Event Loop](01-periodic-event-loop/README.md) | `EventLoop.register / run_until / cancel` | Reported screen |
| 02 | [LRU Cache](02-lru-cache/README.md) | `LRUCache.get / put` | "Hash Cache" topic |
| 03 | [Buffered File Reader](03-buffered-file-reader/README.md) | `BufferedReader.read / read_line` | "File IO" topic |
| 04 | [Single-Threaded CPU](04-single-threaded-cpu/README.md) | `get_order(tasks)` | Clock + heap of ready work |
| 05 | [DMA Transfer Planner](05-dma-transfer-planner/README.md) | `plan_transfers(src, dst, max_burst)` | Reported DMA question |
| 06 | [Kernel Busy Time](06-kernel-busy-time/README.md) | `busy_time(intervals)` | Optional warm-up (merge intervals) |
| 07 | [Exclusive Time of Functions](07-exclusive-time-of-functions/README.md) | `exclusive_time(n, logs)` | Optional, profiler core |
| 08 | [Merge Trace Streams](08-merge-trace-streams/README.md) | `merge_streams(streams)` | Optional, lazy k-way merge |
| 09 | [Count Subarrays With XOR k](09-xor-subarray-count/README.md) | `count_xor_subarrays(nums, k)` | Optional, "XOR" topic |

Each README has the rules, worked examples, constraints, the questions to ask first, and follow-ups to answer
aloud. Interviewers at a systems company tend to spend the last 10 minutes on the follow-ups.

## Workflow

```bash
cd practice-env-3/01-periodic-event-loop
# write your code in solution.py (keep the names), with quick checks under if __name__ == "__main__"
python3 solution.py
python3 test.py
```

- Verdicts: `PASS`, `WRONG ANSWER`, `RUNTIME ERROR`, `TIME LIMIT EXCEEDED` (10 s), `RULE BROKEN` (03, 08),
  `NOT IMPLEMENTED`, and `TOO SLOW`: every answer is right, but a test took over 1 s. The reference needs
  under 0.1 s per test.
- Failing README examples show input/expected/got. Failing hidden tests show only the verdict. Add
  `--reveal` once you want to see them.
- `--samples` runs only the README examples. `--part 1` skips the Part 2 tests (01, 03, 05).
- From `practice-env-3/`: `python3 judge.py 3` judges one problem, `python3 judge.py` prints a scoreboard.
- `python3 mock.py [NN]` runs a 45-minute mock with phase alerts, then the judge.
- `_reference/` has the solutions and the test generator. Spoilers.

## In the 45 minutes

| Minutes | Do |
|---------|----|
| 0-5 | Restate the problem. Ask the "Clarify first" questions. Work one example by hand. |
| 5-30 | Write a simple correct version first. Talk while you type. Name the data structure and why. |
| 30-40 | Run the example. Then edge cases: empty input, ties, one element, a boundary value. |
| 40-45 | Time and space complexity. Then the follow-up. Know what you'd change, even if you don't code it. |

- A language reference (Python docs) is allowed if you tell the interviewer first. Ask before you open it.
- Before you debug, say what you think is wrong. Add one `print`, not ten.

### Python you should be able to type without looking

```python
import heapq                                   # min-heap of tuples; put the tie-breaker second
heap = []; heapq.heappush(heap, (due, event_id)); due, event_id = heapq.heappop(heap); heap[0]

from collections import deque, defaultdict, Counter, OrderedDict
od = OrderedDict(); od.move_to_end(key); od.popitem(last=False)   # LRU in four lines

import threading
cv = threading.Condition()
with cv:
    cv.wait(timeout=seconds)   # returns early on cv.notify()

def gen(stream):              # generators: lazy, one item at a time
    for item in stream:
        yield item
first = next(iterator, None)  # None at the end instead of StopIteration
```

## Intro call (Tue)

- Tell your profiler project story in 2 minutes. What question couldn't engineers answer? What data did your
  tool collect? Walk through one trace. What could someone conclude from it? Which part did you build?
- Ask: "For the coding screen, should I practice implementing a small systems component, or is there a
  particular algorithm or performance topic it usually covers?" If the answer changes the plan, change Wednesday.
