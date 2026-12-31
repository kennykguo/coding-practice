# Key: No waiting

Diagram: [diagram.excalidraw](diagram.excalidraw). Open it after your attempt and compare it with your own drawing.

This key is a model answer, in the order you would give it in the round. It starts from the rule in the
prompt, "a transaction must never wait", and adds one piece at a time. Every piece comes after the
problem that makes it necessary. The same ideas are explained more slowly in section 8 of
`notes/01-transactions.md`.

## Clarify

The mock tool reads this list, so its format is fixed. Each line is: words that may appear in your
question | what the interviewer answers.

- conflict, how often, contention | Rare. Most transactions touch different keys.
- retry, who, automatic, fail | `commit` returns CONFLICT. The caller runs the whole transaction again.
- lock, any lock, mutex at all | You may use a short internal lock. No lock may be held across calls by a client.
- read, version, stale, snapshot | What a transaction reads while it runs is up to you. Tell me what it can see.
- blind, write without read | A transaction may write a key it never read.
- long, slow, big | Some transactions are long and read hundreds of keys.
- delete, missing, absent | Treat a missing key as version 0.

## Reference

### Step 1: say what is asked, and ask what happens on a conflict

Two phrases in the prompt decide everything.

- **"Serializable."** Say the definition first: the result is the same as if the committed transactions
  had run one at a time, in some order.
- **"A transaction must never wait for another transaction's lock while it runs."** This rules out the
  design of round 02. There, a transaction takes a lock on every key it touches and keeps it to the end,
  and other transactions wait for it.

So every transaction must be free to read and write without asking anyone. Running freely can produce
wrong results, and step 3 shows one. But the prompt also gives the way out: a transaction is allowed to
*fail at commit*. That leads to the plan for this round. Let every transaction run without waiting. At
`commit`, check whether its result may count. If not, fail it, and let it run again.

A design like this is called **optimistic**, because it assumes that conflicts will not happen and only
checks at the end. A design with locks is called **pessimistic**, because it assumes that conflicts will
happen and makes transactions wait in advance.

Three questions to ask before you write:

- **"What does the caller do when `commit` fails?"** `commit` returns CONFLICT, and the caller runs the
  whole transaction again from `begin`. It must be the whole transaction: the values that it read are out
  of date, so everything that it computed from them is out of date too.
- **"May I use any lock at all?"** A short internal lock is allowed. What is forbidden is a lock that
  stays held between two calls of a client.
- **"How often do transactions conflict?"** Rarely. Most transactions touch different keys. That is the
  situation in which an optimistic design pays off.

In the pseudocode below, `t` is the transaction. Each client gets its own `t` from `begin` and passes it
to every later call.

### Step 2: writes stay private until commit

**The problem.** A transaction that may still fail at `commit` must leave no trace when it does. If `set`
wrote into the store, a failed transaction would have to take its writes back, and other transactions
could already have read them.

**The fix.** Each transaction has a private hash table, `t.writes`. This is the same buffer as in
round 01. `set` writes into it. `get` looks there first, so a transaction sees its own writes. `commit`
copies the buffer into the store. A transaction that fails or is rolled back just throws the buffer away.
So nothing of a transaction is visible to anyone else before its commit.

### Step 3: what still goes wrong

Buffers alone are not enough. Take `x = 10` and two transactions that each want to add 1:

```
1   T1: get x → 10
2   T2: get x → 10
3   T1: set x 11        in T1's buffer
4   T2: set x 11        in T2's buffer
5   T1: commit          store: x = 11
6   T2: commit          store: x = 11        one of the two additions is lost
```

One at a time, the result would be 12. Look at what exactly went wrong. At line 6, T2 writes a value that
it computed from `x = 10`. But `x` is not 10 any more. T2 commits a result that is based on a value that
is out of date. If T2 could notice that at line 6, it could fail there and run again.

So `commit` has to answer one question: **"has any key that I read been changed since I read it?"**

### Step 4: how to notice a change

Answering that question needs two things.

**First, the store must record that a key was changed.** Every key gets a counter next to its value. The
counter goes up by 1 each time a commit writes the key. This counter is called the **version** of the
key. So the store maps each key to a pair: (value, version). A key that is not in the store counts as
version 0.

Why not simply compare the value at commit with the value that was read? Because a value can change and
change back. Suppose a key goes from 5 to 7 and back to 5. A comparison of values says "unchanged",
although two commits wrote the key in between. The version has gone up by 2. The question was "did
anybody write this key?", and only the version answers it.

