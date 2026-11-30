class EventLoop:
    def __init__(self):
        pass

    def register(self, first_due: int, period: int, callback) -> int:
        """Schedule callback(now) to run first at first_due. Return the event id (0, 1, 2, ...)."""
        raise NotImplementedError

    def run_until(self, t: int) -> None:
        """Advance the simulated clock to t, running every callback due at or before t."""
        raise NotImplementedError

    def cancel(self, event_id: int) -> bool:
        """Part 2. Stop future runs. True if the event was still active, else False."""
        raise NotImplementedError


if __name__ == "__main__":
    # Quick checks of your own, the way you would in the interview editor. Then run: python3 test.py
    pass
