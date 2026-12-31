# Key: Readers never wait

Diagram: [diagram.excalidraw](diagram.excalidraw). Open it after your attempt and compare it with your own drawing.

This key is a model answer, in the order you would give it in the round. Every piece of the pseudocode
comes after the problem that forces it. `notes/01-transactions.md`, section 9, explains the same idea in
fewer steps.

## Clarify

The mock tool reads this list, so its format is fixed. Each line is: words that may appear in your
question | what the interviewer answers.

- consistent, see, state, view | Everything as it was at the moment the transaction began, plus its own writes.
- two writers, same key, conflict | One of them must fail. You choose which and when.
- memory, old versions, garbage, grow | Good. Tell me when an old version can be removed.
- serializable, level, guarantee | Build it first. Then tell me what it guarantees.
- time, clock, timestamp | Use a counter, not the wall clock.
- delete, missing | A delete is a version whose value is a tombstone.
- long, reader, hours | Yes. A report can read for an hour.

## Reference

### Step 1: say what is asked

The prompt contains three demands. Say them back in your own words before you write anything:

1. A transaction that reads never waits for one that writes.
2. A transaction that writes never waits for one that reads.
3. A transaction sees one fixed state for its whole life: everything as it was at the moment it began,
   plus its own writes.

Then say why the designs of the earlier rounds do not meet them. This shows that you know what the new
difficulty is.

- **One lock for the whole store.** Everyone waits for everyone. Demands 1 and 2 fail.
- **One lock per key (round 02).** A reader holds a lock on every key it has read, until it ends. A writer
  that wants one of those keys waits, perhaps for an hour. Demand 2 fails.
- **No locks, check at commit (round 03).** Nobody waits. But a reader that has been running for an hour
  fails at the end as soon as one key that it read has changed. It starts again and fails again. A long
  reader may never finish.

### Step 2: the idea

Ask why a reader and a writer disturb each other at all. The reason is that there is only one copy of
each value. When the writer replaces it, the value that the reader needs is gone. So either the writer
has to wait, or the reader has to fail.

The way out is to stop replacing values. A write adds a new value next to the old ones, and the old ones
stay. Each value carries a label that says when it was committed. A reader remembers the moment at which
it began, and it ignores every value with a later label.

Three terms for this:

- A **version** is one value of a key together with its label.
- The label is the **commit timestamp**. It is not a time on a clock. It is a counter: the first commit
  gets 1, the next one gets 2, and so on. A counter gives every commit a clear place in one order. Clocks
  cannot promise that, because a clock can be set back.
- The frozen state that a reader sees is its **snapshot**.

An example with one key. Its versions are written as (commit timestamp, value):

```
x:   (2, 10)   (6, 11)

a reader that began when the counter was 5   →   reads 10   (version 6 is too new for it)
a reader that began when the counter was 6   →   reads 11
```

### Step 3: the data

```
versions      # key -> list of (commit_ts, value), oldest first
last_commit   # the counter. It holds the commit timestamp of the newest finished commit. Starts at 0
commit_lock   # a mutex. Only commit takes it, and only for a moment
active        # the start_ts of every transaction that is still open. Used only by the cleanup in step 8
```

Each transaction `t` has two things of its own. `t.start_ts` is the value of the counter at the moment it
began. `t.writes` is its private buffer of writes, from key to value, as in round 01.

### Step 4: begin, get and set

`begin` remembers the counter. That number defines the snapshot.

```
begin(t):
    t.start_ts = last_commit        # read the counter once. This is my snapshot
    t.writes = {}
    active.add(t.start_ts)          # tell the cleanup that someone still needs this snapshot
```

`get` returns the transaction's own write if there is one, because a transaction must see what it wrote
itself. Otherwise it returns the newest version that is not too new.

```
get(t, k):
    if k in t.writes:
        return t.writes[k]
    v = the last version of k with commit_ts <= t.start_ts
    if there is no such version, or v is a tombstone:
        return None
    return v.value
```

Two remarks on `get`:

