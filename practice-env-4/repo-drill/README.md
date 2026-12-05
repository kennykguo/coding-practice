# Repository drill: a feature inside an unfamiliar checkout

The real session happens inside an existing open-source repository that you have not seen. This drill
rehearses that with `fsspec`, a Python library that puts one interface (`ls`, `walk`, `open`, `info`) over
many filesystems. The repository in the real session will be different. The method is the same.

## Set up (once, before the timer)

```bash
sh practice-env-4/repo-drill/setup.sh
```

It clones the library at a fixed commit into `repo-drill/fsspec/`, makes `repo-drill/.venv/` and installs
the project with its own `test` extra. Both folders are ignored by git.

## Rep 1: orientation only (10 min, no feature)

Start a timer. Do not open this file again until it stops. Answer aloud, with a file and a line number:

1. How does this project say to install it for development, and how do you run its tests?
2. Where is `LocalFileSystem`? Which class does it extend, and where is that class?
3. Where is `walk` defined? What does it yield? Which method does it call to list one directory?
4. What does one entry of `ls(path, detail=True)` look like on the local filesystem? Print one.
5. Find a test near `walk`. Run only that test. What does the last line of the output say?
6. Which fixture gives a test an empty in-memory filesystem? Where is it defined?
7. How does a test in this repository get a temporary directory on disk?
8. A symlink to a directory: what `type` does `ls` report for it? Does `find` go into it?

<details><summary>Answers for this commit</summary>

1. `pyproject.toml` has a `test` extra: `pip install -e ".[test]"`, then `pytest`. The docs folder has a
   developer page that says the same.
2. `fsspec/implementations/local.py`, `class LocalFileSystem(AbstractFileSystem)`. The base class is in
   `fsspec/spec.py`.
3. `AbstractFileSystem.walk` in `fsspec/spec.py`. It yields `(path, dirs, files)` like `os.walk` and
   calls `self.ls(path, detail=True)`. So a new filesystem only has to implement `ls`.
4. A dict: `name` (full path), `size`, `type` (`"file"`, `"directory"` or `"other"`), plus `islink`,
   `mtime` and more on the local filesystem. The in-memory one has `name`, `size`, `type`, `created`.
5. `pytest fsspec/tests/test_spec.py -k walk -q` runs one test. Read the count: `1 passed, 465 deselected`.
   Without the `test` extra this file fails at import (it needs numpy and aiohttp): an error at
   collection is not a failing test, and a skipped file is not a passing one.
6. `m`, in `fsspec/conftest.py`. It clears the store before and after each test, because the in-memory
   filesystem is shared by the whole process.
7. pytest's `tmpdir` / `tmp_path` fixtures (`fsspec/implementations/tests/test_local.py` uses `tmpdir`).
8. `"other"`, with `islink: True`. `find` does not go into it. A symlink to a file has type `"file"` and
   `islink: True`.

</details>

## Rep 2: the feature (40 min)

Pick one task. Speak the spec from the problem README, then work in the checkout.

| Task | Add | Spec |
|------|-----|------|
| A | `fsspec/hashtree.py` with `build(fs, path)`, `get_hash(tree, path)`, `diff(old, new)`. Tests in `fsspec/tests/test_hashtree.py`. | [01 hash tree](../01-hash-tree/README.md) |
| B | `fsspec/snapshot.py` with `snapshot(fs, root)`, `diff_snapshots(old, new)`. Tests in `fsspec/tests/test_snapshot.py`. | [02 snapshot and diff](../02-snapshot-diff/README.md) |

The one change from the plain version: the first argument is a filesystem object. Use only its methods
(`fs.ls`, `fs.open`, `fs.info`, ...). Do not import `os`. Then the same code works on local disk and on the
in-memory filesystem, and your tests need no real files.

Rules for the rep:

- Autocomplete and AI off. The library's own source and docs are allowed: say so when you open them.
- Write tests in the repository's style (pytest functions, its fixtures). Run only your file:
  `pytest fsspec/tests/test_hashtree.py -q -x`.
- Run Part 1 before you start Part 2.
- Before you stop, run one existing test file near your change to show you broke nothing.

Afterwards:

```bash
practice-env-4/repo-drill/.venv/bin/python practice-env-4/repo-drill/check_repo.py --reveal
sh practice-env-4/repo-drill/reset.sh        # stashes your attempt, clean checkout for the next rep
```

## Rep 3: a different codebase, no download (10 min)

The method must not depend on this one library. Python's standard library is a large unfamiliar codebase
that is already on your disk:

```bash
python3 -c "import shutil; print(shutil.__file__)"
```

Timer on, answer with file and line: How does `shutil.copytree` treat symlinks by default? Which function
does `os.walk` use to list a directory, and where does it decide not to enter a symlinked directory? What
does `filecmp.dircmp` compare to decide that two files are the same, and why can that be wrong?

## The method (works in any repository)

| Minute | Do | Commands |
|--------|----|----------|
| 0-1 | Read how the project is installed and tested. | `ls`, `README`, `pyproject.toml` / `setup.cfg` / `Makefile`, the CI workflow file |
| 1-2 | Prove the baseline before you touch anything. | `git status`, then one small test file: `pytest path/to/test_x.py -q` |
| 2-4 | Go from the behaviour to the code. Start from a name in the spec. | `grep -rn "def walk" .`, `grep -rn "class LocalFileSystem" .`, then read that one function |
| 4-5 | Find the nearest test and copy its shape: imports, fixtures, naming. | `grep -rn "def test_.*walk" .`, `grep -rn "fixture" conftest.py` |
| 5+ | Say where your code and tests will go, and why. Then write the smallest Part 1 and its first test. | `pytest path/to/test_new.py -q -x` |

Say aloud what you are skipping: "there are 30 filesystem implementations here, I only need the base class
and one test". Follow only the layers you need. Keep the names, error handling and test style you find.
