"""Slow, obviously-correct versions used only to cross-check reference.py on small inputs."""


class EventLoopBrute:
    """Steps the clock one unit at a time; at each time runs the lowest-id due event."""

    def __init__(self):
        self.now = 0
        self.events = {}     # id -> [due, period, callback]
        self.next_id = 0

    def register(self, first_due, period, callback):
        self.events[self.next_id] = [first_due, period, callback]
        self.next_id += 1
        return self.next_id - 1

    def run_until(self, t):
        for now in range(self.now, t + 1):
            while True:
                due_now = [i for i, e in self.events.items() if e[0] == now]
                if not due_now:
                    break
                i = min(due_now)
                _, period, callback = self.events[i]
                self.now = now
                again = callback(now)
                if i in self.events:
                    if again:
                        self.events[i][0] = now + period
                    else:
                        del self.events[i]
        self.now = t

    def cancel(self, event_id):
        return self.events.pop(event_id, None) is not None


class LRUCacheBrute:
    def __init__(self, capacity):
        self.capacity = capacity
        self.items = []      # [key, value], least recent first

    def get(self, key):
        for i, (k, v) in enumerate(self.items):
            if k == key:
                self.items.append(self.items.pop(i))
                return v
        return -1

    def put(self, key, value):
        for i, (k, _) in enumerate(self.items):
            if k == key:
                self.items.pop(i)
                break
        else:
            if len(self.items) == self.capacity:
                self.items.pop(0)
        self.items.append([key, value])


def reader_brute(content, ops):
    pos, out = 0, []
    for name, *a in ops:
        if name == "read":
            piece = content[pos:pos + a[0]]
        else:
            end = content.find("\n", pos)
            piece = content[pos:] if end == -1 else content[pos:end + 1]
        pos += len(piece)
        out.append(piece)
    return out


def get_order_brute(tasks):
    left = set(range(len(tasks)))
    now, out = 0, []
    while left:
        ready = [i for i in left if tasks[i][0] <= now]
        if not ready:
            now = min(tasks[i][0] for i in left)
            continue
        j = min(ready, key=lambda i: (tasks[i][1], i))
        now += tasks[j][1]
        out.append(j)
        left.remove(j)
    return out


def plan_transfers_brute(src_lengths, dst_capacities, max_burst=0):
    src = [(s, off) for s, n in enumerate(src_lengths) for off in range(n)]
    dst = [(d, off) for d, n in enumerate(dst_capacities) for off in range(n)]
    out = []
    for (s, s_off), (d, d_off) in zip(src, dst):
        last = out[-1] if out else None
        if (last and last[0] == s and last[2] == d
                and (not max_burst or last[4] < max_burst)):
            last[4] += 1
        else:
            out.append([s, s_off, d, d_off, 1])
    return [tuple(t) for t in out]


def busy_time_brute(intervals):
    return len({u for start, end in intervals for u in range(start, end)})


def exclusive_time_brute(n, logs):
    calls, stack = [], []       # calls: (start, end, fid)
    for entry in logs:
        fid, kind, ts = entry.split(":")
        if kind == "start":
            stack.append((int(ts), int(fid)))
        else:
            start, f = stack.pop()
            calls.append((start, int(ts), f))
    result = [0] * n
    last = max((e for _, e, _ in calls), default=-1)
    for unit in range(last + 1):
        inside = [c for c in calls if c[0] <= unit <= c[1]]
        if inside:
            result[max(inside)[2]] += 1   # innermost call = latest start
    return result


def merge_streams_brute(streams):
    events = [(ts, d, i, name) for d, s in enumerate(streams) for i, (ts, name) in enumerate(s)]
    return [(ts, d, name) for ts, d, _, name in sorted(events)]


def count_xor_subarrays_brute(nums, k):
    count = 0
    for i in range(len(nums)):
        x = 0
        for j in range(i, len(nums)):
            x ^= nums[j]
            count += x == k
    return count