- A **tombstone** is how a delete is stored: a version whose value is a special marker that means
  "deleted". The key cannot simply be removed, because an older reader still needs its older versions.
- The list is sorted by commit timestamp, so the right version is found by binary search.

`set` writes into the private buffer. Nobody else may see the value before the commit.

```
set(t, k, v):
    t.writes[k] = v
```

None of these three takes a lock. That is safe for one reason: a version never changes after it was
added, and a list only grows at its end. So a reader never looks at something that a writer is changing.

### Step 5: commit, first try

The simplest commit takes the next timestamp and adds the buffered values as new versions:

```
commit(t):                          # first try. It is wrong
    ts = last_commit + 1
    for k, v in t.writes:
        versions[k].append((ts, v))
    last_commit = ts
```

**What is wrong with it.** Two transactions each want to add 1 to `x`. The counter is at 5 and `x` is 10.

```
1   T1: begin          start_ts = 5
2   T2: begin          start_ts = 5
3   T1: get x → 10     T1: set x 11
4   T2: get x → 10     T2: set x 11
5   T1: commit         adds (6, 11)
6   T2: commit         adds (7, 11)        x is 11. It should be 12
```

Nobody waited, which is what we wanted. But one of the two additions is gone. This is the lost update.
T2 computed its 11 from a value of `x` that was already replaced when T2 committed.

**The fix.** Before a transaction adds its versions, it checks every key that it wrote: did somebody
else commit a newer version of this key after my snapshot? If so, my write is based on an old value. The
transaction fails with CONFLICT, and the client runs the whole transaction again.

```
for k in t.writes:
    if the newest commit_ts of k > t.start_ts:
        return CONFLICT
```

In the trace, T2 reaches line 6 and finds that the newest version of `x` has timestamp 6. That is larger
than its start_ts of 5, so T2 fails. It runs again, reads 11, and writes 12. This rule is called **first
committer wins**: of two transactions that wrote the same key, the one that commits first keeps its
write.

### Step 6: commit must be one indivisible step

Two more things can go wrong, and both are about timing.

**Two commits at the same time.** T1 and T2 both run the check, both find nothing newer, and then both
add a version of `x`. The check was useless. So the check and the adding must happen as one step that
only one transaction can be in. That is what `commit_lock` is for.

**A transaction begins while another one is in the middle of its commit.** T1 writes `x` and `y`. It has
added the new version of `x` but not yet the one of `y`. If a new transaction could see the new `x`
together with the old `y`, it would see a state that never existed. The fix is the order of the lines in
`commit`: the counter `last_commit` is raised last, after all versions are in place. A transaction that
begins in the middle still reads the old counter value, so its snapshot ignores everything of the
unfinished commit.

The complete version:

```
commit(t):
    with commit_lock:                                 # one commit at a time
        for k in t.writes:
            if the newest commit_ts of k > t.start_ts:
                finish(t)
                return CONFLICT                       # someone committed k after my snapshot
        ts = last_commit + 1
        for k, v in t.writes:
            versions[k].append((ts, v))
        last_commit = ts                              # raised last, so nobody sees half a commit
    finish(t)
    return OK

rollback(t):
    finish(t)                                         # the buffer is dropped. The store was never touched

finish(t):
    active.remove(t.start_ts)
```

A transaction that wrote nothing has nothing to check and nothing to add. It can skip the lock.

### Step 7: check the three demands

1. **A reader never waits for a writer.** `get` takes no lock, and a reader's commit has nothing to do.
2. **A writer never waits for a reader.** `set` goes into a private buffer. `commit` takes only
   `commit_lock`, which no reader holds. A writer can wait only for another writer's commit, and that
   takes a moment.
3. **One fixed state.** `start_ts` is set once at `begin`. Every `get` uses the same `start_ts`, and the
   versions at or below it never change.

The costs: `get` is a binary search in the versions of one key. `commit` is one pass over the keys that
the transaction wrote. `begin`, `set` and `rollback` take constant time.

### Step 8: removing old versions

**The problem.** No version is ever removed, so memory grows forever.

