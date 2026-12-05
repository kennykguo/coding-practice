# 05 · Key-value store with nested transactions

**Time box: 35 min. Optional alternate.** No filesystem. It drills the other half of the session format:
working code is extended under a new constraint without a rewrite.

## The spec, as you would hear it

> "Build an in-memory key-value store. Then add transactions. Then let transactions nest."

```python
class KV:
    def get(self, key)            # value, or None
    def set(self, key, value)
    def delete(self, key)         # True if the key was there
    def begin(self)
    def commit(self)              # False if no transaction is open
    def rollback(self)            # False if no transaction is open
```

## Part 1: store and one transaction

`get`, `set`, `delete`. Then `begin` opens a transaction, `rollback` undoes everything since `begin`, and
`commit` keeps it.

## Part 2: nested transactions

`begin` can be called inside an open transaction. `rollback` and `commit` act on the innermost one.

## Part 3

`begin` must not copy the store. 3,000 nested transactions on a store of 200,000 keys must take well under a
second.

## Example

```python
kv = KV(); kv.set("a", 1)
kv.begin();  kv.set("a", 2)
kv.begin();  kv.set("a", 3); kv.set("b", 9)
kv.rollback()        # True.  a == 2, b is gone
kv.rollback()        # True.  a == 1
kv.rollback()        # False. nothing is open
```

## Clarify first

- `get` on a missing key: `None` or an error? Can a stored value be `None`, `0` or `""`?
- `delete` on a missing key?
- `commit` or `rollback` with nothing open?
- Does `commit` close one level or all of them? After an inner commit, can the outer one still roll back
  those changes?
- Do reads inside a transaction see its own writes?
- How large is the store, and how deep can transactions nest?

<details><summary><b>Decisions</b> (the checker follows these)</summary>

- `get` returns `None` for a missing key. `None` is never stored. `0` and `""` are ordinary values.
- `delete` returns `True` when the key existed, else `False`.
- `commit` and `rollback` return `True`, or `False` when no transaction is open.
- `commit` closes the innermost level only. Its changes now belong to the parent: if the parent rolls back,
  they are undone too, back to the values from before the parent's `begin`.
- Reads always see the latest write.

</details>

## Follow-ups to answer aloud

1. Two designs: a stack of full copies, and a stack of undo logs. What does `begin`, `set`, `commit` and
   `rollback` cost in each?
2. In the undo-log design, why do you record only the first write to a key in each transaction? What goes
   wrong on an inner commit if the parent already has an entry for that key?
3. How do you record "the key did not exist"? Why is `None` a poor marker?
4. Add `count(value)`: how many keys hold this value. How do you keep it O(1) across rollbacks?
5. Two threads use the store. What breaks first?
