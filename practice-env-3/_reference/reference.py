"""Reference solutions for practice-env-3. SPOILERS.

Each one is checked against the simple versions in brute.py by gen.py.
Judge this file directly:  python3 judge.py 01 --solution _reference/reference.py
"""
import heapq
from collections import Counter, OrderedDict


# 01 · Periodic event loop ------------------------------------------------------------
# Min-heap of (due_time, event_id). The id breaks ties, so equal due times run in
# registration order. Cancel deletes the event from `active`; its heap entry stays
# and is skipped when it comes out ("lazy deletion").

class EventLoop:
    def __init__(self):
        self.now = 0
        self._heap = []      # (due_time, event_id)
        self._active = {}    # event_id -> (period, callback), only for live events
        self._next_id = 0

    def register(self, first_due, period, callback):
        event_id = self._next_id
        self._next_id += 1
        self._active[event_id] = (period, callback)
        heapq.heappush(self._heap, (first_due, event_id))
        return event_id

    def run_until(self, t):
        while self._heap and self._heap[0][0] <= t:
            due, event_id = heapq.heappop(self._heap)
            if event_id not in self._active:      # cancelled earlier
                continue
            self.now = due
            period, callback = self._active[event_id]
            again = callback(due)
            if event_id not in self._active:      # the callback cancelled itself
                continue
            if again:
                heapq.heappush(self._heap, (due + period, event_id))
            else:
                del self._active[event_id]
        self.now = t

    def cancel(self, event_id):
        return self._active.pop(event_id, None) is not None


# 02 · LRU cache -----------------------------------------------------------------------
# dict key -> node, plus a doubly linked list in recency order with two sentinels.
# head.next is the least recently used entry, tail.prev the most recently used.

class _Node:
    __slots__ = ("key", "value", "prev", "next")

    def __init__(self, key=None, value=None):
        self.key, self.value = key, value
        self.prev = self.next = None


class LRUCache:
    def __init__(self, capacity):
        self.capacity = capacity
        self.nodes = {}
        self.head, self.tail = _Node(), _Node()
        self.head.next, self.tail.prev = self.tail, self.head

    def _unlink(self, node):
        node.prev.next, node.next.prev = node.next, node.prev

    def _append(self, node):                  # make most recently used
        last = self.tail.prev
        last.next, node.prev = node, last
        node.next, self.tail.prev = self.tail, node

    def get(self, key):
        node = self.nodes.get(key)
        if node is None:
            return -1
        self._unlink(node)
        self._append(node)
        return node.value

    def put(self, key, value):
        node = self.nodes.get(key)
        if node is not None:
            node.value = value
            self._unlink(node)
            self._append(node)
            return
        if len(self.nodes) == self.capacity:
            lru = self.head.next
            self._unlink(lru)
            del self.nodes[lru.key]
        node = _Node(key, value)
        self.nodes[key] = node
        self._append(node)


class LRUCacheOrderedDict:
    """The short version. Fine to start with in an interview; expect 'now without OrderedDict'."""

    def __init__(self, capacity):
        self.capacity = capacity
        self.data = OrderedDict()

    def get(self, key):
        if key not in self.data:
            return -1
        self.data.move_to_end(key)
        return self.data[key]

    def put(self, key, value):
        if key in self.data:
            self.data.move_to_end(key)
        self.data[key] = value
        if len(self.data) > self.capacity:
            self.data.popitem(last=False)


# 03 · Buffered reader -----------------------------------------------------------------
# Keep the leftover chars from the last read4 call. Fetch only when the buffer is empty
# and the current call still needs chars. Collect pieces in a list (no O(n^2) +=).

class BufferedReader:
    def __init__(self, read4):
        self.read4 = read4
        self.buf = ""          # fetched but not yet returned (at most 3 chars between calls)
        self.eof = False

    def _fill(self):
        """Refill the empty buffer. Return False at end of file."""
        if not self.eof:
            self.buf = self.read4()
            self.eof = self.buf == ""
        return not self.eof

    def read(self, n):
        parts, need = [], n
        while need > 0 and (self.buf or self._fill()):
            take = self.buf[:need]
            self.buf = self.buf[len(take):]
            parts.append(take)
            need -= len(take)
        return "".join(parts)

    def read_line(self):
        parts = []
        while self.buf or self._fill():
            i = self.buf.find("\n")
            if i != -1:
                parts.append(self.buf[:i + 1])
                self.buf = self.buf[i + 1:]
                break
            parts.append(self.buf)
            self.buf = ""
        return "".join(parts)


