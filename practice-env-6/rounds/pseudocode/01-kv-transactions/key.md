# Key: Key-value store with transactions

Diagram: [diagram.excalidraw](diagram.excalidraw). Open it after your attempt and compare it with your own drawing.

This key is a model answer, in the order you would give it in the round. It starts from a store that has
no transactions and adds one piece at a time. Every piece comes after the problem that makes it
necessary, so you can follow the reasoning without knowing the answer in advance.

## Clarify

The mock tool reads this list, so its format is fixed. Each line is: words that may appear in your
question | what the interviewer answers.

- nested, inside, begin twice, depth | Yes, `begin` inside a transaction opens a nested one. `rollback` undoes the innermost. `commit` of a nested one merges into its parent.
- no transaction, without begin, outside | `set` outside a transaction applies at once. `commit` or `rollback` with nothing open is an error.
- missing, not found, absent | `get` of a missing key returns None.
- concurrent, thread, client, parallel | One client for now. I will ask about two later.
- delete, remove | `delete` of a missing key does nothing.
- durab, disk, crash, persist | Memory only.
- read own, see own, inside transaction | Yes, a transaction sees its own writes.
- type, value, size | Strings. Small.

## Reference

### Step 1: ask, then write two example runs

The prompt names six operations and says nothing about how they behave together. Three questions decide
the design, so ask them before you write anything:

- **"Can `begin` be called inside a transaction?"** Yes. A transaction that is opened inside another one
  is called a **nested** transaction. The transaction around it is called its **parent**. `rollback`
  undoes only the innermost transaction. `commit` of a nested transaction hands its changes to the parent.
- **"What happens when no transaction is open?"** `set` and `delete` change the data at once. `commit` and
  `rollback` are errors.
- **"Does a transaction see its own writes?"** Yes.

Then write two short example runs, with the expected result of every `get`. An example run fixes what
"correct" means before any pseudocode exists. Later you check your pseudocode against it line by line.

```
Run 1:   set a 1
         begin
         set a 2
         get a        → 2       a transaction sees its own write
         rollback
         get a        → 1       rollback brings the old value back
```

```
Run 2:   set a 1
         begin
         set a 2
         begin                  a nested transaction
         delete a
         get a        → None
         commit                 ends the nested one. Its delete now belongs to the parent
         get a        → None
         rollback               ends the parent. Everything since the first begin is undone
         get a        → 1
```

### Step 2: the store with no transactions

Start with the part that needs no thought. The data lives in a **hash table**, which is a structure that
finds the value for a key in one step. Call it `store`.

```
store = {}                                     # hash table: key -> value

get(k):     if k in store: return store[k]
            return None                        # the interviewer said: a missing key gives None

set(k, v):  store[k] = v

delete(k):  remove k from store if present     # the interviewer said: deleting a missing key does nothing
```

This is correct for a client that never calls `begin`.

### Step 3: one transaction

**The problem.** After `begin`, a later `rollback` must bring back the state from before the `begin`. If
`set` wrote into `store`, the old value would be overwritten, and there would be nothing to bring back.

**The idea.** While a transaction is open, do not touch `store` at all. Put the writes of the transaction
into a second hash table that belongs to the transaction. This second table is called a **buffer**. This
key calls it a **layer**, because step 5 will stack several of them. With a layer, each operation becomes
simple:

- `set` writes into the layer.
- `get` looks in the layer first. Only if the layer has no entry for the key does it look in `store`.
  That is how a transaction sees its own writes.
- `rollback` throws the layer away. `store` was never changed, so the old state is simply still there.
- `commit` copies every entry of the layer into `store`.

Check it against run 1. After `set a 1` and `begin`, `set a 2` puts `a → 2` into the layer. `get a` finds
it there and returns 2. `rollback` drops the layer. `get a` now finds nothing but `store`, which still
says 1. That matches.

### Step 4: delete inside a transaction

**The problem.** What does `delete a` do while a transaction is open? It may not remove `a` from `store`,
for the reason in step 3. The first idea is to remove `a` from the layer. Trace that idea:

```
set a 1       store = {a: 1}
begin         layer = {}
delete a      layer = {}       there was nothing in the layer to remove
get a         the layer has no entry for a, so get looks in store → 1        wrong: it should be None
```

The layer cannot tell two cases apart: "this transaction did not touch `a`" and "this transaction deleted
`a`". In both cases the layer has no entry for `a`.

**The fix.** A delete writes an entry too. The value of that entry is a special marker that can never be
confused with a real value. Such a marker is called a **tombstone**. `get` stops at the first entry it
finds. If that entry is a tombstone, it returns None and does not look any further.

