# Attempt 1 · 2027-01-01 · timed, 45 minutes

Result: borderline. The rubric was not scored.

## Version 1, said aloud

One lock for the whole store.

- `begin` takes the lock.
- `get` and `set` work on the hash table directly.
- `set` first saves the old value in a list, so that `rollback` can put it back.
- `commit` and `rollback` release the lock.

What is wrong with it, found after a hint: one client that stalls blocks every other client.

## Version 2, as typed, before any fixes

The idea: take no lock while the transaction runs. Remember which keys were read. At commit, check
that none of them changed.

```
read table = {}
write table = {}
hash table has format:
hash table = {key: (value, timestamp)

begin()
current id = current_time

get(k)
add (current_id, k) to read table
return hash_table[k]

set(k, v)
add (k, v) to write table

commit()
acquire lock
for every key's entry in read table, check if latest versioning has a later timestamp. if so, abort transaction
otherwise, write all values
release lock

rollback()
clear out read table
clear out write table
```

## What was missing

In the pseudocode:

- The read table and the write table were shared. Each client needs its own pair.
- `get` did not look in the transaction's own write table first. Round 1 had this right.
- `get` did not say what happens when the key is not in the hash table.
- "Write all values" did not say which timestamp is stored. The check depends on it.
- The abort path did not release the lock. Every other client would be stuck.
- The timestamp was the real time. Two events can share the same time, and then the check misses one.

In the conversation:

- The check and the write must be one step. This came from a hint, before the pseudocode was typed.
- Write skew was named as a weakness of this design. It is not. The design stops it, because the check
  covers the keys that were read.
- The deadlock in the version with one lock per key came from a hint.

## What went well

- Said what serializable means before writing anything.
- Started with one lock, then moved to a finer design.
- Named four ways to handle deadlock, and ruled out lock ordering for the right reason.

## Next time

Pick two clients and walk them through the pseudocode, line by line, before saying what works or what
breaks. That one habit would have caught the timestamp, the lock that is never released, and the
write skew claim.

The corrected version is in [solution.md](../solution.md).
