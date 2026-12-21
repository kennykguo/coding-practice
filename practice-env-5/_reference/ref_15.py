"""Reference: frequency tracker. Two maps: value -> count, and count -> number of values with that count."""
from collections import defaultdict


class FrequencyTracker:
    def __init__(self):
        self._count = defaultdict(int)
        self._freq = defaultdict(int)

    def _move(self, x, delta):
        c = self._count[x]
        if c:
            self._freq[c] -= 1
        c += delta
        self._count[x] = c
        if c:
            self._freq[c] += 1

    def add(self, x):
        self._move(x, 1)

    def delete_one(self, x):
        if self._count[x]:
            self._move(x, -1)

    def has_frequency(self, f):
        return self._freq[f] > 0