```
set a 1       store = {a: 1}
begin         layer = {}
delete a      layer = {a: TOMBSTONE}
get a         the layer has an entry for a, and it is a tombstone → None     correct
```

At `commit`, a tombstone means "remove this key from `store`".

### Step 5: nested transactions

**The problem.** `begin` can be called inside a transaction, and `rollback` must then undo only the inner
one. With a single layer, that rollback would also throw away the writes of the outer transaction.

**The idea.** One layer per open transaction. Keep the layers in a list, in the order in which the
transactions were opened. The list is used as a **stack**: `begin` adds a new empty layer at the end, and
`commit` and `rollback` take the last layer off again. The last layer always belongs to the innermost
transaction.

Now go through the operations again:

- `set` and `delete` write into the last layer, because the innermost transaction is the one that is
  running.
- `get` looks through the layers from the last one to the first one, and then in `store`. The first entry
  it finds wins. The reason for this direction: an inner transaction was opened later, so its writes are
  newer than those of the transactions around it.
- `rollback` removes the last layer. The layers below it are untouched, so the outer transactions keep
  their writes.
- `commit` removes the last layer and then has two cases.
  - **No layer is left.** The transaction was the outermost one. Its entries are copied into `store`, as
    in step 3.
  - **A layer is left below.** The transaction was nested, and that layer belongs to its parent. The
    entries are copied into the parent's layer. If the parent already has an entry for a key, it is
    overwritten, because the nested write is newer. Nothing is written to `store`.

**Why a nested commit does not write to `store`.** The parent is still open, and it may still be rolled
back. If it is, the changes of the nested transaction must disappear together with it. Run 2 shows
exactly this. So a nested commit only moves the changes one layer down, where the parent's `commit` or
`rollback` will decide about them.

**The copy into the parent must keep tombstones.** It is tempting to skip them, with the thought "a delete
means that nothing is there". Trace both ways. The store has `a = 1`, and the nested transaction has
deleted `a`:

```
before the nested commit:           stack = [ {}, {a: TOMBSTONE} ]     store = {a: 1}
tombstone copied to the parent:     stack = [ {a: TOMBSTONE} ]         get a → None    correct
tombstone skipped:                  stack = [ {} ]                     get a → 1       wrong
```

Without the tombstone in the parent's layer, `get` falls through to `store` again. It is the problem of
step 4, one layer further down.

### Step 6: the whole pseudocode

Aim to have this on the board by minute 20. Steps 2 to 5 are what you say aloud while you write it: for
each line, the problem that it solves. If the interviewer gives a hint, use it at once and say what it
changes.

`store` holds the committed data. `stack` is the list of layers, with the innermost transaction last.
`stack.last` means the last layer in that list.

```
TOMBSTONE = a unique marker that means "deleted in this transaction"

store = {}        # hash table with the committed data: key -> value
stack = []        # one hash table per open transaction, innermost last: key -> value or TOMBSTONE

get(k):
    for layer in stack, from last to first:         # innermost first: it holds the newest writes
        if k in layer:
            if layer[k] is TOMBSTONE: return None   # deleted here. Stop, do not look further (step 4)
            return layer[k]
    if k in store: return store[k]                  # no open transaction has touched k
    return None

set(k, v):
    if stack is empty: store[k] = v                 # no transaction is open: the write applies at once
    else:              stack.last[k] = v

delete(k):
    if stack is empty: remove k from store if present
    else:              stack.last[k] = TOMBSTONE    # an entry, so that get does not fall through

begin():
    push {} onto stack                              # a new empty layer for the new transaction

rollback():
    if stack is empty: error "no transaction"
    pop the last layer from stack                   # its writes are gone. Nothing else was touched

commit():
    if stack is empty: error "no transaction"
    top = pop the last layer from stack
    if stack is empty:                              # top was the outermost transaction
        for k, v in top:                            # apply its entries to the store
            if v is TOMBSTONE: remove k from store if present
            else:              store[k] = v
    else:                                           # top was nested: hand its entries to the parent
        for k, v in top:
            stack.last[k] = v                       # tombstones are copied too (step 5)
```

### Step 7: the cost of each operation

Say the costs without being asked. "Depth" is the number of transactions that are open at the moment.

| Operation | Cost | Why |
|---|---|---|
| `get` | O(depth) | One lookup per layer, then one lookup in `store` |
| `set`, `delete`, `begin` | O(1) | One write into the last layer, or one push |
| `rollback` | O(1) | One pop. Nothing has to be put back |
| `commit` | O(number of keys in the layer that is committed) | Each entry is copied once, into `store` or into the parent |

