import random


class WeightedPicker:
    def __init__(self):
        raise NotImplementedError

    def add(self, item, weight):
        raise NotImplementedError

    def remove(self, item):
        raise NotImplementedError

    def pick(self):
        raise NotImplementedError


if __name__ == "__main__":
    pass
