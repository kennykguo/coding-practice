import threading
from collections import deque


class Future:
    def done(self):
        raise NotImplementedError

    def result(self):
        raise NotImplementedError


class ThreadPool:
    def __init__(self, num_workers):
        raise NotImplementedError

    def submit(self, fn, *args):
        raise NotImplementedError

    def shutdown(self):
        raise NotImplementedError


if __name__ == "__main__":
    # Write your own checks here first. Then run: python3 ../check.py 17
    pass