### Step 8: the other design, and what each one costs

There is a second design that works, and the interviewer expects you to name it and compare.

**The other design.** Write straight into `store`. So that a rollback is still possible, each transaction
keeps a list of the old values that it has overwritten. This list is called an **undo log**. The rule:
the first time a transaction writes a key, it saves the key's old value in its log. If the key did not
exist, it saves a marker ABSENT. Later writes of the same key save nothing. The reason is that the log
must hold the value from before the transaction, and a second save would store a value that the
transaction wrote itself.

- `get` is one lookup in `store`, so it is O(1) at any depth.
- `rollback` goes through the log and puts every old value back, or removes the key where the log says
  ABSENT.
- `commit` of the outermost transaction throws the log away, because the data is already in `store`.
- `commit` of a nested transaction hands its log to the parent. Where the parent's log already has an
  entry for a key, the parent's entry is kept, because it is the older value.

**The comparison.**

| | Layers (this key) | Undo log |
|---|---|---|
| `get` | O(depth) | O(1) |
| `rollback` | O(1) | O(keys written), because every old value is put back |
| Is uncommitted data ever in `store`? | No | Yes, until the commit or the rollback |

The last row matters as soon as there is a second client. With layers, a second client that reads `store`
can only see committed data. With an undo log it would read values of a transaction that may still be
rolled back. So layers are easier to make safe for two clients.

The sentence to say: "I chose layers. Rollback is cheap, and nothing uncommitted is ever in the store.
The alternative is an undo log. It makes `get` O(1), and it moves the work to `rollback`."

## Traces to do by hand

Trace at least one run on the board, line by line, and write the stack and the store next to every line.
`T` stands for the tombstone. The stack is written with the outermost layer on the left.

**Trace 1: a transaction sees its own write, and rollback undoes it.** This is run 1.

```
1   set a 1       stack = []             store = {a: 1}     nothing is open, so the write applies at once
2   begin         stack = [ {} ]         store = {a: 1}
3   set a 2       stack = [ {a: 2} ]     store = {a: 1}
4   get a → 2     found in the last layer
5   rollback      stack = []             store = {a: 1}     the layer is dropped
6   get a → 1     no layer is left, so the value comes from store
```

It shows that `store` is never touched while a transaction is open.

**Trace 2: a delete, then a nested transaction that is rolled back.**

```
1   set a 1          stack = []                   store = {a: 1}
2   begin            stack = [ {} ]               store = {a: 1}
3   delete a         stack = [ {a: T} ]           store = {a: 1}
4   get a → None     the last layer has a tombstone for a
5   begin            stack = [ {a: T}, {} ]       store = {a: 1}
6   set a 3          stack = [ {a: T}, {a: 3} ]   store = {a: 1}
7   rollback         stack = [ {a: T} ]           store = {a: 1}    only the inner layer is dropped
8   get a → None     the tombstone of the outer transaction is still there
9   commit           stack = []                   store = {}        outermost commit: the tombstone removes a
10  get a → None     a is not in store
```

It shows that an inner rollback leaves the outer transaction's delete in place. The file
`diagram.excalidraw` in this folder draws the state after line 6.

**Trace 3: a nested commit, and then the parent is rolled back.** The key `b` does not exist at the start.

```
1   begin            stack = [ {} ]               store = {}
2   set b 5          stack = [ {b: 5} ]           store = {}
3   begin            stack = [ {b: 5}, {} ]       store = {}
4   delete b         stack = [ {b: 5}, {b: T} ]   store = {}
5   commit           stack = [ {b: T} ]           store = {}    nested commit: the tombstone overwrites b → 5
6   get b → None     the last layer has a tombstone for b
7   rollback         stack = []                   store = {}
8   get b → None     b was never in store
```

It shows that a nested commit changes only the parent's layer, and that the store stays empty all the
time.

**Trace 4: commit with nothing open.**

```
1   commit           stack is empty → error "no transaction".   store is unchanged
```

It shows the error case that the interviewer gave in the answers.

## Follow-ups

Questions that the interviewer may ask next, each with the reasoning.

- **"Why do you need a tombstone?"** Without it, a layer has no way to say "deleted here". A deleted key
  would look the same as a key that the transaction never touched. `get` would then continue to an older
  layer or to `store` and return the old value. Step 4 has the trace.
- **"Which is better, layers or an undo log?"** Neither is better in general. Layers give a cheap rollback,
  and they keep uncommitted data out of the store, which protects other clients without extra work. An
  undo log gives fast reads. So choose the undo log for a single client that reads a lot inside deep
  transactions, and choose layers as soon as there are several clients.