**Second, the transaction must remember what it saw.** Each time `get` reads a key from the store, the
transaction notes the version that the key had at that moment. It keeps these notes in a second private
table, `t.reads`, which maps a key to the version seen. This table is called the **read set**.

One detail in `get`. The value and the version of a key must be read together, as one step. Otherwise a
commit could happen between the two reads, and the transaction would note an old version next to a new
value. So `get` takes the short internal lock for this one read. The lock is held for a few instructions
and never across two calls, so the rule of the prompt is kept.

### Step 5: commit checks and writes as one step

`commit` now has two parts.

1. **Validate.** For every key in the read set, compare the key's version now with the version that was
   noted. If any of them differs, return CONFLICT and change nothing.
2. **Apply.** If all of them match, write every buffered value into the store, and raise the version of
   each written key by 1.

**The two parts must happen as one indivisible step.** Here is what happens when they do not. Both
transactions of step 3 have read `x` at version 3:

```
1   T1: validate     x is at version 3, and T1 saw 3 → passes
2   T2: validate     x is at version 3, and T2 saw 3 → passes
3   T1: apply        x = (11, version 4)
4   T2: apply        x = (11, version 5)        the lost update is back
```

T2's check was true at line 2 and false by line 4. So there is one lock, `commit_lock`, around both
parts. Only one transaction can be inside `commit` at a time.

This lock does not break the rule of the prompt. It is held only inside a single call, and that call is a
short loop over the keys of one transaction. No transaction ever waits while a client is thinking.

### Step 6: the whole pseudocode

`store` maps a key to a pair of value and version. `commit_lock` is the short internal lock. `t.reads` is
the read set and `t.writes` is the buffer. `version_of(k)` is the version stored with `k`, or 0 when `k`
is not in the store.

```
store = {}                # key -> (value, version). A key that is not in the table has version 0
commit_lock = Mutex()     # held inside one get or one commit, never across two calls

begin(t):
    t.reads = {}          # read set: key -> version seen at the first read
    t.writes = {}         # buffer: key -> new value

get(t, k):
    if k in t.writes:
        return t.writes[k]                       # own write. Nothing from the store is used
    with commit_lock:                            # value and version are read together (step 4)
        if k in store: (value, version) = store[k]
        else:          (value, version) = (None, 0)
    if k not in t.reads:
        t.reads[k] = version                     # first read of k: note the version
    else if t.reads[k] != version:               # k has changed since my first read of it
        fail t now and tell the caller to retry  # optional: commit would return CONFLICT anyway
    return value

set(t, k, v):
    t.writes[k] = v                              # private until commit (step 2)

commit(t):
    with commit_lock:                            # validate and apply are one step (step 5)
        for k, seen in t.reads:                  # validate
            if version_of(k) != seen:            # somebody committed a write to k after I read it
                return CONFLICT                  # nothing was written. The caller runs t again
        for k, v in t.writes:                    # apply
            store[k] = (v, version_of(k) + 1)
    return OK

rollback(t):
    drop t.reads and t.writes                    # the store was never touched
```

Two remarks on the code.

- **A transaction may write a key that it never read.** This is called a **blind write**. Such a key is
  not in the read set, so nothing is checked for it. That is correct. The written value was not computed
  from the key's old value, so there is nothing that could be out of date. Its version still goes up, so
  that transactions which read the key notice the write.
- **The optional line in `get`.** If a transaction reads a key a second time and the version has changed,
  it already knows that its commit will fail. It may stop at once and save the rest of the work.

Keep talking while you write. Say which problem each line solves. If the interviewer gives a hint, use it
at once and say what it changes.

### Step 7: why it is serializable, and in which order

The interviewer will ask for this argument. Give it as a chain.

1. A transaction that commits has passed validation. So for every key it read, the version at its commit
   equals the version it saw.
2. So nobody committed a write to any of those keys between the read and the commit.
3. So every value that the transaction read is still the value that the key has at the instant of its
   commit.
4. Its own writes are applied at that same instant, under the same lock.
5. So the transaction behaves exactly as if all of its reads and all of its writes had happened at the
   instant of its commit.
6. Commits happen one at a time, because of the lock. So the committed transactions behave as if they had
   run one at a time, in the order of their commits.

The sentence to say: "It is serializable, and the order is the commit order, because the check and the
write are one step under one lock."

### Step 8: what a transaction can see while it runs

The interviewer said that this is your choice, and that you must be able to describe it. With the code
above, a running transaction sees:

- its own writes;
- for any other key, the newest committed value at the moment of that `get`. It never sees an uncommitted
  value, because uncommitted values live only in private buffers.

