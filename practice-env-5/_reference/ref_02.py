"""Reference: frame player. One reader thread fills a bounded buffer; the caller's thread renders on a
fixed schedule of absolute deadlines."""
import threading
import time
from collections import deque


def play(player, fps=25, buffer_size=8, exclusive=True):
    period = 1.0 / fps
    buf = deque()
    cv = threading.Condition()                    # guards buf and done
    api = threading.Lock()                        # guards the player when read and render must not overlap
    done = False

    def call(fn, *args):
        if exclusive:
            with api:
                return fn(*args)
        return fn(*args)                          # one reader thread + one render thread: already serialized

    def render(frame):
        nonlocal next_due
        if next_due is None:
            next_due = time.monotonic()           # the real start of frame 0 is the start of the schedule
        player.render(frame)

    def reader():
        nonlocal done
        while True:
            with cv:
                while len(buf) >= buffer_size:    # backpressure: do not read the whole video ahead
                    cv.wait()
            # cv is released here. Never hold the buffer lock (or wait for space) during the slow read.
            frame = call(player.read)
            with cv:
                if frame is None:
                    done = True
                else:
                    buf.append(frame)             # only this thread appends, so there is still space
                cv.notify_all()
            if frame is None:
                return

    t = threading.Thread(target=reader)
    t.start()
    next_due = None
    while True:
        with cv:
            while not buf and not done:           # empty buffer is not the end; the done flag is
                cv.wait()
            if not buf:
                break
            frame = buf.popleft()
            cv.notify_all()
        if next_due is not None:
            delay = next_due - time.monotonic()
            if delay > 0:
                time.sleep(delay)
        call(render, frame)                       # exclusive: can wait here for one read to finish
        next_due += period                        # absolute deadlines: errors do not add up (no drift)
    t.join()
