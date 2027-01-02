# Transactions and isolation

Read this page from top to bottom. Each section uses only what the sections before it explained. Section
12 has the summary tables: when you have finished, close the page and redraw them from memory.

## 1. The problem

A store holds one number: `x = 10`. Two clients each want to add 1 to it. To add 1, a client does two
things: it reads `x`, then it writes back the value it read plus 1.

If the clients run one after the other, the result is 12:

```
client A: read x  → 10
client A: write x = 11
client B: read x  → 11
client B: write x = 12          x = 12. Correct.
```

If their steps mix, this can happen:

```
client A: read x  → 10
client B: read x  → 10          B reads before A has written
client A: write x = 11
client B: write x = 11          x = 11. One of the two additions is gone.
```

Nothing crashed, and every single step did what it was told. The result is still wrong. The rest of this
page answers two questions: what exactly does "wrong" mean here, and how do you build a store that
prevents it?

## 2. What a transaction is

A **transaction** is a group of reads and writes that a client wants treated as one step. The client
marks the group itself: `begin`, then the reads and writes, then either `commit` (keep the changes) or
`rollback` (throw them away). This is what you built in round 01.

The store makes two promises about a transaction that matter in this round:

- **Atomic** means all or nothing. Either every write of the transaction takes effect, or none does. In
  round 01, `rollback` gave you this: it dropped the whole buffer of writes.
- **Isolated** means that a transaction is not disturbed by other transactions that run at the same
  time. The lost addition in section 1 is a failure of isolation.

You will also hear the word "ACID". The A and the I are the two promises above. The C stands for
*consistent*: the rules of the application still hold after the transaction, for example "money is never
created". The D stands for *durable*: once `commit` has returned, the data survives a crash. The
pseudocode round is about A and I.

## 3. What "correct" means: serializable

We need an exact test that says whether a mixed execution is acceptable. The reasoning goes in three
steps:

1. Running transactions one at a time is always safe. No transaction can ever see another one half done.
2. One at a time is slow, so we want to let the steps of different transactions mix.
3. So we accept a mixed execution only if its result is one that some one-at-a-time execution could also
   have produced.

Step 3 is the definition. An execution is **serializable** if its result equals the result of running
the same committed transactions one at a time, in some order.

Apply it to section 1. There are two one-at-a-time orders: A then B, or B then A. Both give `x = 12`.
The mixed execution gave `x = 11`. No order gives 11, so that execution is not serializable.

Two details that interviewers ask about:

- **"In some order" means any order.** Suppose A does `set x = 1` and B does `set x = 2`. A then B leaves
  2, and B then A leaves 1. Both results are acceptable, because each one matches a one-at-a-time order.
  Serializable does not say which order you get.
- **Strict serializable** is a stronger promise. It adds a rule about the clock: if one transaction
  finished before another one started, it must also come first in the order. Plain serializable does not
  promise that.

## 4. How to check an execution by hand

In the round you will be asked to trace two overlapping transactions on the board and say whether the
result is serializable. This is the method. Call the transactions T1 and T2.

**Step 1: find the conflicts.** Two operations *conflict* when all three of these are true: they come
from different transactions, they touch the same key, and at least one of them is a write. Two reads
never conflict, because a read changes nothing.

**Step 2: every conflict forces an order.** Suppose T1's operation happened first. Then in any
one-at-a-time order that gives the same result, T1 must run before T2. The reason is that swapping two
conflicting operations would change what a read returns or which write lands last. Write the forced order
as an arrow: `T1 → T2` means "T1 must come before T2".

**Step 3: look for a contradiction.** If you have both `T1 → T2` and `T2 → T1`, no one-at-a-time order
can satisfy both, so the execution is not serializable. If the arrows never form such a loop, the
execution is serializable, and the arrows tell you the order.

The execution from section 1, with A and B as the two transactions. The number on the left is the order
in time: line 1 happens first and line 4 happens last. The letter says which transaction did that step:

