"""Reference: periodic job scheduler. One thread per job; Event.wait(timeout) is a sleep you can interrupt."""
import threading
import time


class JobScheduler:
    def __init__(self):
        self._lock = threading.Lock()             # guards _jobs and _next_id
        self._jobs = {}                           # job id -> (stop event, thread)
        self._next_id = 0

    def schedule(self, fn, hz):
        stop = threading.Event()
        t = threading.Thread(target=self._run, args=(fn, 1.0 / hz, stop), daemon=True)
        with self._lock:
            job_id = self._next_id
            self._next_id += 1
            self._jobs[job_id] = (stop, t)
        t.start()
        return job_id

    def _run(self, fn, period, stop):
        due = time.monotonic() + period
        while not stop.wait(max(0.0, due - time.monotonic())):   # True means "stop was set"
            try:
                fn()                              # no lock is held during the user's code
            except Exception:
                pass                              # one bad run must not kill the job
            due += period                         # absolute deadlines: no drift

    def deschedule(self, job_id):
        with self._lock:
            job = self._jobs.pop(job_id, None)
        if job is None:
            return False
        job[0].set()                              # do not join here: the job can deschedule itself
        return True

    def shutdown(self):
        with self._lock:
            jobs = list(self._jobs.values())
            self._jobs.clear()
        for stop, _ in jobs:
            stop.set()
        for _, t in jobs:
            if t is not threading.current_thread():
                t.join()
