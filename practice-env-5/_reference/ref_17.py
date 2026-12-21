"""Reference: thread pool with futures. A shared task queue guarded by one Condition."""
import threading
from collections import deque


class Future:
    def __init__(self):
        self._cv = threading.Condition()
        self._done = False
        self._value = None
        self._error = None

    def _finish(self, value, error):
        with self._cv:
            self._value, self._error, self._done = value, error, True
            self._cv.notify_all()                 # many threads can wait for one result

    def done(self):
        with self._cv:
            return self._done

    def result(self):
        with self._cv:
            while not self._done:
                self._cv.wait()
            if self._error is not None:
                raise self._error
            return self._value


class ThreadPool:
    def __init__(self, num_workers):
        self._cv = threading.Condition()          # guards _tasks and _closed
        self._tasks = deque()
        self._closed = False
        self._workers = [threading.Thread(target=self._work) for _ in range(num_workers)]
        for t in self._workers:
            t.start()

    def submit(self, fn, *args):
        future = Future()
        with self._cv:
            if self._closed:
                raise RuntimeError("pool is shut down")
            self._tasks.append((future, fn, args))
            self._cv.notify()                     # one task, one worker
        return future

    def _work(self):
        while True:
            with self._cv:
                while not self._tasks and not self._closed:
                    self._cv.wait()
                if not self._tasks:               # closed and drained
                    return
                future, fn, args = self._tasks.popleft()
            try:
                value = fn(*args)                 # outside the lock
            except BaseException as e:
                future._finish(None, e)           # the error goes to the caller; the worker lives
            else:
                future._finish(value, None)

    def shutdown(self):
        with self._cv:
            self._closed = True
            self._cv.notify_all()                 # wake every idle worker
        for t in self._workers:
            t.join()
