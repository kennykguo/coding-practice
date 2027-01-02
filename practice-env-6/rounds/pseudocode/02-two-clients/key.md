# Key: Two clients

Diagram: [diagram.excalidraw](diagram.excalidraw). Open it after your attempt and compare it with your own drawing.

## Clarify

The mock tool reads this list, so its format is fixed. Each line is: words that may appear in your
question | what the interviewer answers.

- serializable, mean, guarantee, isolation | Tell me what you think it means first.
- block, wait, abort, retry | Either is fine. A transaction may wait, or be aborted and told to retry.
- thread, process, machine, distributed | Threads in one process.
- how many, contention, conflict | Many readers, few writers. Most transactions touch 2 or 3 keys.
- know keys, declare, upfront | No. A transaction decides what to read as it goes.
- long, slow client, timeout | Yes, a client can begin a transaction and go away for a minute.
- range, scan, count, all keys | Only single-key get and set for now.
- performance, fast, throughput | Correct first. Then tell me how you would make it faster.

## Reference

This is a model answer, in the order you would give it in the round. The ideas are explained in sections
6, 7 and 10 of `notes/01-transactions.md`. This page adds the pseudocode.

### Step 1: say what serializable means

Before you write anything, say: "Serializable means that the result is the same as if the committed
transactions had run one at a time, in some order." Everything that follows is a way to make that
sentence true.

### Step 2: version 1, one lock for the whole store

The simplest way to get "as if one at a time" is to really run one at a time. So there is one lock,
called `big`. `begin` takes it, and `commit` or `rollback` releases it. In this pseudocode `t` is the
transaction: each client gets its own `t` from `begin`.

```
big = Mutex()

begin(t):      big.acquire()
               t.writes = {}                  # private buffer of writes, as in round 01

get(t, k):     if k in t.writes: return t.writes[k]
               return store.get(k)

set(t, k, v):  t.writes[k] = v

commit(t):     copy t.writes into store
               big.release()

rollback(t):   big.release()                  # the buffer is dropped, the store was never touched
```

**Why it is correct.** Only one transaction can be between `begin` and `commit` at any moment. So the
execution really is one at a time.

**What is wrong with it.** The interviewer will ask. There are two answers:

- Two transactions never run together, even when they touch different keys.
- A client that calls `begin` and then goes away keeps the lock, and everyone else is stuck. The fix is a
  timeout that aborts the transaction which holds the lock.

### Step 3: version 2, one lock per key

**The idea.** Two transactions only disturb each other when they touch the same key. So lock single keys.

Each key can be locked in two ways. A **shared** lock, written S, is taken to read. An **exclusive**
lock, written X, is taken to write. The rules for who may hold what:

- A transaction may take S on a key if no *other* transaction holds X on it. Several transactions can
  hold S together.
- A transaction may take X on a key only if no *other* transaction holds anything on it. If the
  transaction itself already holds S and is the only holder, its S is turned into X. This is called an
  *upgrade*.

**What the store has to remember.** There are two different kinds of lock in this design, and it helps
to keep them apart:

- The S and X locks are held for a long time, until the transaction ends. They are not real mutexes.
  They are entries in a table that says which transaction holds which key.
- `table_mutex` is a real mutex. It protects that table for the few instructions that read or change it.

```
locks = {}        # key -> entry.   entry.mode = S or X.   entry.holders = the transactions that hold it
table_mutex       # a real mutex that protects the locks table
changed           # a condition variable. Waiting transactions sleep on it. It is signalled at every release
```

**Taking a lock.** If the transaction may not have the lock yet, it sleeps and tries again when something
was released.

```
acquire(t, k, mode):
    with table_mutex:
        while t may not hold k in this mode:           # the two rules above
            if waiting here would create a deadlock:   # step 4 explains how to know
                abort(t)                               # releases everything that t holds
                raise Retry                            # the client runs the transaction again
            wait on changed                            # sleep. table_mutex is given up while asleep
        add t to locks[k].holders, with this mode
        t.held.add(k)                                  # remember it, for the release at the end
```

