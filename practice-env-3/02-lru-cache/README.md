# 02 · LRU Cache

**Priority: high. Time box: 35 min.** "Hash Cache" is a listed phone-screen topic. The exact prompt is not
public, so this drills the standard LRU cache problem.

Implement a cache with a fixed capacity that evicts the **least recently used** key.

```python
class LRUCache:
    def __init__(self, capacity: int): ...
    def get(self, key: int) -> int: ...
    def put(self, key: int, value: int) -> None: ...
```

- `get(key)` returns the value for `key`, or `-1` if the key is not in the cache. A successful `get` counts
  as a use of that key.
- `put(key, value)` inserts the key or updates its value. Either way it counts as a use. If an insert makes
  the cache hold more than `capacity` keys, remove the least recently used key.
- `get` and `put` must each take O(1) average time.

**Part 2:** if you used `OrderedDict`, write it again with a `dict` and your own doubly linked list. Interviewers
often ask for this. The judge reminds you when it sees `OrderedDict` in your file.

## Examples

```python
c = LRUCache(2)
c.put(1, 1); c.put(2, 2)
c.get(1)        # 1    (order, oldest first: 2, 1)
c.put(3, 3)     #      evicts 2
c.get(2)        # -1
c.put(4, 4)     #      evicts 1
c.get(1)        # -1
c.get(3)        # 3
c.get(4)        # 4
```

```python
c = LRUCache(2)
c.put(1, 1); c.put(2, 2)
c.put(1, 10)    # update: no eviction, and 1 becomes most recent
c.put(3, 3)     # evicts 2, not 1
c.get(1)        # 10
c.get(2)        # -1
```

```python
c = LRUCache(1)
c.put(1, 1); c.put(2, 2)   # evicts 1
c.get(1)        # -1
c.get(2)        # 2
c.put(2, 3)
c.get(2)        # 3
```

## Constraints

- `1 <= capacity <= 5·10^4`, `0 <= key, value <= 10^5`, up to `10^5` calls per test.
- A list that you search or shift on each call is O(capacity) and is too slow on the large tests.

## Clarify first

- What does `get` return for a missing key? Does `get` count as a use? Does updating a key count as a use?
- Is capacity counted in entries or in bytes?
- Single-threaded, or called from many threads?

## Follow-ups to answer aloud

1. Draw the linked list. Why use sentinel head and tail nodes? Why must each node store its key?
2. **Thread safety.** Put one lock around `get` and `put`. Why does `get` need the lock too? (It changes the
   order.) How would you shard the cache to reduce lock contention?
3. **Byte budget.** Values have different sizes and the limit is total bytes. What changes? (Evict in a loop
   until the new value fits. Reject a value larger than the whole budget.)
4. **TTL.** Each entry expires `ttl` seconds after `put`. Check on `get` (lazy) or with a background sweep?
5. **Metrics.** What would you count to tell a user whether the cache helps? (Hits, misses, evictions, and the
   hit rate over a time window.)
