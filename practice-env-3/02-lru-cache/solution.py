class LRUCache:
    def __init__(self, capacity: int):
        pass

    def get(self, key: int) -> int:
        """Value for key, or -1. Counts as a use."""
        raise NotImplementedError

    def put(self, key: int, value: int) -> None:
        """Insert or update. Evict the least recently used key if over capacity."""
        raise NotImplementedError


if __name__ == "__main__":
    # Quick checks of your own, the way you would in the interview editor. Then run: python3 test.py
    pass
