# Key: No waiting

Diagram: [diagram.excalidraw](diagram.excalidraw). Open it after your attempt and compare it with your own drawing.

## Clarify
- conflict, how often, contention | Rare. Most transactions touch different keys.
- retry, who, automatic, fail | `commit` returns CONFLICT. The caller runs the whole transaction again.
- lock, any lock, mutex at all | You may use a short internal lock. No lock may be held across calls by a client.
- read, version, stale, snapshot | What a transaction reads while it runs is up to you. Tell me what it can see.
- blind, write without read | A transaction may write a key it never read.
- long, slow, big | Some transactions are long and read hundreds of keys.
- delete, missing, absent | Treat a missing key as version 0.

## Reference
```
store = {}                     # key -> (value, version). A missing key has version 0.
commit_lock = Mutex()          # held only inside get's read of one entry and inside commit

begin(t):     t.reads = {}     # key -> version seen at the first read
              t.writes = {}    # key -> new value

get(t, k):    if k in t.writes: return t.writes[k]
              (value, version) = store[k] read as one step, or (None, 0)
              if k not in t.reads: t.reads[k] = version
              else if t.reads[k] != version: abort early (optional)
              return value

set(t, k, v): t.writes[k] = v

commit(t):
    with commit_lock:
        for k, seen in t.reads:                       # validate
            if version_of(k) != seen: return CONFLICT
        for k, v in t.writes:                         # apply
            store[k] = (v, version_of(k) + 1)
    return OK

rollback(t):  drop t.reads and t.writes
```
Why it is serializable: validation and apply happen together under one lock, so commits are totally
ordered. A transaction that commits saw, for every key it read, exactly the value that is current at its
commit instant. So it behaves as if it ran entirely at that instant. The serial order is the commit order.

Blind writes need no validation: writing without reading depends on nothing.

## Traces to do by hand
1. Lost update. T1 `get x` (10, v3). T2 `get x` (10, v3). T1 `set x 11`, commit → v4. T2 `set x 11`,
   commit → sees v4 ≠ v3 → CONFLICT. T2 retries: reads 11, writes 12.
2. Write skew is caught. `a=1, b=1`, rule: a + b ≥ 1. T1 reads a, b, sets a=0. T2 reads a, b, sets b=0.
   T1 commits (a → v2). T2 validates: it read a at v1, now v2 → CONFLICT. Because **reads** are validated.
3. Read-only transaction: validates its reads and can still fail. (Or let it skip validation and accept
   that it saw a mix of states. Say which you choose.)
4. Inconsistent view while running. T1 `get a` (old). T2 writes a and b, commits. T1 `get b` (new). T1
   has seen a state that never existed. It will fail at commit, but until then its code may misbehave
   (divide by zero, endless loop). Fix: read from a snapshot (round 04), or check on every read.

## Follow-ups
- The commit lock is a bottleneck → validation is short. Next step: lock only the keys in the read and
  write sets, in sorted order (no deadlock, because the order is fixed and the keys are known at commit).
- A long transaction keeps failing (starvation) → after N failures, fall back to pessimistic locks or give
  it priority: others that conflict with it abort.
- Many conflicts → optimistic is the wrong choice. Retries cost more than waiting. Use locks.
- ABA: value goes 5 → 7 → 5 → version numbers still differ, so it is caught. Comparing values would miss it.
- Deleted keys → keep the version after a delete (a tombstone with a version), or "missing" would return
  to version 0 and hide a delete-and-recreate.
- Same idea in the design rounds: `update job set ... where id = ? and attempt = ?` is one optimistic
  transaction with a read set of one row.

## Curveballs
- [9] What is a transaction allowed to see while it runs?
- [17] Why is this serializable? Give me the order.
- [23] Two transactions read a and b, and each writes a different one. What does yours do?
- [29] Everybody commits through one lock. I have 64 cores.
- [35] A transaction that reads 500 keys never manages to commit. Fix it.
- [40] A key is deleted and created again between my read and my commit.

## Rubric
- Asked what the caller does on a conflict
- Private write buffer, nothing visible before commit
- Read set with the version seen
- Validate and apply as one step under one lock
- Explained the serial order (commit order) in a sentence
- Traced the lost update and showed the second commit failing
- Showed that write skew is caught because reads are validated
- Noticed that a running transaction can see an inconsistent mix
- Proposed finer commit locking with a fixed key order
- Addressed starvation of long transactions
- Said when optimistic is the wrong choice
- Talked the whole time, and took the nudges
