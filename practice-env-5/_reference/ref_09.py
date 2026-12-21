"""Reference: weighted picker. O(1) add and remove, O(n) pick. See the README for the O(log n) version."""
import random


class WeightedPicker:
    def __init__(self):
        self._w = {}
        self._total = 0

    def add(self, item, weight):
        self._total += weight - self._w.get(item, 0)
        self._w[item] = weight

    def remove(self, item):
        if item not in self._w:
            return False
        self._total -= self._w.pop(item)
        return True

    def pick(self):
        if not self._w:
            return None
        x = random.random() * self._total
        for item, w in self._w.items():
            x -= w
            if x < 0:
                return item
        return item                               # floating-point edge: return the last item
