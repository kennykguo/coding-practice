# Solution: check at commit that nothing you read has changed

The design from [attempt 1](attempts/attempt-1.md) with the fixes added. The changed lines are marked.

## Version 1: one lock for the whole store

Say first: "Serializable means the result is the same as running the transactions one at a time, in
some order. So first I will really run them one at a time."

```
begin()      acquire the global lock, undo_log = []
get(k)       return hash_table[k]
set(k, v)    add (k, old value) to undo_log, then write v
commit()     release the lock
rollback()   put the old values back, newest to oldest, then release the lock
```

What is wrong with it: nothing runs at the same time, and one client that stalls blocks everyone.

## Version 2: no lock while the transaction runs

```
hash_table = {key: (value, timestamp)}
clock = 0                                         # changed: a counter of commits, not the real time
commit_lock

begin()
t = new transaction                               # added: each client has its own tables
t.read_table = {}
t.write_table = {}
t.start = clock

get(t, k)
if k in t.write_table, return that value          # added: see your own writes
add k to t.read_table
if k not in hash_table, return none               # added
return value of hash_table[k]

set(t, k, v)
t.write_table[k] = v

commit(t)
acquire commit_lock
for every k in t.read_table:
    if k in hash_table and its timestamp > t.start:
        release commit_lock                       # added: otherwise everyone is stuck
        abort: the client runs everything again from begin
new_time = clock + 1
for every (k, v) in t.write_table:
    hash_table[k] = (v, new_time)                 # changed: store the time of the commit
clock = new_time                                  # added: after the writes
release commit_lock

rollback(t)
clear t.read_table and t.write_table
```

## Trace 1: two clients add 1 to the same key

`x` starts at 10, so the right answer is 12.

```
start: x = (10, time 0), clock = 0

T1, T2: begin          both remember start = 0
T1, T2: get x → 10     both have x in their read table
T1, T2: set x 11       only in their own write tables
T1: commit             is 0 > 0? no   → x = (11, 1), clock = 1
T2: commit             is 1 > 0? yes  → release the lock, abort
T2: runs again         start = 1, reads 11, commits x = (12, 2)
```

## Trace 2: two doctors, at least one must stay on call

Each doctor checks that the other is still on, then takes only themselves off.

```
start: alice = (on, time 0), bob = (on, time 0), clock = 0

                                 read table       write table
T1, T2: begin                    start = 0 for both
T1: get alice, get bob           {alice, bob}     {}
T2: get alice, get bob           {alice, bob}     {}
T1: set alice off                {alice, bob}     {alice}
T2: set bob off                  {alice, bob}     {bob}

T1: commit    alice and bob are both at time 0        → passes
              alice = (off, 1), clock = 1
T2: commit    alice is at time 1, T2 started at 0     → abort
T2: runs again, sees only bob on call, and does not leave
```

The two doctors write different keys. The check still catches it, because T2 read `alice`.

This is why the check must cover the keys that were read. A check of only the written keys would let
both pass: T2 wrote `bob`, and nobody else touched `bob`.

## Why a counter and not the real time

The check asks: "was this key written after I began?"

With the real time, two things can happen in the same second:

```
second 5   T2 begins, reads x = 10
second 5   T1 commits x = 11, stored with time 5

T2 commits: is 5 > 5? no. T2 thinks nothing changed, and overwrites T1's work.
```

A counter goes up by 1 on each commit. So every commit gets its own number:

```
clock = 0   T2 begins, remembers 0, reads x = 10
clock = 1   T1 commits x = 11, stored with time 1

T2 commits: is 1 > 0? yes. T2 aborts and runs again.
```

## Why the counter goes up after the writes

Suppose T2 begins while T1 is in the middle of its commit.

```
clock = 0   T1 starts its commit. It will write y with time 1.
            T2 begins now and remembers the clock.
            T2 reads y and gets the old value, because T1 has not written y yet.
            T1 writes y = (new value, 1).
```

- Counter raised after the writes: T2 remembers 0. At its commit, is 1 > 0? Yes. Caught.
- Counter raised before the writes: T2 remembers 1. At its commit, is 1 > 1? No. Missed.

## Why it is correct

Take a transaction that reads `x = 10`, works for a minute, then commits.

- If `x` is still the same at commit, the minute did not matter. The transaction would have seen the
  same values if it had done all its work at the moment of its commit.
- If `x` changed, the transaction aborts.

So every transaction that commits behaves as if it ran in one moment, at its commit. The lock makes the
commits happen one at a time. That is "one at a time, in some order", and the order is the order of
the commits.

## Weakness

Say 50 clients all add 1 to the same key at once. Only one commit passes each round. The other 49
abort and run again. One unlucky client may lose many times in a row.

When many clients write the same keys, use one lock per key. Waiting is then cheaper than repeating.

This version cannot deadlock, because it has only one lock and holds it only inside `commit`.

## Compared with the key

Version 1 is the same idea as the key's version 1. The key keeps writes in a private table. The
attempt writes into the store and saves the old values. Both work while one lock is held.

Version 2 is a different design from the key's version 2.

| | Here | Key, version 2 |
|---|---|---|
| While the transaction runs | No lock | A lock on each key it touches |
| On a conflict | Abort at commit and run again | Wait for the lock |
| Deadlock | Cannot happen | Can happen, and must be handled |
| Good when | Conflicts are rare | Many clients write the same keys |

The design here is the subject of round 03. The key's design is what the interviewer asked about near
the end: two clients each hold a shared lock on `x`, each asks for the exclusive lock, and each waits
for the other. That is a deadlock.

The four ways to handle a deadlock, as named in the attempt:

1. Take locks in a fixed order. Not possible here, because a transaction does not know its keys at the
   start.
2. Abort a transaction that has waited too long.
3. Record who waits for whom. When the records form a loop, abort one transaction in it.
4. Give each transaction a start time. Only allow waiting in one direction, for example an older
   transaction may wait for a younger one, and a younger one aborts instead of waiting.
