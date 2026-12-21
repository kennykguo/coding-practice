import threading
import time


def play(player, fps=25, buffer_size=8, exclusive=True):
    raise NotImplementedError


if __name__ == "__main__":
    # In the real session there is no test harness. Write a small fake player and run it.
    class FakePlayer:
        def __init__(self, n):
            self.i, self.n, self.t0 = 0, n, None

        def read(self):
            time.sleep(0.005)
            self.i += 1
            return self.i if self.i <= self.n else None

        def render(self, frame):
            self.t0 = self.t0 or time.monotonic()
            print(f"frame {frame:3d} at {(time.monotonic() - self.t0) * 1000:7.1f} ms")

    play(FakePlayer(10))
