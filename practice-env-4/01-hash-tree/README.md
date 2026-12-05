# 01 · Hash tree: build, look up, diff

**Priority: first. Time box: 40 min. Target: Part 1 running by minute 18, Part 2 by 25, Part 3 coded by 40.**
This is the closest match to public reports of this kind of session: a tree of hashes over a real
directory, a lookup by path, a comparison of two trees, and every test written by the candidate.

## The spec, as you would hear it

> "We want to tell quickly whether two directory trees are the same, and where they differ. Build a tree of
> hashes over a directory. Every file gets a hash of its contents. Every directory gets a hash that
> depends on what is inside it. Then let me ask for the hash at a path. Then compare two trees."

```python
@dataclass
class Node:
    name: str
    is_dir: bool
    digest: str            # hex string
    children: dict         # name -> Node, directories only

def build(path) -> Node                      # Part 1
def get_hash(tree: Node, path: str)          # Part 2: digest or None
def diff(old: Node, new: Node) -> list       # Part 3: sorted [(path, kind), ...]
```

The checker reads `node.is_dir`, `node.digest` and `node.children[name]`. Keep those three names.

## Part 1: `build(path)`

Walk the directory at `path` and return its root `Node`. A file's digest is the SHA-256 of its bytes. A
directory's digest is yours to define. It must make these true:

- the same tree always gives the same root digest, whatever order the operating system lists entries in;
- any change below a directory changes that directory's digest, up to the root: a changed byte, an added or
  removed entry, **a rename**, a file moved to another directory;
- a subtree that did not change keeps its digest.

## Part 2: `get_hash(tree, path)`

`path` is relative to the root and uses `/`: `"docs/deep/c.bin"`. Return the digest already stored in the
tree. Do not read the disk again.

## Part 3: `diff(old, new)`

Return every path that differs, as a sorted list of `(path, kind)` with kind `"added"`, `"removed"` or
`"modified"`. Skip any subtree whose digests already match: that is the point of the tree.

## Example

```
root/                     build(root).children["docs"].children["b.txt"].digest == sha256(b"beta")
  a.txt      "alpha"      get_hash(tree, "docs/b.txt")  == the same digest
  docs/                   get_hash(tree, "docs")        == the digest of the docs directory
    b.txt    "beta"       get_hash(tree, "nope")        is None
  hollow/    (empty)

change b.txt to "BETA", delete a.txt, add docs/new.txt:
diff(old, new) == [("a.txt", "removed"), ("docs/b.txt", "modified"), ("docs/new.txt", "added")]
```

## Clarify first

Ask these aloud before you type. The answers are under **Decisions**. Open it only after you have asked.

- What goes into a directory's digest: names? child types? In what order?
- Do empty directories count? Is an empty directory different from an empty file?
- Symlinks: follow, skip, or hash the link text? What about a link that points back up the tree?
- What does `get_hash` return for the root? For a path that does not exist?
- In `diff`, does a new directory show as one row or as one row per entry? Are directories ever "modified"?
- How does a rename show? A file replaced by a directory of the same name?
- How big can one file be? (This decides whether you read in chunks.)

<details><summary><b>Decisions</b> (the checker follows these)</summary>

- **Directory digest:** covers every child's type, name and digest, with children in sorted name order. The
  exact byte layout is yours. The checker tests the properties, not one fixed value. Keep a file's digest as
  plain SHA-256 of its bytes: the checker does test that value.
- **Empty directories** are nodes. An empty directory and an empty file must not share a digest, so put a
  type marker in what you hash.
- **Symlinks** are skipped: no node, no effect on any digest. Never follow them.
- **`get_hash(tree, "")`** is the root digest. A missing path, or a path that goes through a file
  (`"a.txt/x"`), is `None`.
- **`diff` rows:** a path that exists on one side only is `added` or `removed`, and so is every path under
  it (a new directory lists itself and all its contents). `modified` is for files only: a directory whose
  contents changed is not a row. A file replaced by a directory (or the reverse) is `removed` plus `added`
  for that path. A rename is `removed` plus `added`.
- **Order:** `sorted()` on the `(path, kind)` tuples.
- **Large files:** read in chunks. A file may not fit in memory.

</details>

## Part 3 talk track (if you do not reach the code)

1. Why does the diff cost time proportional to what changed, and not to the size of the tree?
2. The client and the server each hold a tree. How do they find what to send with few round trips?
   (Compare root digests, then only the children of nodes that differ.)
3. One file changed. How do you update a stored tree without hashing everything again? (Re-hash that file,
   then each ancestor up to the root. Or keep `(size, mtime)` per file and re-hash only when they change.
   Say what that trusts.)
4. How would you detect a rename? (The same file digest under `removed` and `added`.)
5. Files change while you scan. What can you promise? (Nothing atomic. Say so. Re-check `mtime` after
   hashing, or work on a snapshot.)