**The operations.** They are version 1 with `acquire` added, and with one release at the end.

```
get(t, k):       if k in t.writes: return t.writes[k]
                 acquire(t, k, S)
                 return store.get(k)

set(t, k, v):    acquire(t, k, X)
                 t.writes[k] = v

commit(t):       copy t.writes into store
                 release_all(t)

rollback(t):     release_all(t)                # nothing was copied into the store, so nothing to undo

release_all(t):  with table_mutex:
                     remove t from the holders of every key in t.held
                     signal changed            # wake the waiters so that they try again
```

**Three things to say about version 2.**

- A transaction takes locks while it runs and releases all of them at the end. It never takes a lock
  after it has released one. That is **two-phase locking**, and because everything is held to the very
  end it is the **strict** form.
- Because X locks are held until `commit`, nobody can read a value before it is committed.
- **Why it is serializable.** Take two transactions that conflict on a key, which means that both touch
  it and at least one writes it. They cannot both hold the key in conflicting modes. So one of them has
  to wait until the other has finished. The one that commits first is completely before the other one.

### Step 4: deadlock

Version 2 can deadlock: two transactions wait for each other forever. Traces 1 and 2 below show how.
There are four ways to deal with it (section 10 of the notes), and you should pick one for this store:

- A fixed lock order does not work here. It needs all the keys in advance, and this store only learns
  the keys as `get` and `set` arrive.
- **Detection** works. The store knows who waits for whom: T1 waits for T2 when T2 holds a lock that T1
  asked for. Before T1 goes to sleep in `acquire`, follow these "waits for" links from the holders of the
  key. If the links lead back to T1, sleeping would close a loop, so abort one transaction of the loop.
- A **timeout** also works and is less code: abort a transaction that has waited too long.
- Age rules (wait-die, wound-wait) work too. Name them and move on.

## Traces to do by hand

Each trace shows one thing. Write the locks next to every line, as below.

**Trace 1: the lost update becomes a deadlock, and then a correct result.** `x = 10`. Both transactions
want to add 1.

```
1   T1: get x       T1 takes S on x and reads 10
2   T2: get x       T2 takes S on x and reads 10        (S together with S is allowed)
3   T1: set x 11    T1 wants X on x. T2 holds S, so T1 waits for T2
4   T2: set x 11    T2 wants X on x. T1 holds S, so T2 would wait for T1.
                    T1 already waits for T2. That is a loop: a deadlock
5   abort T2        T2 releases its S. Now T1 gets X, buffers 11 and commits. x = 11
6   T2 runs again   T2 reads 11, writes 12 and commits. x = 12. Correct
```

**Trace 2: a deadlock on two keys.**

```
1   T1: set a       T1 takes X on a
2   T2: set b       T2 takes X on b
3   T1: set b       T1 wants X on b. T2 holds it, so T1 waits for T2
4   T2: set a       T2 wants X on a. T1 holds it. T2 would wait for T1, and T1 waits for T2: a loop
5   abort T2        T2 releases b. T1 gets X on b, commits and releases everything
```

The file `diagram.excalidraw` in this folder is a drawing of this trace.

**Trace 3: no dirty read.**

```
1   T1: set x 5     T1 takes X on x. The 5 is in T1's buffer
2   T2: get x       T2 wants S on x. T1 holds X, so T2 waits
3   T1: rollback    T1 releases X. The 5 is thrown away
4   T2 continues    T2 takes S and reads the old value. It never saw the 5
```

**Trace 4: why a lock may not be released early.** Suppose that a transaction released its S lock right
after the read. `x = 10` and `y = 10`.

```
1   T1: get x → 10      T1 takes S on x, reads, and releases it at once
2   T2: set x 20        T2 takes X on x
3   T2: set y 20        T2 takes X on y
4   T2: commit          x = 20, y = 20. T2 releases its locks
5   T1: get y → 20      T1 takes S on y and reads the new value
```