**Which versions can nobody read any more?** Let `m` be the smallest `start_ts` among the open
transactions. If none is open, `m` is `last_commit`. Every open or future transaction has a `start_ts` of
`m` or more. For a given key it reads the newest version at or below its own `start_ts`. So the oldest
version that anyone can still ask for is the newest version at or below `m`. Everything older than that
version can be removed.

**The rule.** For each key, keep the newest version with `commit_ts <= m`, and keep everything newer.
Remove the rest. This cleaning up is usually called **garbage collection**.

```
versions of x:      (2, ·)  (4, ·)  (7, ·)  (9, ·)
open transactions:  start_ts 5 and start_ts 9        so m = 5

the newest version at or below 5 is the one at 4
keep 4, 7 and 9.   remove 2
```

(The version at 7 is in fact needed by nobody either. The transaction at 5 reads version 4, and the one at
9 reads version 9. Finding such versions takes more bookkeeping. The simple rule is safe, and that is
enough here.)

**What follows from the rule.** A reader that stays open for a day keeps `m` at its own `start_ts` for a
day. Every version that is committed during that day is kept, and memory grows. The usual answer is a
limit on how long a transaction may stay open. After the limit the store ends the transaction, and the
client starts a new one.

## Is it serializable? No.

The prompt asks this, so answer it without being pushed.

**How to find the answer.** Look at what the commit check examines: only the keys that the transaction
*wrote*. So a transaction is protected against changes to the keys it wrote. It is not protected against
changes to keys that it only *read*. If a decision depends on a key that was only read, and somebody
changes that key, nothing notices.

**The example.** Two doctors, `a` and `b`. The value 1 means "on call". The rule is that at least one
doctor is on call, so `a + b >= 1`. Both transactions begin with the counter at 5.

```
1   T1: begin                  snapshot: a = 1, b = 1
2   T2: begin                  snapshot: a = 1, b = 1
3   T1: get a, get b → 2 on call, so the first doctor may leave.     T1: set a 0
4   T2: get a, get b → 2 on call, so the second doctor may leave.    T2: set b 0
5   T1: commit                 wrote a. Is there a version of a newer than 5? No.   OK, adds (6, a = 0)
6   T2: commit                 wrote b. Is there a version of b newer than 5? No.   OK, adds (7, b = 0)

Result: a = 0, b = 0. Nobody is on call.
```

**Why this is not serializable.** Run them one at a time. If T1 runs first, T2 then reads `a = 0`, counts
1 on call, and refuses. If T2 runs first, T1 refuses. In no order do both doctors leave. The same thing
with the arrow method of the notes, section 4: T1 read `b` before T2 wrote it, so T1 must come before T2.
T2 read `a` before T1 wrote it, so T2 must come before T1. Both cannot be true.

**The names.** This anomaly is called **write skew**: two transactions read the same data and then write
*different* keys. Keeping several versions per key is called *multi-version concurrency control*, or
MVCC. The guarantee that this design gives is called **snapshot isolation**. It does prevent three
things:

- Dirty reads, because `get` only ever returns committed versions.
- Non-repeatable reads, because every `get` of a transaction uses the same snapshot.
- Lost updates, because of first committer wins.

**Three ways to fix it, each with its cost.**

1. **Check the keys that were read, too.** The transaction remembers which keys it read. At commit, the
   check of step 5 runs over those keys as well. In the example T2 read `a`, and `a` has a version newer
   than 5, so T2 fails. This makes the store serializable. The cost: a transaction that reads a lot and
   also writes will fail often. A transaction that only reads does not need the check. It saw exactly the
   state after commit number `start_ts` and changed nothing, so it fits into the order right after that
   commit.
2. **Make the two transactions write the same key.** For example, both also update a key `oncall_count`.
   Now both wrote one common key, and first committer wins catches the second one. A variant is to lock
   the rows that were read, which SQL databases call "select for update". The cost: somebody has to find
   every such rule in the application by hand, and one that is missed is a silent bug.