```
1   A: read x
2   B: read x
3   A: write x
4   B: write x
```

- Lines 2 and 3: B reads `x`, and later A writes `x`. So `B → A`.
- Lines 1 and 4: A reads `x`, and later B writes `x`. So `A → B`.
- `A → B` and `B → A` contradict each other. Not serializable.

The textbook name for this drawing is a *precedence graph*, and the loop is called a *cycle*.

## 5. Names for what goes wrong

An **anomaly** is a named kind of wrong result. Interviewers use the names, so you need to connect each
name to a small example.

**Lost update.** This is section 1. Two transactions read the same value, and each writes a new value
that is based on what it read. The second write replaces the first one without ever having seen it.

**Dirty read.** T2 reads a value that T1 has written but not committed. Then T1 rolls back.

```
T1: set x = 5            (not committed)
T2: get x → 5
T1: rollback             x goes back to its old value
```

T2 now holds a 5 that officially never existed. Whatever T2 does with it is based on something false.

**Non-repeatable read.** T1 reads the same key twice and gets two different answers, because T2
committed a change in between.

```
T1: get x → 1
T2: set x = 2, commit
T1: get x → 2
```

Why it is wrong: in a one-at-a-time order T2 runs entirely before T1 or entirely after it. Either way T1
would see the same value both times.

**Phantom.** The same problem, but for a question about many rows instead of one key. T1 counts the rows
that match a condition. T2 inserts a new row that matches. T1 counts again and gets a different number.
The new row is the "phantom". It has its own name because the obvious fix fails: locking the rows that T1
read does not help, since the new row did not exist when T1 read.

**Write skew.** This is the subtle one, so expect a question on it. Two transactions read the same data,
each makes a decision from it, and then they write *different* keys. Each write is fine alone. Together
they break a rule.

```
Rule: at least one doctor must be on call.        alice = on, bob = on

T1 (for Alice): reads both → 2 on call, so Alice may leave
T2 (for Bob):   reads both → 2 on call, so Bob may leave
T1: set alice = off, commit
T2: set bob = off, commit                         Nobody is on call.
```

One at a time, the second transaction would have read "1 on call" and refused. Notice how this differs
from a lost update: no write was replaced, because the two transactions wrote different keys. So a check
that only asks "did somebody else write the key that I wrote?" cannot see it. This matters in section 9.

**Dirty write.** T2 overwrites a value that T1 has written but not committed. Every design below prevents
it, so it rarely comes up.

## 6. Way 1: one lock for the whole store

Sections 6 to 9 are four ways to build a serializable store. Each one fixes the biggest weakness of the
one before. In the interview, go in the same order and say the simple one first.

**The idea.** Serializable means "as if one at a time". The simplest way to get that is to really run one
transaction at a time.

**How.** There is a single lock for the whole store. `begin` takes it. `commit` and `rollback` release
it. Inside, the transaction buffers its writes exactly as in round 01.

**Why it is correct.** Only one transaction can be between `begin` and `commit` at any moment. So the
execution is a one-at-a-time execution, and nothing needs to be proved.

**What is wrong with it.** Two things:

- Two transactions can never run together, even when they touch completely different keys.
- A client that calls `begin` and then stops (it crashed, or it is slow) blocks everyone forever. The fix
  is a timeout: after some seconds, abort the transaction that holds the lock.

## 7. Way 2: one lock per key (two-phase locking)

**The idea.** Two transactions only disturb each other when they touch the same key. So lock single keys
and not the whole store. Transactions on different keys then run at the same time.

**Two kinds of lock.** Readers do not disturb each other, but a writer disturbs everyone. So each key has
a lock that can be held in two ways:

- A **shared lock** (written S) is taken to read a key. Many transactions can hold S on the same key at
  the same time.
- An **exclusive lock** (written X) is taken to write a key. Only one transaction can hold it, and nobody
  else can hold S on that key meanwhile.

