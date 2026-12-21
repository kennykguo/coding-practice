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

        self.lock = Lock()
        self.cv = Condition(self.lock)

        self.closed = False
        self.worker = Thread(target = self.check_and_run)
        self.worker.start() # ALWAYS START THE WORKER LAST.


    def check_and_run(self):
        while True:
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
                        self.heap[0][2]() # call the function
                        item = heapq.heappop(self.heap)
                        new_item = (monotonic() + 1/item[3], item[1], item[2], item[3])

                        heapq.heappush(self.heap, new_item)

                    else:
                        self.cv.wait(self.heap[0][0] - current_time)



    def schedule(self, fn, hz: float) -> int:
        with self.cv:
            next_time = monotonic()
            heapq.heappush(self.heap, (next_time + 1/hz, self.cur_id, fn, hz)) # next deadline
            prev = self.cur_id
            self.cur_id +=1

            # schedule the entry onto the heap
            # wake up the worker, worker thread handles
            self.cv.notify_all()
            return prev

    def cancel(self, job_id: int) -> bool:
        with self.cv:
            for i,item in enumerate(self.heap):
                if item[1] == job_id:
                    self.heap.pop(i)
                    heapq.heapify(self.heap)
                    return True
            return False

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