- **"Can `count(value)`, the number of keys that have this value, be answered without looking at every
  key?"** Yes. Keep a second hash table next to `store` that maps each value to the number of keys that
  hold it. Every layer gets a small table of its own, which records how the layer changes those counts.
  Call it the layer's *delta*. A `set` or `delete` inside a transaction first finds the key's current
  value with `get`. Then it subtracts 1 for that old value in the delta and, for a `set`, adds 1 for the
  new value. `count(v)` is the committed count plus the deltas of all layers for `v`. That is one lookup
  per layer, the same cost as `get`. `rollback` drops the delta together with its layer. A nested commit
  adds the delta to the parent's delta. The outermost commit adds it to the committed counts.
- **"A second client calls `get` while the first client has an open transaction. What should it see?"**
  Only committed data. With layers this is already true, as long as each client has its own stack: the
  second client reads `store`, and no uncommitted write is ever in `store`. One thing still has to be
  added. The outermost `commit` writes several keys, and a reader must see all of them or none of them. So
  the loop that applies a layer to `store` runs under a lock, and a `get` that reads `store` takes the
  same lock. Round 02 starts from there.

- **"The process crashes. What happens to committed data?"** In this round the answer to the clarifying
  question was "memory only", so everything is lost. If the interviewer wants it to survive, add a
  write-ahead log: a file that only grows. The outermost `commit` first adds one record with the writes of
  the layer to the end of that file, then forces it onto the disk, and only then applies the layer to
  `store` and answers. After a crash, the store is rebuilt by reading the file from the start. Nested
  commits write nothing to the file, because they only change a parent layer. `notes/01-transactions.md`,
  section 15, builds this up step by step.
- **"Forcing the file onto the disk on every commit is slow. What do you do?"** Let commits that arrive
  close together share one disk write. Each of them still answers only after that write, so nothing that
  was promised can be lost. The faster choice is to answer before the disk write, and then a crash can
  lose the last few milliseconds of commits. Say which one you choose. (Section 15.)
- **"One machine is not enough. What changes?"** Divide the keys among machines by a hash of the key. A
  transaction that writes keys on two machines must commit on both or on neither. That needs two-phase
  commit: each machine first records that it is prepared, and a coordinator tells them to commit only
  when all are prepared. (Section 15.)

## Curveballs

The mock tool asks these during the round. The number in brackets is the minute. Model answers follow in
the next section.

- [12] What does get return for a key that was deleted inside the transaction?
- [18] Trace this for me: set a 1, begin, delete a, begin, set a 3, rollback, get a.
- [25] What does a nested commit do, exactly? Is the data visible outside now?
- [32] A second client reads while the first is in the middle of commit. What can it see?
- [38] Could you make get O(1)? What do you pay?

## Answers to the curveballs

**"What does get return for a key that was deleted inside the transaction?"** None. The delete wrote a
tombstone into the layer of the transaction. `get` finds that entry first, sees that it is a tombstone,
and returns None without looking at older layers or at the store. (Step 4.)

**"Trace this for me: set a 1, begin, delete a, begin, set a 3, rollback, get a."** The answer is None.
This is lines 1 to 8 of trace 2. Say the stack after each step: after the second `begin` and `set a 3` it
is `[ {a: T}, {a: 3} ]`. The `rollback` drops the inner layer, so it is `[ {a: T} ]`. `get a` finds the
tombstone and returns None.

**"What does a nested commit do, exactly? Is the data visible outside now?"** It removes the innermost
layer and copies its entries into the parent's layer, tombstones included. Nothing is written to the
store. So the changes are visible to the parent transaction and to nobody else. They reach the store only
when the outermost transaction commits, and they vanish if any transaction around them is rolled back.
(Step 5.)

**"A second client reads while the first is in the middle of commit. What can it see?"** Without
protection it could see half of the commit: the outermost commit writes its keys into the store one after
the other, and a read between two of those writes finds one key new and another key still old. That must
not happen, because a transaction is all or nothing. The fix is a lock around the loop that applies the
layer, taken by readers of the store as well. Then a reader sees the store either before the whole commit
or after it.

**"Could you make get O(1)? What do you pay?"** Yes, with an undo log. Writes go straight into the store,
so `get` is one lookup. The price has two parts. `rollback` is no longer O(1), because it must put every
old value back. And uncommitted data is now in the store, which is a problem as soon as a second client
reads. (Step 8.)

## Rubric

After the round, the mock tool asks you about these one by one. Answer yes only for what you said aloud
or drew.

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
