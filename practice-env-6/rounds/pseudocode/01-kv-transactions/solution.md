# Solution: one list of tuples per transaction

The design from [attempt 1](attempts/attempt-1.md) with the fixes added. The changed lines are marked.

```
store = {}      # hash table: committed data
stack = []      # list of lists: one list of tuples per open transaction

get(k):
    for list in stack, from top to bottom:
        for entry in list, from newest to oldest:     # changed: newest first
            if entry.key == k:                        # added: key must match
                if entry is a delete: return None
                else: return entry.value
    if k in store: return store[k]
    return None

set(k, v):
    if stack is empty: store[k] = v                   # added
    else: append ("set", k, v) to the top list

delete(k):                                            # changed: no v
    if stack is empty: remove k from store if present # added
    else: append ("del", k) to the top list

begin():
    push an empty list onto stack

commit():
    if stack is empty: error "no transaction"         # added
    top = pop the top list
    if stack is empty:                                # outermost: write to store
        for entry in top, from oldest to newest:
            if entry is a delete: remove entry.key from store if present
            else: store[entry.key] = entry.value
    else:                                             # nested: merge into parent
        append every entry of top, in order, to the end of the new top list

rollback():
    if stack is empty: error "no transaction"         # added
    pop the top list
```

## A nested commit, step by step

Starting with `a = 1` in the store:

| Step | Stack | Store |
|---|---|---|
| `begin` | `[ [] ]` | `{a: 1}` |
| `set a 2` | `[ [(set,a,2)] ]` | `{a: 1}` |
| `begin` | `[ [(set,a,2)], [] ]` | `{a: 1}` |
| `delete a` | `[ [(set,a,2)], [(del,a)] ]` | `{a: 1}` |
| `commit` | `[ [(set,a,2), (del,a)] ]` (merged into the parent) | `{a: 1}` |
| `get a` | newest match is `(del,a)` → `None` | `{a: 1}` |
| `commit` | `[]` | `{}` (`a` removed from the store) |

Order matters in two places. `get` reads newest first, so the latest write wins. `commit` applies oldest
first, so the latest write lands last.

## Cost

`W` is the number of tuples in all open lists.

- `get` is O(W).
- `commit` is O(size of the top list).
- `set`, `delete`, `begin` and `rollback` are O(1).

## Compared with the key

The two are the same algorithm. The one real difference is what a layer is made of: here a list of
tuples, in the key a hash table.

After `set a 2, set a 3, delete b` in one transaction:

```
here:  [ (set,a,2), (set,a,3), (del,b) ]     every write kept, in order
key:   { a: 3, b: TOMBSTONE }                latest write per key only
```

`TOMBSTONE` is a unique marker value that means "deleted here". It does the job of the `"del"` tuple.

| Operation | Same | Different in the key |
|---|---|---|
| `get` | Top layer to bottom, then the store. A delete returns `None`. | One lookup per layer (`if k in layer`), so there is no inner loop and no scan order |
| `set` | Store if nothing is open, else the top layer | `stack.last[k] = v` overwrites the old value |
| `delete` | Same split | `stack.last[k] = TOMBSTONE` |
| `begin` | Push an empty layer | Pushes `{}` |
| `rollback` | Error if empty, else pop | Nothing |
| `commit`, outermost | Pop, then apply to the store | One write per key, so order does not matter |
| `commit`, nested | Pop, then merge into the parent | Overwrites the parent's entry for each key, and keeps tombstones |

| Cost | Here | Key |
|---|---|---|
| `get` | O(all open writes) | O(depth) |
| `commit` | O(writes in the top layer) | O(distinct keys in the top layer) |
| `rollback` | O(1) | O(1) |

### Why the merge keeps tombstones

Starting with `a = 1` in the store, and a delete in the nested transaction:

```
stack: [ {}, {a: TOMBSTONE} ]    store: {a: 1}
nested commit, tombstone kept:      [ {a: TOMBSTONE} ]   get a → None   correct
nested commit, tombstone dropped:   [ {} ]               get a → 1      wrong: falls through
```

### The alternative to name

An undo log: write straight into the store, and save each key's old value the first time the transaction
touches it.

- Buffer (this design and the key): `rollback` is O(1), and nothing uncommitted is ever in the store.
- Undo log: `get` is O(1), but `rollback` has to replay the old values.

The key prefers buffers once there are two clients, because other clients cannot see unfinished work.
Even then, `commit` needs a lock so that all its keys land as one step. That is the bridge into round 02.
