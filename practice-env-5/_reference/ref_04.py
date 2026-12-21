"""Reference: run a dependency graph on worker threads. Kahn's algorithm with a shared ready queue."""
import threading
from collections import defaultdict, deque


def run_all(tasks, deps, num_workers):
    indeg = {name: 0 for name in tasks}
    children = defaultdict(list)
    for name, before in deps.items():
        for d in before:
            children[d].append(name)
            indeg[name] += 1

    # Cycle check first, on a copy, so that nothing runs if the graph is bad.
    left = dict(indeg)
    q = deque(n for n in tasks if left[n] == 0)
    seen = 0
    while q:
        n = q.popleft()
        seen += 1
        for c in children[n]:
            left[c] -= 1
            if left[c] == 0:
                q.append(c)
    if seen != len(tasks):
        raise ValueError("cycle")

    cv = threading.Condition()                    # guards ready, indeg, order, remaining
    ready = deque(n for n in tasks if indeg[n] == 0)
    order = []
    remaining = len(tasks)

    def worker():
        nonlocal remaining
        while True:
            with cv:
                while not ready and remaining > 0:
                    cv.wait()
                if not ready:                     # nothing ready and nothing left: all done
                    return
                name = ready.popleft()
            tasks[name]()                         # run outside the lock, or the workers are serial
            with cv:
                order.append(name)
                remaining -= 1
                for c in children[name]:
                    indeg[c] -= 1
                    if indeg[c] == 0:
                        ready.append(c)
                cv.notify_all()                   # new work, or the end

    threads = [threading.Thread(target=worker) for _ in range(num_workers)]
    for t in threads:
        t.start()
    for t in threads:
        t.join()
    return order