A transaction that cannot get the lock it needs waits until the lock is free.

**When may a transaction release a lock?** It is tempting to release a lock as soon as the read or write
is done. That is not safe. Here `x = 10` and `y = 10`, and T1 releases its lock on `x` right after
reading:

```
T1: get x → 10, release the lock on x
T2: set x = 20, set y = 20, commit
T1: get y → 20
```

T1 has seen the old `x` together with the new `y`. That state never existed. Check it with the method of
section 4: T1 read `x` before T2 wrote it, so `T1 → T2`. T2 wrote `y` before T1 read it, so `T2 → T1`. The
arrows contradict each other.

The rule that prevents this gives the method its name. **Two-phase locking** means that a transaction has
two phases: first it only takes locks, then it only releases them. It never takes a lock after it has
released one. In practice you use the simplest form, **strict** two-phase locking: hold every lock until
`commit` or `rollback`, then release them all together. Holding the locks to the end has a second
benefit. Nobody can read a value that you wrote before you commit, so dirty reads are impossible.

**Check it on the lost update.** A takes S on `x` and reads 10. B takes S on `x` and reads 10. A now
wants X on `x`, but B holds S, so A waits. B wants X on `x`, but A holds S, so B waits. Neither can
continue. The wrong result is prevented, but there is a new problem: the two wait for each other forever.
This is a *deadlock*, and section 10 explains what to do about it.

**What is wrong with it.**

- Deadlocks, as you just saw.
- Phantoms. You cannot lock a row that does not exist yet. A transaction that counts rows must lock a
  whole range or the whole table.
- Readers and writers block each other, even when the reader only wants a quick look.

## 8. Way 3: no locks, check at commit (optimistic)

**The idea.** If conflicts are rare, waiting for locks is wasted time. So let every transaction run
freely, and check only at the end whether anything it relied on has changed. This is called *optimistic*
because it assumes that no conflict will happen. Locking is called *pessimistic* for the opposite reason.

**What you need.**

- Every key has a **version number**. It goes up by 1 each time a committed write changes the key.
- Every transaction keeps two private things. One is its **read set**: for each key it read, the version
  number it saw. The other is its buffer of writes, as in round 01.

**How commit works.** `commit` does two things as one indivisible step, protected by a short lock around
just this step:

1. **Validate.** For every key in the read set, look at the key's version now. If it differs from the
   version the transaction saw, somebody changed the key in the meantime. The transaction's decisions
   were based on old data, so it fails. The client runs the whole transaction again from the start.
2. **Apply.** If every version still matches, write the buffered values into the store and raise the
   versions of those keys.

**Why it is correct.** If validation passes, nothing that the transaction read has changed since it read
it. So the result is the same as if the whole transaction had run in the single instant of its commit.
Commits happen one at a time, because of the short lock. So the one-at-a-time order is simply the order
of the commits.

**Why validate and apply must be one step.** If they were separate, another transaction could commit
between your check and your write, and your check would be out of date when you write.

**Check it on the lost update.** A and B both read `x` at version 3. A commits first: the version is
still 3, so A passes, writes 11 and raises the version to 4. B commits: it saw version 3, and the version
is now 4, so B fails. B runs again, reads 11 and writes 12. Correct.

**What is wrong with it.** When conflicts are common, transactions keep failing and being redone. A long
transaction may never get through, because some short one always changes a key it read.

## 9. Way 4: snapshots (many versions per key)

**The problem it solves.** In way 2 a reader waits for writers. In way 3 a long reader fails whenever
someone changes a key it read. But most real workloads are mostly reads, and a reader should not have to
wait or fail at all.

**The idea.** Never overwrite a value. Keep the old values too, and label each one with the time it was
committed. Then every transaction can read from a frozen picture of the store as it was at the moment the
transaction began. That frozen picture is called a **snapshot**.

**How.**

- The store has a counter of commits. Each commit gets the next number: 1, 2, 3 and so on. This number
  is the **commit timestamp**.
