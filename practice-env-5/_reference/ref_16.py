"""Reference: periodic jobs on ONE worker thread. A min-heap of deadlines and a Condition with a timed wait."""
import heapq
import threading
import time


class TimerScheduler:
    def __init__(self):
        self._cv = threading.Condition()          # guards everything below
        self._heap = []                           # (due time, job id); can hold cancelled jobs
        self._jobs = {}                           # job id -> (period, fn); the truth about what is active
        self._next_id = 0
        self._closed = False
        self._worker = threading.Thread(target=self._run)
        self._worker.start()                      # start last: all state is ready

    def schedule(self, fn, hz):
        period = 1.0 / hz
        with self._cv:
            if self._closed:
                raise RuntimeError("closed")
            job_id = self._next_id
            self._next_id += 1
            self._jobs[job_id] = (period, fn)
            heapq.heappush(self._heap, (time.monotonic() + period, job_id))
            self._cv.notify()                     # the new job can be due before the current sleep ends
            return job_id

    def cancel(self, job_id):
        with self._cv:                            # lazy delete: the heap entry is dropped when it comes up
            return self._jobs.pop(job_id, None) is not None

    def close(self):
        with self._cv:
            self._closed = True
            self._jobs.clear()
            self._cv.notify()
        self._worker.join()                       # join with the lock released

    def _run(self):
        while True:
            with self._cv:
                while True:
                    if self._closed:
                        return
                    while self._heap and self._heap[0][1] not in self._jobs:
                        heapq.heappop(self._heap)             # cancelled
                    if not self._heap:
                        self._cv.wait()                       # nothing to do: sleep until schedule or close
                        continue
                    delay = self._heap[0][0] - time.monotonic()
                    if delay <= 0:
                        break
                    self._cv.wait(delay)                      # timeout, new job, or close: look again
                due, job_id = heapq.heappop(self._heap)
                period, fn = self._jobs[job_id]
            try:
                fn()                                          # no lock held during the user's code
            except Exception:
                pass
            with self._cv:
                if job_id in self._jobs:                      # not cancelled during the call
                    now = time.monotonic()
                    due += period
                    if due <= now:                            # late: skip the slots that were missed
                        due += (int((now - due) / period) + 1) * period
                    heapq.heappush(self._heap, (due, job_id))