There is a weakness here, and you should name it yourself. Two `get` calls happen at two different
moments, and another transaction can commit between them. So the values that one transaction reads may
come from two different states of the store. Together they can form a combination that never existed.
Trace 4 shows it.

Such a transaction will fail at `commit`, so its result never counts. But it has to reach `commit` first.
Until then its code runs on values that do not fit together, and it may divide by zero or loop forever.
There are two fixes:

- Let every transaction read from a snapshot, which is a frozen picture of the store taken at its
  `begin`. That is round 04.
- Check on every read: each `get` validates the whole read set again and fails the transaction at once if
  anything has changed. The cost is that each `get` takes time in proportion to the number of keys read
  so far.

## Traces to do by hand

Write the version next to every value, as below. `v3` means version 3.

**Trace 1: the lost update is caught.** `x` is 10 at version 3. Both transactions want to add 1.

```
1   T1: get x → 10          T1.reads = {x: v3}
2   T2: get x → 10          T2.reads = {x: v3}
3   T1: set x 11            T1.writes = {x: 11}
4   T1: commit              validate: x is at v3, T1 saw v3 → passes.   store: x = (11, v4).   OK
5   T2: set x 11            T2.writes = {x: 11}
6   T2: commit              validate: x is at v4, T2 saw v3 → CONFLICT.   nothing is written
7   T2 runs again: begin, get x → 11 (v4), set x 12
8   T2: commit              validate: x is at v4, T2 saw v4 → passes.   store: x = (12, v5).   OK
```

It shows that the second commit fails, and that the retry produces the correct 12. The file
`diagram.excalidraw` in this folder is a drawing of this trace.

**Trace 2: write skew is caught.** The rule of the application is `a + b ≥ 1`. Think of two doctors, where
1 means "on call" and at least one must be on call. `a = 1` and `b = 1`, both at version 1. Each
transaction reads both keys and, if the sum is 2, sets its own key to 0.

```
1   T1: get a → 1, get b → 1       T1.reads = {a: v1, b: v1}.   sum is 2, so T1 may leave
2   T2: get a → 1, get b → 1       T2.reads = {a: v1, b: v1}.   sum is 2, so T2 may leave
3   T1: set a 0                    T1.writes = {a: 0}
4   T2: set b 0                    T2.writes = {b: 0}
5   T1: commit                     validate: a at v1, b at v1 → passes.   store: a = (0, v2).   OK
6   T2: commit                     validate: a is at v2, T2 saw v1 → CONFLICT
7   T2 runs again: get a → 0, get b → 1.   sum is 1, so T2 may not leave.   b stays 1
```

The two transactions wrote different keys, so a check of the written keys alone would have let both
through. It is caught here because the **reads** are validated: T2 read `a`, and `a` has changed.

**Trace 3: a transaction that only reads can fail too.** `a = 10` and `b = 10`, both at version 1. R only
reads. W changes both keys.

```
1   R: get a → 10                  R.reads = {a: v1}
2   W: set a 20, set b 20, commit  store: a = (20, v2), b = (20, v2)
3   R: get b → 20                  R.reads = {a: v1, b: v2}
4   R: commit                      validate: a is at v2, R saw v1 → CONFLICT
```

R saw `a = 10` together with `b = 20`, a combination that never existed. So it is right that R fails. The
other choice is to let a transaction that wrote nothing skip validation. Then it never fails, but it may
return a result that was computed from such a combination, and that is not serializable. Say which one
you choose. The prompt asks for serializable, so choose validation.

**Trace 4: the damage can happen before commit.** The rule of the application is that `a` is always
larger than `b`. `a = 4` and `b = 2`, both at version 1. T1 computes `100 / (a − b)`.

```
1   T1: get a → 4                  T1.reads = {a: v1}
2   T2: set a 6, set b 4, commit   store: a = (6, v2), b = (4, v2).   the rule holds: 6 > 4
3   T1: get b → 4                  T1.reads = {a: v1, b: v2}
4   T1: computes 100 / (4 − 4)     division by zero, before T1 ever reaches commit
```

T1 would have failed at `commit`, because `a` is at version 2 and T1 saw version 1. But the error happens
earlier. This is the weakness of step 8.

## Follow-ups

Questions that the interviewer may ask next, each with the reasoning.

