# Transactions and isolation

Read this once, then close it and redraw the two tables from memory.

## The words

- **Transaction**: a group of reads and writes that must act as one step.
- **Atomic**: all of the writes happen, or none of them. Rollback and crashes leave no partial result.
- **Consistent**: the invariants of the application hold before and after (for example: money is not created).
- **Isolated**: transactions that run at the same time do not see each other's partial work.
- **Durable**: after commit returns, the data survives a crash (write-ahead log, then flush).

## Serializable

> The result is the same as if the committed transactions had run **one at a time, in some order**.

- "Some order" is any order. It does not have to match the order of wall-clock time.
- **Strict serializable** (adds linearizable): the order also respects real time. If T1 commits before T2
  begins, T1 is before T2 in the order.
- Test for a schedule: draw one node per transaction. Draw an edge T1 → T2 when T1 touches an item before
  T2 touches the same item and at least one of the two is a write. **No cycle = serializable.**
- The three conflict pairs are read-write, write-read and write-write. Read-read never conflicts.

## Anomalies

| Anomaly | What happens | Smallest example |
|---|---|---|
| Dirty read | T2 reads a value that T1 wrote and has not committed. T1 rolls back. | T1 `set x=5`; T2 `get x` → 5; T1 rollback |
| Dirty write | T2 overwrites a value that T1 wrote and has not committed. | Two writers on `x` and `y` leave `x` from T1 and `y` from T2 |
| Non-repeatable read | T1 reads `x` twice and gets two values, because T2 committed in between. | T1 `get x` → 1; T2 `set x=2`, commit; T1 `get x` → 2 |
| Lost update | Both read, both compute, both write. One write is lost. | Counter: both read 10, both write 11 |
| Phantom | T1 runs a query on a condition twice. T2 inserts a row that matches. | "count jobs where state=PENDING" changes |
| Write skew | Both read the same items, then write **different** items. Each result is valid alone. Together they break an invariant. | Two doctors on call, both read "2 on call", each goes off call |

## Isolation levels

| Level | Stops | Still allows | Usual implementation |
|---|---|---|---|
| Read uncommitted | dirty write | dirty read and the rest | write locks only |
| Read committed | dirty read | non-repeatable read, lost update, phantom, write skew | write locks held to commit; reads see the last committed value |
| Snapshot isolation ("repeatable read" in many databases) | non-repeatable read, lost update, most phantoms | **write skew** | MVCC: read from a snapshot, first committer wins on write-write |
| Serializable | all of them | nothing | serial execution, two-phase locking, optimistic validation, or serializable snapshot isolation |

## Four ways to get serializable

1. **Run them one at a time.** One global lock held from `begin` to `commit`, or one thread that runs
   transactions from a queue. Correct at once. No concurrency. A slow client blocks everyone, so add a
   timeout. *Start here in the interview.*
2. **Two-phase locking (2PL).** Shared lock to read, exclusive lock to write. Phase 1 only takes locks,
   phase 2 only releases. **Strict** 2PL holds all locks until commit or abort, which also stops dirty
   reads and cascading aborts. Problems: deadlock, and phantoms (needs range or table locks).
3. **Optimistic concurrency control (OCC).** Run with no locks. Keep a read set (key → version seen) and a
   write buffer. At commit, under one short lock: check that every key you read still has the version you
   saw. If yes, apply the writes and raise the versions. If no, abort and retry. Good when conflicts are
   rare. Bad when they are common (retry storms, starvation of long transactions).
4. **Snapshot isolation plus a check (SSI).** MVCC as below, and also track read-write dependencies between
   transactions that overlap. Abort one transaction when it has both an incoming and an outgoing
   read-write edge.

## MVCC in six lines

- Each key keeps a list of versions: `(commit_ts, value)`.
- `begin`: `start_ts = last committed timestamp`.
- `get(k)`: your own buffered write, else the newest version with `commit_ts <= start_ts`.
- `set(k, v)`: goes to your private buffer.
- `commit`: under a short lock, abort if any key you wrote has a version newer than `start_ts`
  (first committer wins). Else take the next timestamp and append your versions.
- Readers never block writers, writers never block readers. Garbage: drop versions that are older than the
  oldest active `start_ts`, but keep the newest one at or below it.

## Deadlock

Needs four things at once: mutual exclusion, hold and wait, no preemption, a cycle of waiters.
Break any one:

- **Order**: always take locks in one global order (sorted keys). Only works when you know the keys first.
- **Timeout**: give up after N ms, abort, retry with backoff. Simple. Can abort without a real deadlock.
- **Detect**: keep a wait-for graph. On a cycle, abort the youngest transaction.
- **Timestamps**: *wait-die* (an older transaction waits, a younger one aborts) or *wound-wait* (an older
  one aborts the younger holder). No cycles are possible.

## Sentences to have ready

- "I will start with one global lock. It is serializable by construction. Then I will make it finer."
- "Before I change it, here are two transactions that overlap. Let me trace them on the board."
- "This is serializable in commit order, because validation and write happen under the same lock."
- "Snapshot isolation is not serializable. The counter-example is write skew."
- "A retry of an aborted transaction must run the whole body again, because its reads were stale."

## Where this shows up in the two design rounds

| Design problem | Same idea |
|---|---|
| Two workers claim one job | Lost update. Fix with compare-and-set on the job row (a version or `WHERE state = 'PENDING'`). |
| Old worker writes after its lease expired | Stale write. Fix with a fencing token: the attempt number is the version. |
| Client retries a submit | Duplicate write. Fix with an idempotency key and a unique constraint. |
| Stage writes half an output file | Atomicity. Write to a temporary path, then rename. |
| "Mark done" and "write result" are two steps | Two-item invariant. One transaction, or make the result write the commit point. |