3. **Serializable snapshot isolation.** The store itself records when one transaction read something
   that another overlapping transaction then overwrote. Call that a dependency between the two. The store
   aborts a transaction that has such a dependency coming in and another one going out, because that
   pattern is present in every execution that is not serializable. The cost: bookkeeping, and some
   aborts that were not necessary. It is enough to know the name and the idea.

## Traces to do by hand

**Trace 1: a long reader is never disturbed.**

```
1   R: begin               start_ts = 5.                    versions of x: (3, 10)
2   W1: set x 11, commit   adds (6, 11)
3   W2: set x 12, commit   adds (7, 12)
4   W3: set x 13, commit   adds (8, 13)
5   R: get x → 10          the newest version at or below 5 is (3, 10)
```

No writer waited for R, and R did not wait for any writer.

**Trace 2: the lost update is caught.** This is the trace of step 5 with the check in place.

```
1   T1: begin, T2: begin   both have start_ts = 5.          versions of x: (3, 10)
2   T1: get x → 10         T1: set x 11
3   T2: get x → 10         T2: set x 11
4   T1: commit             newest commit_ts of x is 3. 3 > 5 is false. OK, adds (6, 11)
5   T2: commit             newest commit_ts of x is 6. 6 > 5 is true.  CONFLICT
6   T2 runs again          start_ts = 6, reads 11, writes 12, commits as (7, 12)
```

**Trace 3: write skew.** Write out the example above yourself: both snapshots, then both commit checks.
Say at which line a serializable store would have stopped T2.

**Trace 4: a transaction begins in the middle of a commit.**

```
1   T1: commit starts      last_commit = 5. T1 wrote x and y
2   T1: adds (6, x)        last_commit is still 5
3   R: begin               start_ts = 5
4   T1: adds (6, y)
5   T1: last_commit = 6
6   R: get x, get y        both from versions at or below 5. R sees nothing of T1
```

**Trace 5: garbage collection.** Redo the example of step 8 from memory. Then change the open
transactions to start_ts 8 and 9, and say what can be removed. (Now `m = 8`. The newest version at or
below 8 is the one at 7. Keep 7 and 9, remove 2 and 4.)

## Curveballs

The mock tool asks these during the round. The number in brackets is the minute. Model answers follow in
the next section.

- [10] A transaction begins exactly while another one is in the middle of commit. What does it see?
- [18] Two transactions write the same key. Which one fails, and when does it find out?
- [24] So, is this serializable?
- [27] Give me a concrete example where it goes wrong.
- [33] Fix it. What does your fix cost?
- [39] A reader has been open for a day. What happens to memory?

## Answers to the curveballs

**"A transaction begins exactly while another one is in the middle of commit. What does it see?"** Nothing
of that commit. The committing transaction raises `last_commit` only after all its versions are added.
The new transaction reads the old counter value as its `start_ts`, so every version of the unfinished
commit is too new for it. (Step 6, trace 4.)

**"Two transactions write the same key. Which one fails, and when does it find out?"** The one that
commits second fails, and it finds out at its own commit. The first one is not affected. The cost of
finding out so late is that all the work of the second transaction is thrown away. Finding out earlier
would need a lock on the key at the moment of the write.

**"So, is this serializable?"** No. It is snapshot isolation. The commit check looks only at the keys that
a transaction wrote, so a decision that depends on a key that was only read is not protected.

**"Give me a concrete example where it goes wrong."** The two doctors: both transactions read "2 on
call", each sets a different doctor to 0, and both commits pass, because neither wrote a key that the
other wrote. Nobody is on call, which no one-at-a-time order can produce.

**"Fix it. What does your fix cost?"** Check the keys that were read at commit as well. The store is then
serializable. The cost is that long transactions which read a lot and also write will fail more often.
Transactions that only read skip the check, so the long readers of the prompt are not affected.

**"A reader has been open for a day. What happens to memory?"** The cleanup may only remove versions
older than what the oldest open transaction can see. So every version committed during that day is kept,
and memory grows. The answer is a limit on the lifetime of a transaction. (Step 8.)

## Rubric

After the round, the mock tool asks you about these one by one. Answer yes only for what you said aloud
or drew.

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
