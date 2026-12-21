# 12 · Versioned Key-Value Store

**Time box: 40 min (Part 1 ≈ 20: the data structure. Part 2 ≈ 20: threads).**

```python
class VersionedStore:
    def __init__(self): ...
    def put(self, key, value) -> int: ...
    def get(self, key, version=None): ...
    def latest_version(self, key) -> int: ...
    def put_if(self, key, value, expected_version) -> int | None: ...     # Part 2
```

## Part 1

- The store has one version counter for all keys. It starts at 0. Each successful write adds 1 to it, and the
  write gets the new number. `put` returns that number: the first write returns 1, the next returns 2.
- `get(key)` returns the newest value of `key`, or `None` if the key was never written.
- `get(key, version)` returns the value that `key` had when the counter was `version`: the write to `key`
  with the largest version number that is not more than `version`. If there is none, it returns `None`.
- `latest_version(key)` returns the version of the newest write to `key`, or 0.

```python
s = VersionedStore()
s.put("a", "x")        # 1
s.put("b", "y")        # 2
s.put("a", "z")        # 3
s.get("a")             # "z"
s.get("a", 2)          # "x"
s.get("b", 1)          # None
s.latest_version("a")  # 3
```

## Part 2

- All methods are safe when many threads call them at the same time. Two writes never get the same version.
- `put_if(key, value, expected_version)` writes only if `latest_version(key) == expected_version`
  (use 0 for a key that was never written). It returns the new version, or `None` if it did not write.
  The check and the write are one atomic step.

With `put_if`, a caller can do "read, change, write" safely: read the value and its version, compute the new
value, call `put_if`, and start again if it returns `None`.

## Follow-ups (answer aloud)

1. Complexity of `get(key, version)`. Why can you use binary search?
2. Reads are 100 times more frequent than writes. How do you let readers run together?
   (A readers-writer lock. Or: readers take no lock and read an immutable snapshot.)
3. One lock for all keys is slow with many writers. What do you split, and what stays shared?
4. Old versions use memory. When is it safe to delete them?
5. The checker cannot prove that your code is thread-safe. Explain why your code is correct: name each
   piece of shared state and the lock that guards it.
