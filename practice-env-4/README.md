# practice-env-4 · Custom practice environment (Python)

A custom practice environment for one session format: a live pair-programming hour inside an existing
open-source repository. About 40 minutes of coding, one exercise in parts, on practical filesystem and
hashing work. **You write the tests.** Parts 1 and 2 must work and be clean. Part 3 is coded if there is
time and explained if there is not.

Nothing here is the real prompt. The problems are practice specs built from the format above and from
public reports of similar sessions. The repository and the editor in the real session are unknown, so the
environment trains the method, in two settings: an unfamiliar checkout and a bare editor.

## The shortlist

| # | Problem | Part 1 | Part 2 | Part 3 | Why it is here |
|---|---------|--------|--------|--------|----------------|
| 01 | [Hash tree](01-hash-tree/README.md) | Build a tree of digests over a real directory | Look up the digest at a path | Diff two trees, skipping equal subtrees | The closest match to public reports: build, look up, diff, all tests self-written |
| 02 | [Snapshot and diff](02-snapshot-diff/README.md) | Map each relative path to the SHA-256 of the file | Added, removed, modified | Pair up renames | Walk, collect, compare. The simplest data flow, so it carries the repository rep |
| 03 | [Tree and size report](03-tree-size-report/README.md) | Nested tree with file sizes, empty folders kept | Total bytes under every directory, and those over a limit | 20,000 levels deep | Children return results to parents |
| 04 | [Flatten and rebuild](04-flatten-rebuild/README.md) | Leaves of nested lists, tuples, dicts | Rebuild the same shape with new values | Keep namedtuple types | The same recursion with no filesystem: tests whether it transfers |
| 05 | [Key-value store with nested transactions](05-kv-transactions/README.md) | Store plus one transaction | Nested rollback and commit | `begin` without copying | Optional. Extending working code under a new constraint |

A sixth pattern from public reports, a task manager with subtasks that grows over several levels, has no
fixed spec. Run it with the interviewer prompt in [mock-interview](../mock-interview/README.md): ask for
"a task manager with subtasks, extended in five steps".

## Order

| Rep | Do | Where | Time |
|-----|----|-------|------|
| 1 | [Repository drill](repo-drill/README.md), rep 1: orientation only | unfamiliar checkout | 10 min |
| 2 | **01** hash tree: `python3 mock.py 01` | bare editor, terminal | 40 min |
| 3 | **02** snapshot and diff as task B of the repository drill | unfamiliar checkout, pytest | 40 min |
| 4 | **04** flatten and rebuild, cold | bare editor | 30 min |
| 5 | **03** tree and sizes: `python3 mock.py 03` | bare editor | 40 min |
| 6 | **01** again as task A of the repository drill, from memory | unfamiliar checkout | 40 min |

Short on time: reps 1, 2 and 3. They cover both settings and the most likely problem. Talk through 03 in
five minutes. If only one rep is possible, do rep 6: the hash tree inside the checkout.

## Workflow

```bash
cd practice-env-4
python3 mock.py 01                  # 40-minute timer, one change request after Part 1, checker at the end
cd 01-hash-tree
python3 test_solution.py            # your tests: plain functions, plain assert
cd .. && python3 check.py 01 --reveal
```

- `solution.py` is a stub. `test_solution.py` is empty on purpose.
- `check.py` runs **after** the rep. It grades your code against hidden checks by part, and it grades your
  tests: it runs them against copies of the reference that each have one seeded bug, and counts how many
  your tests catch. It also tells you when a test rejects a correct solution.
- `python3 check.py` prints the scoreboard. `_reference/` has the solutions and the checks. Spoilers.
- Each README has a **Decisions** section, folded shut. It is the interviewer's side of the conversation.
  Ask your clarifying questions aloud first, then open it.

## The 40 minutes

| Minute | Do |
|--------|----|
| 0-4 | Restate the task. Work one tiny example by hand. Ask the clarifying questions. Say the plan and the test fixture you will use. |
| 4-18 | Part 1, smallest correct version. Write the first test as soon as there is something to call. **Run it.** |
| 18-20 | Edge cases for Part 1 from your fixture: empty file, empty folder, nested folder, same bytes at two paths. |
| 20-32 | Part 2, and its tests. Run everything, not only the new test. |
| 32-38 | Part 3: code it if Part 2 is green, otherwise explain the approach and its cost. |
| 38-40 | Run all tests once more. Say what is done, what is not, and what you would do next. |

The public report closest to this format is from a candidate who finished every part and was still
rejected, and who blames a few bugs made while writing tests. Whatever the real reason, plan for it: the
tests are graded work, not a formality. Small steps, run after each one, and never leave a part unrun.

## Rehearse the two settings

**Unfamiliar checkout.** [repo-drill](repo-drill/README.md) has a real open-source library at a fixed
commit, a five-minute orientation method, and a checker for the feature. Do the orientation rep before
any feature rep. Then repeat the orientation on the standard library, so the method does not depend on
one codebase.