T1 has seen `x = 10` together with `y = 20`. That state never existed. In order terms: T1 read `x` before
T2 wrote it, so T1 must be before T2. T2 wrote `y` before T1 read it, so T2 must be before T1. Both
cannot be true, so no one-at-a-time order gives this result. With strict two-phase locking T1 would
still hold S on `x` at line 2, and T2 would have to wait.

## Follow-ups

Questions that the interviewer may ask next, each with the reasoning.

- **"A stream of readers keeps one writer waiting forever. What do you do?"** The cause: every new reader
  is allowed in, because S goes together with the S locks already held. So the key is never free for the
  writer. The fix: a queue per key. Once a writer is waiting, new readers wait behind it.
- **"The deadlock in trace 1 will happen all the time. Can you avoid it?"** Yes. It happens because both
  transactions take S first and want X later. If a transaction is going to write the key, let it take X
  already at the first read. This is called "read for update". The second transaction then waits at its
  read, and there is no loop.
- **"I add an operation that counts all keys. Is it still serializable?"** No. T1 counts and gets 5. T2
  inserts a new key and commits. T1 counts again and gets 6. T1's S locks are on the 5 keys that existed,
  and they do not stop a sixth from being inserted. This is the *phantom*. The fix: the count takes a
  lock on the whole table (or on a range of keys), and every insert must take that lock too.
- **"How would you make it faster when most transactions only read?"** Stop readers from taking locks at
  all: keep old versions of every value and let each transaction read from a snapshot. That is round 04.
- **"A client crashes while it holds locks."** The locks would be held forever. Give every transaction a
  time limit, and abort it when the limit passes.
- **"Without locks: which conflicts would you detect at commit?"** Let every key carry a version number
  that goes up by 1 on each committed write. A transaction remembers the version of every key it read.
  At commit, under one short lock, it checks that each of those versions is still the same. If one
  changed, another transaction committed a write to something this one read, so this one fails and runs
  again. If none changed, its writes are applied. Checking only the keys it *wrote* is not enough: the
  lost update of section 1 would pass, and so would write skew. Round 03 writes this out.

## Curveballs

The mock tool asks these during the round. The number in brackets is the minute. Model answers follow in
the next section.

- [8] Before you write anything: what does serializable mean?
- [16] Good, that works. What is wrong with it?
- [22] Two transactions both read x and then both write x. Trace it with your locks.
- [28] You have a deadlock. What are your choices, and which one here?
- [34] Can I release a read lock as soon as I am done reading that key? Show me why or why not.
- [40] I add a count of all keys. Is it still serializable?

## Answers to the curveballs

**"Before you write anything: what does serializable mean?"** The result is the same as if the committed
transactions had run one at a time, in some order. Add that "some order" means any order: the store does
not promise which one. (Step 1.)

**"Good, that works. What is wrong with it?"** This is asked about the single lock of version 1. Two
things: no two transactions ever run together, even on different keys. And a client that begins a
transaction and then goes away blocks everyone, so the lock needs a timeout. (Step 2.)

**"Two transactions both read x and then both write x. Trace it with your locks."** This is trace 1. Both
take the shared lock and read 10. Each then wants the exclusive lock and waits for the other one to give
up its shared lock. That is a deadlock. One of them is aborted and runs again, and the final value is 12.

**"You have a deadlock. What are your choices, and which one here?"** Four choices: a fixed lock order, a
timeout, detection, and age rules. A fixed order is not possible here, because the store does not know
the keys of a transaction in advance. Choose detection, or a timeout if you want less code. (Step 4.)

**"Can I release a read lock as soon as I am done reading that key? Show me why or why not."** No. Show
trace 4: a transaction reads `x`, releases the lock, and later reads `y`. In between, another transaction
changes both and commits. The first one has now seen the old `x` together with the new `y`, a state that
never existed.

**"I add a count of all keys. Is it still serializable?"** No. A transaction counts 5 keys. Another one
inserts a sixth key and commits. The first one counts again and gets 6. Locks on the 5 existing keys do
not stop the insert. The count needs a lock on the whole table, and every insert must take that lock
too. (Follow-ups, third question.)

## Rubric

After the round, the mock tool asks you about these one by one. Answer yes only for what you said aloud
or drew.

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
