# Key: Two clients

Diagram: [diagram.excalidraw](diagram.excalidraw). Open it after your attempt and compare it with your own drawing.

## Clarify
- serializable, mean, guarantee, isolation | Tell me what you think it means first.
- block, wait, abort, retry | Either is fine. A transaction may wait, or be aborted and told to retry.
- thread, process, machine, distributed | Threads in one process.
- how many, contention, conflict | Many readers, few writers. Most transactions touch 2 or 3 keys.
- know keys, declare, upfront | No. A transaction decides what to read as it goes.
- long, slow client, timeout | Yes, a client can begin a transaction and go away for a minute.
- range, scan, count, all keys | Only single-key get and set for now.
- performance, fast, throughput | Correct first. Then tell me how you would make it faster.

## Reference
Say the definition first: *the result equals some one-at-a-time order of the committed transactions.*

**Version 1: one global lock.** Correct by construction.
```
big = Mutex()

begin(t):    big.acquire(); t.writes = {}
get(t, k):   return t.writes[k] if k in t.writes else store.get(k)
set(t, k, v): t.writes[k] = v
commit(t):   apply t.writes to store; big.release()
rollback(t): big.release()
```
Problems: no concurrency, and a client that stops holds everyone. Add a timeout that aborts the holder.

**Version 2: strict two-phase locking, one lock per key.**
```
locks = {}     # key -> { mode: S or X, holders: set of txns, waiters: queue }   guarded by table_mutex + a condition

acquire(t, k, mode):
    with table_mutex:
        while not compatible(locks[k], t, mode):       # S with S is compatible. X only if t is the sole holder.
            if waiting would close a cycle in the wait-for graph (or timeout passed):
                abort(t); raise Retry
            wait on condition
        add t to locks[k].holders with mode (upgrade S → X if t already holds S)
        t.held.add(k)

get(t, k):    if k in t.writes: return t.writes[k]
              acquire(t, k, S); return store.get(k)
set(t, k, v): acquire(t, k, X); t.writes[k] = v
commit(t):    apply t.writes to store; release_all(t)
rollback(t):  release_all(t)                           # nothing was applied
release_all(t): with table_mutex: remove t from every lock in t.held; notify all waiters
```
- **Two-phase**: a transaction takes locks, then releases. It never takes one after it released one.
- **Strict**: all locks are held until the end. So nobody reads uncommitted data.
- It is serializable in the order of the transactions' commit points for conflicting pairs.

## Traces to do by hand
1. Lost update. T1: `get x`(10), T2: `get x`(10), T1: `set x 11`, T2: `set x 11`.
   With 2PL: both hold S. T1 wants X and waits for T2. T2 wants X and waits for T1. **Deadlock.** One is
   aborted and retried, and then reads 11 and writes 12. Correct.
2. Deadlock on two keys. T1: `set a`, T2: `set b`, T1: `set b` (waits), T2: `set a` (cycle) → abort T2.
3. Dirty read. T1: `set x 5`. T2: `get x` → waits for T1's X lock. T1 rollback. T2 reads the old value.
4. Why two phases? Suppose a read lock is released right after the read. `x = 10, y = 10`.
   T1: `get x` → 10, unlock x. T2: `set x 20`, `set y 20`, commit. T1: `get y` → 20.
   T1 saw the old `x` (so T1 is before T2) and the new `y` (so T2 is before T1). A cycle: no serial order
   gives "x = 10 and y = 20".

## Follow-ups
- Deadlock: four choices → lock order (needs the keys first, and here we do not have them), timeout,
  detection with a wait-for graph, timestamps (wait-die or wound-wait). Pick detection or timeout here.
- Starvation of a writer by a stream of readers → a queue: no new reader passes a waiting writer.
- Upgrade deadlock (trace 1) is common → take X at once when the transaction will probably write
  ("read for update").
- `count_keys()` or a scan → phantoms. A transaction that counted must block inserts: a lock on the whole
  table or on ranges.
- Faster for many readers → move to snapshots (MVCC), where readers take no locks. Round 04.
- A crashed client → locks are held forever. A lease on the transaction, abort on expiry.

## Curveballs
- [8] Before you write anything: what does serializable mean?
- [16] Good, that works. What is wrong with it?
- [22] Two transactions both read x and then both write x. Trace it with your locks.
- [28] You have a deadlock. What are your choices, and which one here?
- [34] Can I release a read lock as soon as I am done reading that key? Show me why or why not.
- [40] I add a count of all keys. Is it still serializable?

## Rubric
- Defined serializable in one sentence, with "some order"
- Started with the single global lock and said why it is correct
- Named the two problems of the global lock
- Per-key shared and exclusive locks
- All locks held to commit (strict), and said what that prevents
- Writes stay in a private buffer, or said why direct writes are safe under X locks
- Found the upgrade deadlock in the lost-update trace
- Gave at least three ways to handle deadlock and chose one
- Showed why early release breaks serializability
- Traced at least one interleaving line by line on the board
- Mentioned phantoms for scans
- Talked the whole time, and took the nudges
