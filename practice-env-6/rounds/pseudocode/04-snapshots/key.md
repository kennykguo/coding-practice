# Key: Readers never wait

Diagram: [diagram.excalidraw](diagram.excalidraw). Open it after your attempt and compare it with your own drawing.

## Clarify
- consistent, see, state, view | Everything as it was at the moment the transaction began, plus its own writes.
- two writers, same key, conflict | One of them must fail. You choose which and when.
- memory, old versions, garbage, grow | Good. Tell me when an old version can be removed.
- serializable, level, guarantee | Build it first. Then tell me what it guarantees.
- time, clock, timestamp | Use a counter, not the wall clock.
- delete, missing | A delete is a version whose value is a tombstone.
- long, reader, hours | Yes. A report can read for an hour.

## Reference
```
versions = {}                 # key -> list of (commit_ts, value), oldest first
last_commit = 0               # counter
commit_lock = Mutex()
active = multiset of start_ts # for garbage collection

begin(t):     t.start_ts = last_commit       (read as one step)
              t.writes = {}
              active.add(t.start_ts)

get(t, k):    if k in t.writes: return t.writes[k]
              v = the last version of k with commit_ts <= t.start_ts    # binary search
              return None if no such version or it is a tombstone, else v.value

set(t, k, v): t.writes[k] = v

commit(t):
    with commit_lock:
        for k in t.writes:
            if newest commit_ts of k > t.start_ts:      # someone committed k after my snapshot
                finish(t); return CONFLICT              # first committer wins
        ts = last_commit + 1
        for k, v in t.writes: versions[k].append((ts, v))
        last_commit = ts                                # publish last, so readers never see half
    finish(t); return OK

rollback(t):  finish(t)
finish(t):    active.remove(t.start_ts)
```
- Readers take no lock that a writer holds across calls. They read immutable versions.
- `last_commit` is advanced after all versions are appended, so a transaction that begins in the middle of
  a commit does not see part of it.
- Garbage: let `m = min(active)` (or `last_commit` when none are active). For each key, keep the newest
  version with `commit_ts <= m` and everything newer. Remove the rest.

## Is it serializable? No.
This is **snapshot isolation**. It stops dirty reads, non-repeatable reads and lost updates. It allows
**write skew**:

```
a = 1, b = 1.  Rule: a + b >= 1  ("at least one doctor on call")
T1 begin (snapshot: a=1, b=1)          T2 begin (snapshot: a=1, b=1)
T1: a + b = 2, so set a = 0            T2: a + b = 2, so set b = 0
T1 commit: wrote {a}, no newer a → OK  T2 commit: wrote {b}, no newer b → OK
Result: a = 0, b = 0. In either serial order the second one would have refused.
```
The write sets do not overlap, so first-committer-wins sees nothing.

Fixes, cheapest first:
1. **Validate the read set too** at commit (as in round 03). Serializable, but long readers that also
   write will abort often. Read-only transactions can skip it and stay serializable (they ran "at" start_ts).
2. **Make the conflict real**: both transactions also write a shared key (`oncall_count`), or lock the
   rows they read ("select for update").
3. **Serializable snapshot isolation**: track read-write dependencies between overlapping transactions.
   Abort one when a transaction has both an incoming and an outgoing dependency.

## Traces to do by hand
1. Long reader. R begins at ts 5. W commits `x` at ts 6, 7, 8. R `get x` → still the ts ≤ 5 version.
2. Lost update is caught. T1, T2 begin at 5, both read x=10. T1 commits x=11 at ts 6. T2 commits: newest
   ts of x is 6 > 5 → CONFLICT.
3. The write skew above. Write out both snapshots and both commit checks.
4. Garbage: versions of x at ts 2, 4, 7, 9. Active start_ts: {5, 9}. m = 5. Keep 4 (newest ≤ 5), 7, 9. Remove 2.

## Curveballs
- [10] A transaction begins exactly while another one is in the middle of commit. What does it see?
- [18] Two transactions write the same key. Which one fails, and when does it find out?
- [24] So, is this serializable?
- [27] Give me a concrete example where it goes wrong.
- [33] Fix it. What does your fix cost?
- [39] A reader has been open for a day. What happens to memory?

## Rubric
- Version list per key with commit timestamps from a counter
- Snapshot timestamp taken at begin
- Reads choose the newest version at or below the snapshot
- Own writes are visible to the transaction
- Commit checks for a newer version of each written key (first committer wins)
- New versions become visible as one step
- Said clearly that this is snapshot isolation and not serializable
- Produced the write skew example without help
- Gave a fix and its cost
- Garbage collection rule with the oldest active snapshot
- Traced the long reader and the lost update by hand
- Talked the whole time, and took the nudges
