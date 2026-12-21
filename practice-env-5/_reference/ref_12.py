"""Reference: versioned key-value store. One lock; each key keeps a list of (version, value) in order."""
import bisect
import threading


class VersionedStore:
    def __init__(self):
        self._lock = threading.Lock()
        self._version = 0                         # global counter
        self._hist = {}                           # key -> ([versions], [values]), versions increase

    def _write(self, key, value):                 # call with the lock held
        self._version += 1
        versions, values = self._hist.setdefault(key, ([], []))
        versions.append(self._version)
        values.append(value)
        return self._version

    def put(self, key, value):
        with self._lock:
            return self._write(key, value)

    def latest_version(self, key):
        with self._lock:
            h = self._hist.get(key)
            return h[0][-1] if h else 0

    def get(self, key, version=None):
        with self._lock:
            h = self._hist.get(key)
            if not h:
                return None
            if version is None:
                return h[1][-1]
            i = bisect.bisect_right(h[0], version)   # number of writes with version <= the given one
            return h[1][i - 1] if i else None

    def put_if(self, key, value, expected_version):
        with self._lock:                          # the check and the write are one atomic step
            h = self._hist.get(key)
            if (h[0][-1] if h else 0) != expected_version:
                return None
            return self._write(key, value)
