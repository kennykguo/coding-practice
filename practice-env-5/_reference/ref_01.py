"""Reference: bounded blocking queue with close(). One Condition guards all state."""
import threading
from collections import deque


class BoundedQueue:
    def __init__(self, capacity):
        self._cap = capacity
        self._items = deque()
        self._closed = False
        self._cv = threading.Condition()          # one lock, one wait set for "not full" and "not empty"

    def put(self, item):
        with self._cv:
            while len(self._items) >= self._cap and not self._closed:   # while, not if: re-check after wake-up
                self._cv.wait()
            if self._closed:
                return False
            self._items.append(item)
            self._cv.notify_all()                 # a getter may be waiting
            return True

    def get(self):
        with self._cv:
            while not self._items and not self._closed:
                self._cv.wait()
            if not self._items:                   # closed and drained
                return None
            item = self._items.popleft()
            self._cv.notify_all()                 # a putter may be waiting
            return item

    def close(self):
        with self._cv:
            self._closed = True
            self._cv.notify_all()                 # wake every blocked thread so it can see the flag
