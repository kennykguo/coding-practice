import threading
import time

from time import monotonic
from threading import Thread

def play(player, fps=25, buffer_size=8):
    player_lock = Lock()
    
    start = monotonic()
    counter = 0
    
    def reader():
        with player_lock:
            cur = player.read()
        while cur is not None: # changed: this loop is outside the lock now
            q.put(cur) # read from the player, add to queue
            with player_lock: # added: hold the lock only while reading
                cur = player.read()
        q.put(None) # tell the consumer that no more frames exist
    
        
    
    q = BoundedQueue(buffer_size) # queue of buffer size
    producer = Thread(target = reader) 
    producer.start()

    
    # render loop
    frame = q.get()
    while frame is not None: # elapsed time
        deadline = start + 1/fps * counter
        wait = deadline - monotonic()
        
        if wait > 0:
            time.sleep(wait)
        with player_lock:
            if counter == 0: # added
                start = monotonic() # added: the clock starts when frame 0 really starts
            player.render(frame)
        counter += 1 # added: count the frames we have rendered
        frame = q.get()
        
    producer.join()

# ---- your tests ----
# a small fake player to try your code with. change it however you like.
class FakePlayer:
    def __init__(self, n):
        self.i = 0
        self.n = n
        self.t0 = None

    def read(self):
        time.sleep(0.005)
        self.i += 1
        if self.i <= self.n:
            return self.i
        return None

    def render(self, frame):
        if self.t0 is None:
            self.t0 = time.monotonic()
        print("frame", frame, "at", round((time.monotonic() - self.t0) * 1000, 1), "ms")


from collections import deque
from threading import Condition, Lock
class BoundedQueue:
    def __init__(self, capacity):
        self.q = deque([])
        self.capacity = capacity
        self.lock = Lock()
        self.not_full = Condition(self.lock)
        self.not_empty = Condition(self.lock)
        
    def get(self):
        with self.not_empty:
            while (len(self.q) == 0):
                self.not_empty.wait()
            
            item = self.q.popleft()
            self.not_full.notify()
            return item
    
    
    def put(self, item):
        with self.not_full:
            while (len(self.q) == self.capacity):
                self.not_full.wait()
            
            self.q.append(item)
            self.not_empty.notify()
        

play(FakePlayer(10))