- Every key has a list of versions. Each version is a pair: the commit timestamp and the value.
- `begin` remembers the current value of the counter. Call it the transaction's `start_ts`.
- `get(k)` returns the transaction's own buffered write if it has one. Otherwise it returns the newest
  version of `k` whose commit timestamp is at most `start_ts`. Everything committed after the transaction
  began is ignored.
- `set(k, v)` goes into the private buffer.
- `commit` does this under a short lock. For each key the transaction wrote, it asks: has somebody else
  committed a newer version of this key since my `start_ts`? If yes, the transaction fails and must be
  retried. If no, it takes the next commit timestamp and appends its values as new versions.

The rule in `commit` is called **first committer wins**: of two transactions that wrote the same key, the
one that commits first keeps its write, and the other one must retry.

**What you get.** A transaction that only reads never waits and never fails: it reads old versions that
nobody will change. The lost update is caught too: A and B both wrote `x`, so the second one to commit
fails.

**The names.** Keeping several versions per key is called *multi-version concurrency control*, or MVCC.
The guarantee that it gives is called **snapshot isolation**.

**What it misses: write skew.** Go back to the two doctors in section 5. Both transactions begin with
a snapshot that says "2 on call". T1 writes `alice`, and T2 writes `bob`. At commit, the check looks only
at the keys that were *written*. Nobody else wrote `alice`, and nobody else wrote `bob`, so both commits
pass. Nobody is on call. So snapshot isolation is **not** serializable, and write skew is the example
that shows it. Interviewers like this point.

**How to fix it.** Three options, simplest first:

1. Validate the read set at commit as well, as in way 3. T2 read `alice`, and `alice` has changed, so T2
   fails.
2. Make the two transactions write a common key, so that the existing check catches them. For example,
   both update a row that holds the number of doctors on call.
3. *Serializable snapshot isolation*: the store records which transaction read data that another one
   overwrote, and aborts a transaction when it sees the dangerous pattern. It is enough to know the name
   and that it exists.

**Cleaning up old versions.** A version can be deleted when no running transaction can still read it:
that is, when a newer version exists that is itself old enough for every running transaction to see.

## 10. Deadlock

A **deadlock** is a group of transactions in which each one waits for a lock that another one holds, so
none can ever continue. Section 7 had one on a single key. Here is one on two keys:

```
T1: locks a
T2: locks b
T1: wants b → waits for T2
T2: wants a → waits for T1          Each waits for the other, forever.
```

There are four ways to deal with it:

- **A fixed order.** Everyone takes locks in the same order, for example sorted by key. Then T2 would
  also have asked for `a` first, and it would have waited there without holding `b`. No loop can form.
  The limit: you must know all the keys before you start. In a key-value store where `get` and `set`
  arrive one at a time, you do not. In round 05 (transfers) you do.
- **A timeout.** A transaction that has waited longer than some limit aborts and retries. This is simple.
  Its cost is that it sometimes aborts a transaction that was only waiting for a slow one.
- **Detection.** The store records who waits for whom. This record is called the *wait-for graph*. Before
  a transaction starts to wait, the store checks whether that would close a loop. If so, it aborts one
  transaction in the loop.
- **Age rules.** Every transaction gets a timestamp at `begin`, and waiting is allowed in only one
  direction of age, so a loop cannot form. There are two variants. In *wait-die*, an older transaction
  may wait for a younger one, but a younger one that needs an older one's lock aborts itself. In
  *wound-wait*, an older transaction forces the younger holder to abort, and a younger one may wait for
  an older one. It is enough to know the two names.

An aborted transaction releases all its locks and runs again from the start.

## 11. Isolation levels

Full serializability costs speed, so databases let you choose a weaker promise. Each choice has a name,
and is defined by which anomalies from section 5 it prevents. These choices are the **isolation levels**.

