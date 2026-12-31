# Attempt 1 · 2026-12-31 · untimed

As typed, before any fixes.

```
list of lists = [[], [], ..[]]

get(k)
loop through top to bottom of list of lists
if entry is delete tuple, return none
else if entry is a set, return value
if nothing found so far, then check the hash table, if not in hash table return none

set(k, v)
append ("set, k, v) to the list of tuples to last list in list of lists

delete(k, v)
append("del", k, v) to list of tuples to last list in lists of lists

begin()
append an empty list to lists of lists

commit()
if the list of lists has only 1 list, then make all the updates from start to finish in that list. set the list to empty now - list = []
else, from the last list, merge it with the prev list in lists of lists


rollback()
pop the last list in the lists of lists
```

## What was missing

Settled after the attempt:

- `get`: only match tuples whose key is `k`. Within each list, the newest match wins.
- `set` and `delete`: if no transaction is open, change the hash table directly. `delete` takes only `k`.
- `commit` and `rollback`: if no transaction is open, raise an error and change nothing.
- Nested commit was not spelled out: add the top list's tuples to the end of the list below, in order,
  then pop the top list. That keeps the newest write last.

One more change in the corrected version: the outermost commit pops its list. In the attempt it emptied
the list and left it on the stack, so the transaction would still be open.

## Next time

Say "each layer is a hash table from key to value or tombstone" from the start. That removes both
ordering rules, which is where most of the fixes were.

The corrected version is in [solution.md](../solution.md).
