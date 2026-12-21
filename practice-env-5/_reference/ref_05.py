"""Reference: counting semaphore and reusable barrier, built from a Condition only."""
import threading


class Semaphore:
    def __init__(self, n):
        self._n = n
        self._cv = threading.Condition()

    def acquire(self):
        with self._cv:
            while self._n == 0:
                self._cv.wait()
            self._n -= 1

    def release(self):
        with self._cv:
            self._n += 1
            self._cv.notify()                     # one permit, one waiter


class Barrier:
    def __init__(self, n):
        self._n = n
        self._count = 0
        self._gen = 0                             # generation number: which group a waiter belongs to
        self._cv = threading.Condition()

    def wait(self):
        with self._cv:
            gen = self._gen
            self._count += 1
            if self._count == self._n:
                self._gen += 1                    # release this group; later arrivals start a new one
                self._count = 0
                self._cv.notify_all()
            else:
                while gen == self._gen:           # "count == n" is the wrong test: count is reset to 0
                    self._cv.wait()