# 04 · Single-threaded CPU -------------------------------------------------------------
# Sort task indices by enqueue time. Min-heap of (processing_time, index) holds the
# tasks that have arrived. If the heap is empty, jump the clock to the next arrival.

def get_order(tasks):
    order = sorted(range(len(tasks)), key=lambda i: tasks[i][0])
    ready, out = [], []
    now, i = 0, 0
    while len(out) < len(tasks):
        if not ready:
            now = max(now, tasks[order[i]][0])
        while i < len(order) and tasks[order[i]][0] <= now:
            j = order[i]
            heapq.heappush(ready, (tasks[j][1], j))
            i += 1
        processing, j = heapq.heappop(ready)
        now += processing
        out.append(j)
    return out


# 05 · DMA transfer planner ------------------------------------------------------------
# Two pointers, one per side. Each step copies as much as both current regions allow
# (and the burst limit). Advance whichever side ran out.

def plan_transfers(src_lengths, dst_capacities, max_burst=0):
    out = []
    s = d = s_off = d_off = 0
    while s < len(src_lengths) and d < len(dst_capacities):
        s_left = src_lengths[s] - s_off
        d_left = dst_capacities[d] - d_off
        if s_left == 0:
            s, s_off = s + 1, 0
            continue
        if d_left == 0:
            d, d_off = d + 1, 0
            continue
        n = min(s_left, d_left)
        if max_burst:
            n = min(n, max_burst)
        out.append((s, s_off, d, d_off, n))
        s_off += n
        d_off += n
    return out


# 06 · Kernel busy time ----------------------------------------------------------------
# Sort by start, then merge. Half-open intervals that touch ([1,3) and [3,5)) merge too,
# but that changes nothing in the total.

def busy_time(intervals):
    total = 0
    cur_start = cur_end = None
    for start, end in sorted(intervals):
        if cur_end is None or start > cur_end:
            if cur_end is not None:
                total += cur_end - cur_start
            cur_start, cur_end = start, end
        else:
            cur_end = max(cur_end, end)
    if cur_end is not None:
        total += cur_end - cur_start
    return total


# 07 · Exclusive time of functions -----------------------------------------------------
# Stack of running function ids. `prev` is the first time unit not yet credited.
# start at t: the caller (stack top) ran during [prev, t). end at t: the callee ran
# during [prev, t] inclusive, so add t - prev + 1 and move prev to t + 1.

def exclusive_time(n, logs):
    result = [0] * n
    stack, prev = [], 0
    for entry in logs:
        fid, kind, ts = entry.split(":")
        fid, ts = int(fid), int(ts)
        if kind == "start":
            if stack:
                result[stack[-1]] += ts - prev
            stack.append(fid)
            prev = ts
        else:
            result[stack.pop()] += ts - prev + 1
            prev = ts + 1
    return result


# 08 · Merge trace streams -------------------------------------------------------------
# Hold exactly one pending event per stream in a heap keyed by (timestamp, device).
# Pop the smallest, yield it, then pull that stream's next event.

def merge_streams(streams):
    heap = []
    for device, stream in enumerate(streams):
        first = next(stream, None)
        if first is not None:
            heap.append((first[0], device, first[1], stream))
    heapq.heapify(heap)
    while heap:
        ts, device, name, stream = heapq.heappop(heap)
        yield (ts, device, name)
        nxt = next(stream, None)
        if nxt is not None:
            heapq.heappush(heap, (nxt[0], device, nxt[1], stream))


# 09 · Count subarrays with XOR k ------------------------------------------------------
# P[j] = XOR of the first j numbers, so xor(nums[i:j]) = P[j] ^ P[i]. For each j, count the
# earlier prefixes with P[i] == P[j] ^ k. Same shape as "subarray sum equals k".

def count_xor_subarrays(nums, k):
    seen = Counter({0: 1})
    prefix = count = 0
    for x in nums:
        prefix ^= x
        count += seen[prefix ^ k]
        seen[prefix] += 1
    return count
