import threading
import time


class JobScheduler:
    def __init__(self):
        raise NotImplementedError

    def schedule(self, fn, hz):
        raise NotImplementedError

    def deschedule(self, job_id):
        raise NotImplementedError

    def shutdown(self):
        raise NotImplementedError


if __name__ == "__main__":
    # Write your own checks here first. Then run: python3 ../check.py 3
    pass
