# Key: Key-value store with transactions

Diagram: [diagram.excalidraw](diagram.excalidraw). Open it after your attempt and compare it with your own drawing.

## Clarify
- nested, inside, begin twice, depth | Yes, `begin` inside a transaction opens a nested one. `rollback` undoes the innermost. `commit` of a nested one merges into its parent.
- no transaction, without begin, outside | `set` outside a transaction applies at once. `commit` or `rollback` with nothing open is an error.
- missing, not found, absent | `get` of a missing key returns None.
- concurrent, thread, client, parallel | One client for now. I will ask about two later.
- delete, remove | `delete` of a missing key does nothing.
- durab, disk, crash, persist | Memory only.
- read own, see own, inside transaction | Yes, a transaction sees its own writes.
- type, value, size | Strings. Small.

## Reference
```
TOMBSTONE = a unique marker for "deleted in this transaction"

store = {}        # committed data
stack = []        # one dict per open transaction, innermost last: key -> value or TOMBSTONE

get(k):
    for layer in stack from last to first:
        if k in layer:
            return None if layer[k] is TOMBSTONE else layer[k]
    return store[k] if k in store else None

set(k, v):
    if stack is empty: store[k] = v
    else:              stack.last[k] = v

delete(k):
    if stack is empty: remove k from store if present
    else:              stack.last[k] = TOMBSTONE

begin():    stack.push({})

rollback(): if stack is empty: error "no transaction"
            stack.pop()

commit():   if stack is empty: error "no transaction"
            top = stack.pop()
            if stack is empty:                 # outermost: apply to the store
                for k, v in top:
                    if v is TOMBSTONE: remove k from store if present
                    else:              store[k] = v
            else:                              # nested: merge into the parent, keep tombstones
                for k, v in top: stack.last[k] = v
```
Cost: `get` is O(depth). `commit` is O(keys written). `rollback` is O(1).

Other design, say it as the alternative: write straight into the store and keep an **undo log** per
transaction (`key → old value or ABSENT`, recorded on the first write of the key only). Then `get` is
O(1), `commit` is cheap (merge the undo log into the parent's, keeping the parent's older entry), and
`rollback` replays the log. Buffers are easier to make safe for two clients, because nothing uncommitted
is ever in the store.

## Traces to do by hand
1. `set a 1; begin; set a 2; get a → 2; rollback; get a → 1`
2. `set a 1; begin; delete a; get a → None; begin; set a 3; rollback; get a → None; commit; get a → None`
3. `begin; set b 5; begin; delete b; commit; get b → None; rollback; get b → None` (b never existed)
4. `commit` with nothing open → error, store unchanged

## Follow-ups
- Why a tombstone? → Without it, "deleted here" looks like "not written here", and `get` falls through to
  an older layer and returns the old value.
- Which is better, buffer or undo log? → Buffer: cheap rollback, isolation for free. Undo log: fast reads.
- `count(value)` in O(1)? → Keep a value → count map, with a delta per layer.
- Now a second client calls `get` while the first has an open transaction. What should it see? → Committed
  data only. With buffers that is already true, but `commit` must apply all its keys as one step: lock.

## Curveballs
- [12] What does get return for a key that was deleted inside the transaction?
- [18] Trace this for me: set a 1, begin, delete a, begin, set a 3, rollback, get a.
- [25] What does a nested commit do, exactly? Is the data visible outside now?
- [32] A second client reads while the first is in the middle of commit. What can it see?
- [38] Could you make get O(1)? What do you pay?

## Rubric
- Asked about nested transactions before writing
- Asked what happens with no open transaction
- Wrote two example runs before the pseudocode
- A correct simple version was on the board by minute 20
- Deletes inside a transaction are handled (tombstone or equal)
- Nested commit merges into the parent and does not reach the store
- Traced a run by hand and checked each line
- Gave the cost of each operation
- Named the alternative design and its trade-off
- Talked the whole time, and took the nudges
