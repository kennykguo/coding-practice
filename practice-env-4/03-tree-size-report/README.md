# 03 · Directory tree and size report

**Time box: 40 min. Target: Part 1 running by minute 12, Part 2 by 30.** A parent's answer needs its
children's answers first. This is the drill for returning values up a recursion.

## The spec, as you would hear it

> "Disk is filling up. Read a directory into a tree, then tell me how many bytes sit under each directory
> and which directories are over a limit."

```python
def build_tree(root) -> dict                        # Part 1
def dir_sizes(tree: dict) -> dict                   # Part 2: {directory path: total bytes}
def over_threshold(tree: dict, limit: int) -> list  # Part 2: [(path, total), ...]
```

## Part 1: `build_tree(root)`

Return a nested dict. A directory is a dict from entry name to child. A file is an `int`: its size in bytes.

## Part 2: `dir_sizes(tree)` and `over_threshold(tree, limit)`

`dir_sizes` takes the tree from Part 1 (no disk access) and returns the total bytes under every directory,
at every depth. `over_threshold` returns the directories whose total is over `limit`.

## Part 3

`dir_sizes` must work on a tree 20,000 levels deep. Python's default recursion limit is 1,000.

## Example

```
root/                      build_tree(root) == {"a.txt": 5,
  a.txt      5 bytes                            "docs": {"b.txt": 10, "deep": {"c.bin": 30}},
  docs/                                         "hollow": {}}
    b.txt    10 bytes
    deep/                  dir_sizes(tree)  == {"": 45, "docs": 40, "docs/deep": 30, "hollow": 0}
      c.bin  30 bytes
  hollow/    (empty)       over_threshold(tree, 29) == [("", 45), ("docs", 40), ("docs/deep", 30)]
```

## Clarify first

- Are empty directories in the tree? Are they in the size report?
- Size in bytes or in characters? Apparent size or blocks on disk?
- Symlinks?
- What is the root's key in the report?
- "Over the limit": is a total equal to the limit over it? What order for the rows? Ties?
- Do files appear in the size report, or only directories?

<details><summary><b>Decisions</b> (the checker follows these)</summary>

- Empty directories are kept as `{}` and are in the report with total 0.
- Size is `st_size`: bytes, as `os.stat` reports them. Not characters, not disk blocks.
- Symlinks are skipped, both kinds. Never follow them.
- Report keys are relative paths with `/`. The root is `""`. Only directories are keys.
- `over_threshold` keeps totals strictly greater than `limit`. Rows are ordered largest total first, then by
  path for equal totals.
- Do not change the tree you are given.

</details>

## Follow-ups to answer aloud

1. Why can't one top-down pass produce the totals? What does each call have to return?
2. Rewrite the recursion as a loop. What goes on the stack, and how do you know a directory's children are
   finished? (Push the directory twice: once to expand, once to add up. Or process paths deepest first.)
3. Two hard links point at the same file. Is it counted once or twice? How would you count it once?
   (Track `(st_dev, st_ino)`.)
4. The tree does not fit in memory. Which totals can you still compute in one streaming pass? (`os.walk`
   with `topdown=False` gives children before parents.)
5. How would you make the report for the 10 largest directories only? (`heapq.nlargest`.)