| Level | In plain words | Prevents | Still allows |
|---|---|---|---|
| Read uncommitted | Almost no protection | Dirty write | Dirty read and everything else |
| Read committed | You only ever read committed data | Dirty read | Non-repeatable read, lost update, phantom, write skew |
| Snapshot isolation | You read from one frozen picture (way 4) | Also non-repeatable read, lost update and most phantoms | Write skew |
| Serializable | As if one at a time (way 1, 2 or 3, or way 4 with a fix) | Everything | Nothing |

One trap: many databases call snapshot isolation "repeatable read".

## 12. Summary: redraw these from memory

The four ways to build it:

| Way | The idea | Its weak point |
|---|---|---|
| 1. One lock | Really run one at a time | Nothing runs together. A stopped client blocks everyone |
| 2. A lock per key, held to the end | Block only transactions on the same key | Deadlock, phantoms |
| 3. Optimistic | Run freely, check the versions you read at commit | Many retries when conflicts are common |
| 4. Snapshots | Read a frozen picture, check the keys you wrote at commit | Write skew: not serializable without a fix |

The anomalies:

| Anomaly | What happens | Smallest example |
|---|---|---|
| Lost update | Both read, both write from what they read. One write is replaced unseen | Both read 10, both write 11 |
| Dirty read | T2 reads a value that T1 wrote and then rolled back | T1 `set x = 5`; T2 `get x` → 5; T1 rollback |
| Non-repeatable read | T1 reads a key twice and gets two answers | T1 reads 1; T2 sets 2 and commits; T1 reads 2 |
| Phantom | T1 asks a question about many rows twice. T2 inserted a matching row in between | A count of pending jobs changes |
| Write skew | Both read the same data, then write different keys. Together they break a rule | Two doctors both go off call |
| Dirty write | T2 overwrites a value that T1 has not committed | Rarely asked |

The isolation levels are the table in section 11.

## 13. Sentences to have ready

Each one is a line you can say in the round, with the section that explains it.

- "I will start with one lock for the whole store. It is serializable because transactions really do run
  one at a time. Then I will make the locking finer." (Section 6)
- "Before I change it, let me take two transactions that overlap and trace them on the board."
  (Section 4)
- "This is serializable in the order of the commits, because the check and the write happen as one step
  under one lock." (Section 8)
- "Snapshot isolation is not serializable. The example that shows it is write skew." (Section 9)
- "A transaction that failed must run again from the start, because what it read is out of date."
  (Section 8)

## 14. The same ideas in the two design rounds

The design rounds use other words for the same problems. `notes/02-job-execution.md` explains those words
in full. Come back to this list after you have read it.

- **Two workers both try to take the same job.** This is a lost update. The fix is way 3 in small: "set
  the owner of this job, but only if it has no owner yet". The database runs that as one step, so exactly
  one worker succeeds.
- **A worker was paused for a long time, the job was given to another worker, and now the first one wakes
  up and writes its result.** This is a write that is based on out-of-date data. The fix is a version
  check: every time the job is handed out it gets the next attempt number, and a write that carries an
  old attempt number is refused. That number is called a *fencing token*.
- **A client sends the same request twice, because the first answer got lost.** The write would happen
  twice. The fix: the request carries an id that the client chose, and the store refuses a second insert
  with the same id. That id is called an *idempotency key*.
- **A pipeline stage crashes while it is writing its output file.** Half a file is a failure of "all or
  nothing". The fix: write under a temporary name and rename the file at the end, because a rename
  happens completely or not at all.
- **"Mark the job done" and "store the result" are two separate writes.** A crash between them leaves a
  job that is done with no result. The fix: put both in one transaction, or arrange that a single write
  decides both.

## 15. Surviving a crash: the write-ahead log

Everything so far keeps the store in memory. This section is about a follow-up question that
interviewers ask after the basic store works: "what happens when the process crashes?"

**The problem.** A client commits `x = 5` and gets the answer OK. One second later the process crashes.
Memory is gone, so `x = 5` is gone. But the client was told OK. Section 2 called the guarantee that is
broken here *durable*: once `commit` has returned, the data survives a crash.

