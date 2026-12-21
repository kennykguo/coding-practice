import threading
import time
from threading import Thread
import heapq
from time import monotonic
from threading import Lock, Condition

class TimerScheduler:
    def __init__(self):
        self.cur_id = 0
        self.heap = []
        self.active = set() # added: ids of jobs that are not cancelled

        self.lock = Lock()
        self.cv = Condition(self.lock)

        self.closed = False
        self.worker = Thread(target = self.check_and_run)
        self.worker.start() # ALWAYS START THE WORKER LAST.


    def check_and_run(self):
        while True:
            job = None # added: the job to run on this pass, if one is due
            with self.cv:
                if not self.heap: # nothing in heap, just continue sleeping
                    if self.closed: # shutdown
                        return

                    self.cv.wait() # sleep forever

                else:
                    # heap is not empty check is entry:
                    # if deadline is passed, call the function
                    # if deadline is not passed, then, continue waiting
                    current_time = monotonic()

                    if self.heap[0][0] <= current_time:
                        job = heapq.heappop(self.heap) # changed: only take the job here, run it below

                    else:
                        self.cv.wait(self.heap[0][0] - current_time)

            # the with block has ended, so the lock is free here
            if job is not None: # added
                try: # added: a job that fails must not kill the worker
                    job[2]() # moved: call the function without the lock
                except Exception as e: # added
                    print("job failed:", e) # added

                with self.cv: # added: take the lock again to put the job back
                    if job[1] in self.active and not self.closed: # added: skip if cancelled or closed while it ran
                        period = 1/job[3] # added
                        next_time = job[0] + period # changed: count from the old deadline, so no drift
                        while next_time <= monotonic(): # added: skip the runs we missed
                            next_time += period # added
                        heapq.heappush(self.heap, (next_time, job[1], job[2], job[3])) # moved


    def schedule(self, fn, hz: float) -> int:
        with self.cv:
            if self.closed: # added
                raise RuntimeError("scheduler is closed") # added

            next_time = monotonic()
            heapq.heappush(self.heap, (next_time + 1/hz, self.cur_id, fn, hz)) # next deadline
            prev = self.cur_id
            self.active.add(prev) # added
            self.cur_id +=1

            # schedule the entry onto the heap
            # wake up the worker, worker thread handles
            self.cv.notify_all()
            return prev

    def cancel(self, job_id: int) -> bool:
        with self.cv:
            if job_id not in self.active: # added: unknown or already cancelled
                return False # added
            self.active.remove(job_id) # added

            for i,item in enumerate(self.heap):
                if item[1] == job_id:
                    self.heap.pop(i)
                    heapq.heapify(self.heap)
                    return True
            return True # changed from False: the job is running now, so it is not in the heap

    def close(self) -> None:
        with self.cv:
            self.heap = []
            self.closed = True
            self.cv.notify_all()
        self.worker.join()



# ---- your tests ----
def say_a():
    print("a")

s = TimerScheduler()
a = s.schedule(say_a, 2) # at 0.0 s
time.sleep(1.2) # say_a runs at about 0.5 s and 1.0 s
s.cancel(a) # True
s.cancel(a) # False
s.close()
