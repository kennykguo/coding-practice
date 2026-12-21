"""Reference: cache that computes each missing key one time, also when many threads ask together."""
import threading


class Cache:
    def __init__(self, compute):
        self._compute = compute
        self._data = {}
        self._in_flight = set()                   # keys that a thread is computing now
        self._cv = threading.Condition()          # guards _data and _in_flight

    def get(self, key):
        with self._cv:
            while True:
                if key in self._data:             # "in", not "if value": 0 and None are valid values
                    return self._data[key]
                if key not in self._in_flight:
                    self._in_flight.add(key)      # this thread will compute
                    break
                self._cv.wait()                   # another thread computes this key: wait for it
        try:
            value = self._compute(key)            # slow call, with no lock held
        except BaseException:
            with self._cv:
                self._in_flight.discard(key)
                self._cv.notify_all()             # a waiter will try again
            raise
        with self._cv:
            self._data[key] = value
            self._in_flight.discard(key)
            self._cv.notify_all()
        return value
