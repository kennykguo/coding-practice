import threading


class RingBuffer:
    def __init__(self, capacity):
        self.dropped = 0
        raise NotImplementedError

    def push(self, item):
        raise NotImplementedError

    def pop(self):
        raise NotImplementedError

    def snapshot(self):
        raise NotImplementedError

    def close(self):
        raise NotImplementedError


if __name__ == "__main__":
    # Write your own checks here first. Then run: python3 ../check.py 18
    pass
