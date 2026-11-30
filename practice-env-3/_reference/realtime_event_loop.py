"""Real-clock version of problem 01, with a worker pool. SPOILER for the 01 follow-up questions.

Design answers it shows:
- One dispatcher thread sleeps on a Condition until the next due time. register() and stop() call
  notify(), so a new event that is due sooner wakes it early.
- Callbacks run on a ThreadPoolExecutor, so a slow callback does not delay the others.
- An event is put back in the heap only after its callback returns. So one event never runs on two
  threads at the same time.
- Fixed-rate schedule (next = due + period). After an overrun, missed runs are skipped, not run back to
  back, and the next run is never in the past.
- A callback that raises is dropped; the loop keeps running.

Run it: python3 realtime_event_loop.py   (about half a second)
"""
import heapq
import itertools
import threading
import time
from concurrent.futures import ThreadPoolExecutor


class RealTimeEventLoop:
    def __init__(self, workers=4, clock=time.monotonic):
        self._clock = clock
        self._heap = []            # (due_time, event_id)
        self._active = {}          # event_id -> (period, callback)
        self._ids = itertools.count()
        self._cv = threading.Condition()
        self._stopped = False
        self._pool = ThreadPoolExecutor(workers)
        self._dispatcher = threading.Thread(target=self._dispatch, daemon=True)
        self._dispatcher.start()

    def register(self, delay, period, callback):
        with self._cv:
            event_id = next(self._ids)
            self._active[event_id] = (period, callback)
            heapq.heappush(self._heap, (self._clock() + delay, event_id))
            self._cv.notify()      # the dispatcher may be asleep until a later due time
            return event_id

    def cancel(self, event_id):
        with self._cv:
            return self._active.pop(event_id, None) is not None

    def stop(self):
        with self._cv:
            self._stopped = True
            self._cv.notify()
        self._dispatcher.join()
        self._pool.shutdown(wait=True)

    def _dispatch(self):
        with self._cv:
            while not self._stopped:
                if not self._heap:
                    self._cv.wait()
                    continue
                due, event_id = self._heap[0]
                now = self._clock()
                if due > now:
                    self._cv.wait(timeout=due - now)   # can wake early: re-check from the top
                    continue
                heapq.heappop(self._heap)
                if event_id not in self._active:      # cancelled (lazy deletion)
                    continue
                period, callback = self._active[event_id]
                self._pool.submit(self._run, event_id, due, period, callback)

    def _run(self, event_id, due, period, callback):
        try:
            again = callback(due)
        except Exception:
            again = False
        with self._cv:
            if event_id not in self._active:          # cancelled while it ran
                return
            if not again:
                del self._active[event_id]
                return
            next_due = due + period
            now = self._clock()
            if next_due < now:                        # overrun: skip the runs we missed
                next_due += ((now - next_due) // period + 1) * period
            heapq.heappush(self._heap, (next_due, event_id))
            self._cv.notify()


if __name__ == "__main__":
    start = time.monotonic()
    loop = RealTimeEventLoop()
    counts = {"fast": 0, "slow": 0}

    def fast(due):
        counts["fast"] += 1
        return counts["fast"] < 5

    def slow(due):                 # takes longer than its period: missed runs are skipped
        counts["slow"] += 1
        time.sleep(0.12)
        return True

    loop.register(0.20, 0.05, fast)
    loop.register(0.00, 0.05, slow)
    time.sleep(0.5)
    loop.stop()
    print(f"after {time.monotonic() - start:.2f}s: fast ran {counts['fast']} times (stops at 5), "
          f"slow ran {counts['slow']} times (period 0.05 s, takes 0.12 s)")