- **"Every commit goes through one lock. Is that not a bottleneck?"** First say that the lock is held only
  for a short loop, so it goes a long way. If it is still too slow, here is the next step. At `commit`, a
  transaction knows all of its keys: the read set and the write set. So it can lock just those keys, and
  not the whole store. Two transactions with no key in common then commit at the same time. Each
  transaction takes its key locks in sorted order. A deadlock, where two transactions wait for each other
  forever, needs one of them to hold a later key while it waits for an earlier one. With one fixed order
  that cannot happen. A `get` takes the lock of the one key that it reads, for the moment of the read.
  All these locks are held only inside a single call, so the rule of the prompt is kept.
- **"A long transaction reads 500 keys and never manages to commit."** The cause: the transaction fails
  if any one of its 500 keys is written before it commits, and short transactions always finish first.
  When a transaction is kept from ever finishing like this, it is called **starvation**. There are two
  fixes. After a fixed number of failures, run the transaction with locks as in round 02, so that the
  others wait for it. Or give it priority: when another transaction's commit would write a key that the
  long transaction has read, that other transaction gets CONFLICT. Both fixes make other transactions
  wait or fail, and that is the price.
- **"When is this design the wrong choice?"** When conflicts are common. Every conflict throws away a
  whole transaction's work and runs it again, and the retry can fail again. With many conflicts that
  costs more than waiting for a lock would. Then use locks.
- **"The value goes from 5 to 7 and back to 5 between my read and my commit."** The version has gone up
  twice, so validation fails, as it should. A comparison of values would have missed it. This is why step
  4 uses versions.
- **"A key is deleted and created again between my read and my commit."** This breaks the code above if a
  delete removes the entry. Example: `k` is ("red", version 1), and T reads it and notes version 1.
  Another transaction deletes `k`, so the entry is gone and `k` counts as version 0. A third one sets `k`
  to "blue", which gives version 0 + 1 = 1. T validates: version 1 equals version 1, so T passes, although
  the value it read is gone. The fix: a delete does not remove the entry. It writes a tombstone, which is
  a marker for "deleted", and raises the version like any other write. Then the delete gives version 2 and
  the new value gives version 3, and T fails.
- **"Where does this idea appear in the design rounds?"** In the conditional write on a job row:
  `update job set ... where id = ? and attempt = ?`. A worker reads the row and remembers the attempt
  number. It works without holding any lock. At the end its write counts only if the attempt number is
  still the same. That is one optimistic transaction with a read set of a single row, and the database
  does the validate and the apply as one step.

## Curveballs

The mock tool asks these during the round. The number in brackets is the minute. Model answers follow in
the next section.

- [9] What is a transaction allowed to see while it runs?
- [17] Why is this serializable? Give me the order.
- [23] Two transactions read a and b, and each writes a different one. What does yours do?
- [29] Everybody commits through one lock. I have 64 cores.
- [35] A transaction that reads 500 keys never manages to commit. Fix it.
- [40] A key is deleted and created again between my read and my commit.

## Answers to the curveballs

**"What is a transaction allowed to see while it runs?"** Its own writes, and otherwise the newest
committed value of each key at the moment it reads that key. It never sees uncommitted data. But its
reads happen at different moments, so it can see a combination of values that never existed together.
Such a transaction fails at commit, but its code may misbehave before that. The fix is to read from a
snapshot, or to validate on every read. (Step 8 and trace 4.)

**"Why is this serializable? Give me the order."** Give the chain of step 7. A transaction that passes
validation read values that are all still current at the instant of its commit, and its writes are
applied at that same instant. So it behaves as if it ran entirely at that instant. Commits happen one at
a time under the lock, so the order is the commit order.

**"Two transactions read a and b, and each writes a different one. What does yours do?"** The first one to
commit passes. The second one fails, because it read a key that the first one wrote, and the version of
that key has changed. It runs again, sees the new values and decides differently. This is trace 2. It
works because the reads are validated, and not only the writes.

**"Everybody commits through one lock. I have 64 cores."** The lock is held only for a short loop. The
next step is to lock only the keys of the read set and the write set, in sorted order. Transactions with
no key in common then commit in parallel, and the fixed order rules out deadlock. (First follow-up.)

**"A transaction that reads 500 keys never manages to commit. Fix it."** That is starvation. After a few
failures, either run that transaction with locks so that the others wait for it, or give it priority so
that transactions which conflict with it fail instead. Say the price: other transactions now wait or
fail. (Second follow-up.)

**"A key is deleted and created again between my read and my commit."** If a delete removes the entry,
the new key starts at version 1 again, and my validation can pass by mistake. So a delete writes a
tombstone and raises the version. The versions of a key then only ever go up, and the validation fails as
it should. (Fifth follow-up.)

## Rubric

After the round, the mock tool asks you about these one by one. Answer yes only for what you said aloud
or drew.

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