**Bare editor.** The editor in the real session is unknown. Do at least two reps with autocomplete and AI
switched off, a plain terminal, and only `python3 file.py`. Everything in this folder runs without pytest
for that reason. If you can pick the tool on the day, pick the one you rehearsed.

**The interruption.** `mock.py` gives one change request after Part 1 ("skip names in an ignore list",
"accept sloppy paths"). Restate the new behaviour in one sentence, write the test for it, then change the
code. Each request keeps the old behaviour as the default, so earlier tests must stay green. With a
partner, hand them the list in `mock.py` instead.

Before the day: Python version checked, the terminal font large enough to share, notifications off, one
window with the editor and one with the terminal, and the fixture helper below typed from memory twice.

## What to generalize

Before any code, pin down three things on one tiny example. They decide the whole design.

| Question | Flat map (02) | Value returned to the parent (03) | Digest of structure (01) |
|----------|---------------|-----------------------------------|--------------------------|
| What does each entry produce? | one `path -> digest` row | a size | a digest |
| What happens at a directory? | nothing: keep walking | add up what the children returned | hash the children's names, types and digests |
| What makes two results equal? | same keys, same values | same totals | same root digest |
| So the traversal is | any order, one loop | children before parents | children before parents |
| It cannot see | empty directories | which file changed | where a file moved (it shows as remove + add) |

The same three questions work when there is no filesystem. In 04 an entry is a leaf, a directory is a
container, and equality is `==` plus the container types.

Then four rules for every rep:

1. **One fixture, used everywhere:** a nested folder, an empty file, an empty folder, and two paths with
   identical bytes. It exposes most traversal, path and identity mistakes.
2. **Test properties, not values, when the value is yours to define.** "Renaming a file changes the root
   digest" survives a change of encoding. An exact directory digest does not.
3. **Change one thing per test.** Build two trees that differ in exactly one way and assert on that.
4. **Run Part 1 before starting Part 2.** Every time.

## Python to type without looking

```python
import hashlib, os, tempfile
from pathlib import Path

def file_digest(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:                        # bytes, never text
        for chunk in iter(lambda: f.read(1 << 16), b""):   # constant memory
            h.update(chunk)
    return h.hexdigest()
# Python 3.11+: hashlib.file_digest(f, "sha256").hexdigest()

# one level at a time (recursive designs): entries know their type without another stat call
with os.scandir(path) as entries:
    for e in entries:
        e.name, e.path, e.is_symlink()
        e.is_dir(follow_symlinks=False)                # plain is_dir() is True for a link to a directory
        e.stat().st_size

# whole tree (flat designs)
for dirpath, dirnames, filenames in os.walk(root):     # does not enter symlinked directories...
    dirnames.sort()                                    # ...but lists them here; edit in place to prune
    for name in filenames:                             # symlinks to files are in this list
        full = os.path.join(dirpath, name)
        rel = os.path.relpath(full, root).replace(os.sep, "/")
# os.walk(root, topdown=False) gives children before parents

Path(root).rglob("*"); p.is_file(); p.is_symlink(); p.relative_to(root).as_posix(); p.read_bytes()

# a real fixture in six lines, and a test that needs no framework
def make(base, spec):                                  # {"a.txt": b"hi", "docs": {"b.txt": b""}, "hollow": {}}
    os.makedirs(base, exist_ok=True)
    for name, value in spec.items():
        path = os.path.join(base, name)
        if isinstance(value, dict):
            make(path, value)
        else:
            with open(path, "wb") as f:
                f.write(value)
    return base

def test_rename_changes_root():
    with tempfile.TemporaryDirectory() as tmp:
        a = build(make(os.path.join(tmp, "a"), {"d": {"x": b"same"}}))
        b = build(make(os.path.join(tmp, "b"), {"d": {"y": b"same"}}))
        assert a.digest != b.digest

# pytest, when the repository uses it
def test_snapshot(tmp_path):                           # tmp_path is a pathlib.Path
    (tmp_path / "docs").mkdir()
    (tmp_path / "docs" / "b.txt").write_bytes(b"beta")
# pytest path/to/test_file.py -q -x          one file, stop at the first failure
# pytest path/to/test_file.py -k rename      tests whose name contains "rename"
# with pytest.raises(ValueError): ...
```

## Mistakes this environment is built to catch

| Mistake | What catches it |
|---------|-----------------|
| Hashing the path, or text instead of bytes | binary file, same bytes at two paths |
| Keys that are absolute, or only the file name | same file name in two directories |
| Digest depends on listing order | reversed directory listing |
| Directory digest ignores names | rename with unchanged bytes |
| Empty directory dropped, or equal to an empty file | the empty folder in the fixture |
| Following symlinks into a cycle | a link that points at the root |
| Reading a whole large file into memory | say "chunks" aloud, then do it |
| Diff walks everything | subtrees with equal digests must not be opened |
| A test that passes on broken code | seeded bugs in `check.py` |
| A test that fails on correct code | the reference run in `check.py` |
