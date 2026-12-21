"""Reference: fixed-size ring buffer that keeps the newest items. One array, a head index and a count."""
import threading


class RingBuffer:
    def __init__(self, capacity):
        self._buf = [None] * capacity             # allocated one time
        self._cap = capacity
        self._head = 0                            # index of the oldest item
        self._count = 0
        self._closed = False
        self.dropped = 0
        self._cv = threading.Condition()

    def push(self, item):
        with self._cv:
            if self._closed:
                return False
            if self._count == self._cap:          # full: write over the oldest item
                self._buf[self._head] = item
                self._head = (self._head + 1) % self._cap
                self.dropped += 1
            else:
                self._buf[(self._head + self._count) % self._cap] = item
                self._count += 1
            self._cv.notify()
            return True

    def pop(self):
        with self._cv:
            while self._count == 0 and not self._closed:
                self._cv.wait()
            if self._count == 0:
                return None
            item = self._buf[self._head]
            self._buf[self._head] = None          # drop the reference so the item can be freed
            self._head = (self._head + 1) % self._cap
            self._count -= 1
            return item

    def snapshot(self):
        with self._cv:
            return [self._buf[(self._head + i) % self._cap] for i in range(self._count)]

    def close(self):
        with self._cv:
            self._closed = True
            self._cv.notify_all()
