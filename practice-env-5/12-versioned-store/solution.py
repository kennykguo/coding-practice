import threading


class VersionedStore:
    def __init__(self):
        raise NotImplementedError

    def put(self, key, value):
        raise NotImplementedError

    def get(self, key, version=None):
        raise NotImplementedError

    def latest_version(self, key):
        raise NotImplementedError

    def put_if(self, key, value, expected_version):
        raise NotImplementedError


if __name__ == "__main__":
    # Write your own checks here first. Then run: python3 ../check.py 12
    pass
