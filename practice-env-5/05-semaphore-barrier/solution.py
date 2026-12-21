import threading


class Semaphore:
    def __init__(self, n):
        raise NotImplementedError

    def acquire(self):
        raise NotImplementedError

    def release(self):
        raise NotImplementedError


class Barrier:
    def __init__(self, n):
        raise NotImplementedError

    def wait(self):
        raise NotImplementedError


if __name__ == "__main__":
    # Write your own checks here first. Then run: python3 ../check.py 5
    pass
