# 02 · Directory snapshot and diff

**Time box: 40 min. Target: Part 1 running by minute 15, Part 2 by 25.** The data flow is the simplest of
the set: walk, collect into a flat map, compare two maps. Use it for the unfamiliar-repository rep
(see [repo-drill](../repo-drill/README.md)).

## The spec, as you would hear it

> "Give me a snapshot of a directory: which files are in it and what is in each. Then, given two snapshots,
> tell me what changed."

```python
def snapshot(root) -> dict                        # Part 1: {relative path: sha256 hex}
def diff_snapshots(old: dict, new: dict) -> dict  # Part 2: {"added": [], "removed": [], "modified": []}
def find_renames(old: dict, new: dict) -> list    # Part 3: [(old path, new path), ...]
```

## Part 1: `snapshot(root)`

Return a dict with one entry per regular file anywhere under `root`. The key is the path relative to `root`.
The value is the SHA-256 hex digest of the file's bytes.

## Part 2: `diff_snapshots(old, new)`

Compare two snapshots. Return a dict with three sorted lists of paths: `added`, `removed`, `modified`.

## Part 3: `find_renames(old, new)`

A renamed file shows in the diff as one removed path and one added path. Pair them up.

## Example

```
root/
  a.txt      "alpha"       snapshot(root) == {"a.txt": sha256(b"alpha"),
  docs/                                       "docs/b.txt": sha256(b"beta")}
    b.txt    "beta"
  hollow/    (empty)

change b.txt, delete a.txt, add docs/new.txt:
diff_snapshots(old, new) == {"added": ["docs/new.txt"], "removed": ["a.txt"], "modified": ["docs/b.txt"]}
```

## Clarify first

- Relative to what, and with which separator? Is `root` a `str` or a `Path`? A trailing slash?
- Empty files? Empty directories? Hidden files?
- Symlinks to files, to directories, broken ones?
- How big can one file be? Is the content always text?
- Can a path be in more than one list? Are the inputs mine to change?
- For renames: two removed files and one added file all have the same bytes. Which one was renamed?

<details><summary><b>Decisions</b> (the checker follows these)</summary>

- Keys are relative to `root` and always use `/`. `root` can be a `str` (with or without a trailing
  separator) or a `pathlib.Path`.
- Every regular file counts, including empty and hidden ones. Directories are not entries, so an empty
  directory leaves no trace. Say that aloud: it is a limit of the flat map.
- Symlinks are skipped, both file links and directory links. Never follow them.
- Read bytes, in chunks. Content is not always text and may not fit in memory.
- The three lists do not overlap. Do not change `old` or `new`.
- `find_renames`: pair a removed path with an added path only when exactly one removed and exactly one
  added path have that digest. Anything ambiguous stays unpaired. Return sorted tuples.

</details>

## Follow-ups to answer aloud

1. A million files and one changed. What does a second snapshot cost? How do you make it cheaper?
   (Keep `(size, mtime)` next to each digest and re-hash only when they differ. Say what that trusts.)
2. Why does this design lose empty directories, and what would you add to keep them?
3. A file was renamed and edited. What does the diff show? What would it take to call that a rename?
4. Hashing is the slow part. Would threads help? Processes? (File reads and `hashlib` updates on large
   buffers release the GIL, so a thread pool helps.)
5. A file is unreadable (permissions). Fail the whole snapshot, skip it, or record the error?
