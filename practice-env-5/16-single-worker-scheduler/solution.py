import heapq
import threading
import time


class TimerScheduler:
    def __init__(self):
        raise NotImplementedError

    def schedule(self, fn, hz):
        raise NotImplementedError

    def cancel(self, job_id):
        raise NotImplementedError

    def close(self):
        raise NotImplementedError


if __name__ == "__main__":
    # Write your own checks here first. Then run: python3 ../check.py 16
    pass
