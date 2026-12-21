import threading
# bounded queue
# need a deque
# two conditions
from threading import Condition, Lock, Thread
from collections import deque

class BoundedQueue:
    def __init__(self, capacity: int):
        self.lock = Lock()
        self.not_full = Condition(self.lock)
        self.not_empty = Condition(self.lock)
        self.capacity = capacity # total length
        self.closed = False
        self.q = deque([])

    def put(self, item) -> bool:
        with self.not_empty:
            while(len(self.q) == self.capacity or self.closed): # full
                if self.closed:
                    return False

                self.not_full.wait()
            
            # not full now
            if self.closed:
                return False
            
            self.q.append(item)
            self.not_empty.notify()
            
        return True

    def get(self):
        with self.not_full:
            while (len(self.q) == 0 and not self.closed): # empty
#                 if self.closed and len(self.q) == 0:
#                     return None
#                 elif self.closed and len(self.q) != 0:
#                     item = self.q.popleft()
#                     return item
                
                self.not_empty.wait()

            if len(self.q) == 0:
                return None
            
            item = self.q.popleft()
            self.not_full.notify()
            return item
        

    def close(self) -> None:
        with self.lock:
            self.closed = True
            self.not_empty.notify_all()
            self.not_full.notify_all()


# ---- your tests ----
# writing my own tests

# test #1
q = BoundedQueue(4)
threads = []
for i in range(5):
    t = Thread(target = q.put, args = (i,))
    threads.append(t)
    t.start()
        
t = Thread(target = q.get)
t.start()

for thread in threads:
    thread.join()
    
# test #2
q2 = BoundedQueue(4)
threads = []
for i in range(7):
    t = Thread(target = q2.put, args = (i,))
    threads.append(t)
    t.start()
        
q2.close()

for thread in threads:
    thread.join()


print(q.q)