**The simplest fix, and why it fails.** On every commit, write the whole store to a file. Two things go
wrong. First, it is slow: a store of a million keys is written again for a change to one key. Second, a
crash in the middle of the write leaves half a file, and now even the old data is lost.

**The fix: write only the change, at the end of a file.** Keep a file that only grows. On commit, add
one record to its end. The record holds the writes of that transaction. Adding to the end of a file is
called an *append*. The file is called a **write-ahead log**. "Ahead" means: the record is written
before the change is applied to the store in memory.

**One detail decides whether it works.** When a program writes to a file, the operating system first
keeps the bytes in its own memory and puts them on the disk later. A crash of the machine loses those
bytes. A call named **sync** forces them onto the disk and returns only when they are there. So the
order inside `commit` is fixed:

```
commit(txn):
    record = { id: txn.id, writes: txn.writes }   # a delete is a write of the tombstone
    log.append(record, checksum(record))          # 1. write the record at the end of the log
    log.sync()                                    # 2. force it onto the disk
    for key, value in txn.writes:                 # 3. only now change the store in memory
        store[key] = value
    return OK                                     # 4. only now tell the client
```

A *checksum* is a small number computed from the bytes of the record. It lets a reader notice a record
that was only half written.

**Starting again after a crash.** The store starts empty. Read the log from the first record to the
last and apply each record in order. This is called *replay*. The last record may be cut off, because
the crash came in the middle of step 1. Its checksum does not match, so it is ignored. That is correct:
that `commit` never reached step 4, so no client was told OK.

Check the three moments at which a crash can come:

| Crash comes | What is on disk | After replay | Correct because |
|---|---|---|---|
| Before step 2 finished | No record, or half of one | The transaction is gone | The client never got OK |
| After step 2, before step 4 | The full record | The transaction is there | Nothing was promised, and being there breaks nothing |
| After step 4 | The full record | The transaction is there | The client got OK, and the data survived |

The middle row has one consequence. The client got no answer, so it does not know whether its commit
happened. If it sends the same request again, the write would happen twice. The fix is the idempotency
key from section 14.

**What about transactions that were still open?** Nothing of them is in the log. Their writes were only
in their own private layer in memory. The crash removes them, which is the same as a rollback.

**Problem: sync is slow.** One sync takes a few milliseconds on a fast disk. (This is a rough figure;
say it as an assumption.) With one sync per commit, the store commits only a few hundred times per
second. The fix is called **group commit**. Commits that arrive close together append their records, and
then one sync covers all of them. Each of those commits still returns only after the sync, so the
promise holds. The other choice is to answer OK before the sync. That is faster, but a crash can lose
the commits of the last few milliseconds. Say which one you choose and what it costs.

**Problem: the log grows forever.** Replay then takes longer and longer. The fix: now and then, write
the whole store to a new file. This file is called a *snapshot* here (not the same thing as the
snapshots of section 9). Write it under a temporary name and rename it at the end, so that a crash never
leaves half a snapshot. Note which log record it includes. All older log records can be deleted. Starting
again is then: load the newest snapshot, and replay only the records after it.

**One more step that interviewers take: several machines.** One machine cannot hold all keys. So the
keys are divided among machines, for example by a hash of the key. Each machine has its own log. A
transaction that writes keys on two machines must commit on both or on neither. The usual way is
*two-phase commit*: a coordinator asks each machine to write a "prepared" record to its log, and it
tells them to commit only when all have done so. The weakness: if the coordinator dies after the
prepare, the machines must wait, with their locks held.

**Sentences to have ready.**

- "Append the record, sync, apply to memory, then answer. In that order."
- "After a crash I replay the log and ignore a last record whose checksum is wrong."
- "One sync per commit limits the rate, so I let several commits share one sync."
- "A snapshot now and then keeps the log short."
