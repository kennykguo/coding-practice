"""
After-the-rep checker for the repository drill. Run it with the drill's virtualenv:

  repo-drill/.venv/bin/python repo-drill/check_repo.py            # whichever task file exists
  repo-drill/.venv/bin/python repo-drill/check_repo.py --reveal

Task A: fsspec/hashtree.py   build(fs, path), get_hash(tree, path), diff(old, new)
Task B: fsspec/snapshot.py   snapshot(fs, root), diff_snapshots(old, new)

It runs the hidden checks of problem 01 or 02 through fsspec's local filesystem, then a few
checks on the in-memory filesystem, then your own pytest file.
"""
import importlib
import os
import subprocess
import sys
import types

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "_reference"))
REPO = os.path.join(HERE, "fsspec")


def memory_fs():
    import fsspec
    m = fsspec.filesystem("memory")
    m.store.clear()
    m.pseudo_dirs.clear()
    m.pseudo_dirs.append("")
    m.pipe({"/root/a.txt": b"alpha", "/root/docs/b.txt": b"beta", "/root/docs/deep/c.bin": b"\x00\xff"})
    m.mkdir("/root/hollow")
    return m


def run(part_checks, reveal):
    failed = 0
    for part, desc, fn in part_checks:
        try:
            fn()
        except BaseException as e:   # noqa: BLE001
            failed += 1
            print(f"  FAIL part {part}: {desc}" + (f"\n         {type(e).__name__}: {e}"[:300] if reveal else ""))
    print(f"  {len(part_checks) - failed}/{len(part_checks)} checks pass")


def task_a(reveal):
    import checks
    from fsspec.implementations.local import LocalFileSystem
    ht = importlib.import_module("fsspec.hashtree")
    local = LocalFileSystem()
    print("Task A, local filesystem:")
    run(checks.CHECKS["01"](types.SimpleNamespace(
        build=lambda p: ht.build(local, p), get_hash=ht.get_hash, diff=ht.diff)), reveal)

    def memory_build():
        t = ht.build(memory_fs(), "/root")
        assert set(t.children) == {"a.txt", "docs", "hollow"}, sorted(t.children)
        assert ht.get_hash(t, "a.txt") == checks.sha("alpha")
        assert ht.get_hash(t, "docs/deep/c.bin") == checks.sha(b"\x00\xff")
        assert t.children["hollow"].is_dir and not t.children["hollow"].children

    def memory_matches_local():
        spec = {"a.txt": "alpha", "docs": {"b.txt": "beta", "deep": {"c.bin": b"\x00\xff"}}, "hollow": {}}
        with checks.tree(spec) as root:
            assert ht.build(local, root).digest == ht.build(memory_fs(), "/root").digest

    def memory_diff():
        old = ht.build(memory_fs(), "/root")
        m = memory_fs()
        m.pipe("/root/docs/b.txt", b"BETA")
        m.rm("/root/a.txt")
        got = [tuple(x) for x in ht.diff(old, ht.build(m, "/root"))]
        assert got == [("a.txt", "removed"), ("docs/b.txt", "modified")], got

    print("Task A, in-memory filesystem:")
    run([(1, "build on the memory filesystem: names, file digests, empty directory", memory_build),
         (1, "the same content gives the same root digest on both filesystems", memory_matches_local),
         (3, "diff of two trees built on the memory filesystem", memory_diff)], reveal)


def task_b(reveal):
    import checks
    from fsspec.implementations.local import LocalFileSystem
    sn = importlib.import_module("fsspec.snapshot")
    local = LocalFileSystem()
    print("Task B, local filesystem:")
    ns = types.SimpleNamespace(snapshot=lambda root: sn.snapshot(local, root), diff_snapshots=sn.diff_snapshots)
    run([c for c in checks.CHECKS["02"](ns) if c[0] <= 2], reveal)

    def memory_snapshot():
        got = sn.snapshot(memory_fs(), "/root")
        assert got == {"a.txt": checks.sha("alpha"), "docs/b.txt": checks.sha("beta"),
                       "docs/deep/c.bin": checks.sha(b"\x00\xff")}, got

    def memory_trailing_slash():
        assert sn.snapshot(memory_fs(), "/root/") == sn.snapshot(memory_fs(), "/root")

    print("Task B, in-memory filesystem:")
    run([(1, "snapshot on the memory filesystem has relative keys and SHA-256 values", memory_snapshot),
         (1, "a trailing slash on the root changes nothing", memory_trailing_slash)], reveal)


def main():
    reveal = "--reveal" in sys.argv
    found = False
    for name, task in (("hashtree", task_a), ("snapshot", task_b)):
        if os.path.exists(os.path.join(REPO, "fsspec", f"{name}.py")):
            found = True
            task(reveal)
            test = os.path.join(REPO, "fsspec", "tests", f"test_{name}.py")
            if os.path.exists(test):
                p = subprocess.run([sys.executable, "-m", "pytest", test, "-q"], cwd=REPO,
                                   capture_output=True, text=True)
                print("Your tests: " + p.stdout.strip().splitlines()[-1])
            else:
                print(f"Your tests: fsspec/tests/test_{name}.py does not exist. Tests are half of the exercise.")
    if not found:
        sys.exit("Nothing to check yet: add fsspec/hashtree.py or fsspec/snapshot.py inside repo-drill/fsspec.")


if __name__ == "__main__":
    main()
