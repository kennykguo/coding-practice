"""Hidden checks for practice-env-4. Spoilers: read only after a rep.

CHECKS[folder](mod) -> list of (part, description, function). A function passes if it returns
without raising. Every check builds its own fixture in a temporary directory.
"""
import collections
import contextlib
import hashlib
import os
import tempfile
import time


# ------------------------------------------------------------------ fixtures
def make(base, spec):
    """spec: {name: bytes|str (file) | dict (directory) | ("link", target)} -> files under base."""
    os.makedirs(base, exist_ok=True)
    for name, value in spec.items():
        path = os.path.join(base, name)
        if isinstance(value, dict):
            make(path, value)
        elif isinstance(value, tuple):
            os.symlink(value[1], path)
        else:
            with open(path, "wb") as f:
                f.write(value.encode() if isinstance(value, str) else value)
    return base


@contextlib.contextmanager
def tree(spec):
    with tempfile.TemporaryDirectory() as tmp:
        yield make(os.path.join(tmp, "root"), spec)


def sha(data):
    return hashlib.sha256(data.encode() if isinstance(data, str) else data).hexdigest()


class _Reversed:
    """os.scandir result in reverse order (still a context manager and an iterator)."""

    def __init__(self, it):
        self._items = list(it)[::-1]
        getattr(it, "close", lambda: None)()
        self._iter = iter(self._items)

    def __iter__(self):
        return self

    def __next__(self):
        return next(self._iter)

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        return False

    def close(self):
        pass


@contextlib.contextmanager
def reversed_listing():
    """Make every directory listing come back in the opposite order."""
    real_scandir, real_listdir = os.scandir, os.listdir
    os.scandir = lambda *a, **k: _Reversed(real_scandir(*a, **k))
    os.listdir = lambda *a, **k: real_listdir(*a, **k)[::-1]
    try:
        yield
    finally:
        os.scandir, os.listdir = real_scandir, real_listdir


BASE = {"a.txt": "alpha", "empty.txt": "", "docs": {"b.txt": "beta", "copy.txt": "alpha",
        "deep": {"c.bin": b"\x00\xff\xfe binary"}}, "hollow": {}}


def changed(spec, path, value):
    """A deep copy of spec with one path set (or removed when value is None)."""
    out = {k: (changed(v, "", None) if isinstance(v, dict) else v) for k, v in spec.items()} if path == "" else None
    if path == "":
        return out
    out = changed(spec, "", None)
    parts, node = path.split("/"), out
    for part in parts[:-1]:
        node = node[part]
    if value is None:
        del node[parts[-1]]
    else:
        node[parts[-1]] = value
    return out


# ------------------------------------------------------------------ 01 hash tree
def checks_01(mod):
    def build(spec):
        with tree(spec) as root:
            return mod.build(root)

    def child(node, path):
        for part in path.split("/"):
            node = node.children[part]
        return node

    def file_digest_is_sha256():
        t = build(BASE)
        assert child(t, "a.txt").digest == sha("alpha")
        assert child(t, "docs/deep/c.bin").digest == sha(b"\x00\xff\xfe binary")
        assert child(t, "empty.txt").digest == sha("")

    def node_shape():
        t = build(BASE)
        assert t.is_dir and not child(t, "a.txt").is_dir and child(t, "docs").is_dir
        assert set(t.children) == {"a.txt", "empty.txt", "docs", "hollow"}
        assert set(child(t, "docs").children) == {"b.txt", "copy.txt", "deep"}

    def same_bytes_same_file_digest():
        t = build(BASE)
        assert child(t, "a.txt").digest == child(t, "docs/copy.txt").digest

    def deterministic():
        assert build(BASE).digest == build(BASE).digest

    def empty_dir_kept():
        t = build(BASE)
        assert "hollow" in t.children and t.children["hollow"].is_dir
        assert build(changed(BASE, "hollow", None)).digest != t.digest

    def empty_dir_is_not_empty_file():
        assert build({"x": {}}).digest != build({"x": ""}).digest
        assert child(build({"x": {}}), "x").digest != sha("")

    def rename_changes_parent():
        a = build({"d": {"a.txt": "same"}, "k": "v"})
        b = build({"d": {"b.txt": "same"}, "k": "v"})
        assert child(a, "d/a.txt").digest == child(b, "d/b.txt").digest
        assert child(a, "d").digest != child(b, "d").digest and a.digest != b.digest

    def deep_change_reaches_root_only_along_its_path():
        a = build(BASE)
        b = build(changed(BASE, "docs/deep/c.bin", "new"))
        assert a.digest != b.digest
        assert child(a, "docs").digest != child(b, "docs").digest
        assert child(a, "hollow").digest == child(b, "hollow").digest
        assert child(a, "docs/b.txt").digest == child(b, "docs/b.txt").digest

    def move_between_dirs_changes_root():
        assert build({"p": {"f": "x"}, "q": {}}).digest != build({"p": {}, "q": {"f": "x"}}).digest

    def swap_contents_changes_root():
        assert build({"a": "1", "b": "2"}).digest != build({"a": "2", "b": "1"}).digest

    def listing_order_does_not_matter():
        with tree(BASE) as root:
            normal = mod.build(root).digest
            with reversed_listing():
                flipped = mod.build(root).digest
        assert normal == flipped

    def symlinks_skipped():
        with tree(BASE) as plain, tree(BASE) as linked:
            os.symlink(os.path.join(linked, "a.txt"), os.path.join(linked, "link.txt"))
            os.symlink(linked, os.path.join(linked, "docs", "loop"))      # a cycle if followed
            os.symlink("nowhere", os.path.join(linked, "broken"))
            assert mod.build(plain).digest == mod.build(linked).digest

    def big_file():
        data = os.urandom(3 * 1024 * 1024 + 17)
        assert child(build({"big": data}), "big").digest == sha(data)

    def lookup_basics():
        t = build(BASE)
        assert mod.get_hash(t, "") == t.digest
        assert mod.get_hash(t, "a.txt") == sha("alpha")
        assert mod.get_hash(t, "docs") == child(t, "docs").digest
        assert mod.get_hash(t, "docs/deep/c.bin") == sha(b"\x00\xff\xfe binary")
        assert mod.get_hash(t, "hollow") == child(t, "hollow").digest

    def lookup_missing_is_none():
        t = build(BASE)
        assert mod.get_hash(t, "nope") is None
        assert mod.get_hash(t, "docs/nope/x") is None
        assert mod.get_hash(t, "a.txt/x") is None          # a path through a file
        assert mod.get_hash(t, "b.txt") is None            # exists, but one level down

    def diff_identical_is_empty():
        assert mod.diff(build(BASE), build(BASE)) == []

    def diff_three_kinds():
        new = changed(changed(changed(BASE, "a.txt", None), "docs/b.txt", "BETA"), "docs/new.txt", "n")
        got = [tuple(x) for x in mod.diff(build(BASE), build(new))]
        assert got == [("a.txt", "removed"), ("docs/b.txt", "modified"), ("docs/new.txt", "added")], got

    def diff_added_directory_lists_everything():
        new = changed(BASE, "pkg", {"m.py": "x", "sub": {"n.py": "y"}, "void": {}})
        got = [tuple(x) for x in mod.diff(build(BASE), build(new))]
        assert got == [("pkg", "added"), ("pkg/m.py", "added"), ("pkg/sub", "added"),
                       ("pkg/sub/n.py", "added"), ("pkg/void", "added")], got
        back = [tuple(x) for x in mod.diff(build(new), build(BASE))]
        assert back == [(p, "removed") for p, _ in got], back

    def diff_empty_dir():
        got = [tuple(x) for x in mod.diff(build(BASE), build(changed(BASE, "hollow", None)))]
        assert got == [("hollow", "removed")], got

    def diff_type_change():
        new = changed(BASE, "a.txt", {"inner": "i"})
        got = [tuple(x) for x in mod.diff(build(BASE), build(new))]
        assert got == [("a.txt", "added"), ("a.txt", "removed"), ("a.txt/inner", "added")], got

    def diff_rename_is_remove_plus_add():
        got = [tuple(x) for x in mod.diff(build({"d": {"a": "s"}}), build({"d": {"b": "s"}}))]
        assert got == [("d/a", "removed"), ("d/b", "added")], got

    def diff_never_opens_equal_subtrees():
        class Closed(dict):
            def _no(self, *a, **k):
                raise AssertionError("diff opened a subtree whose digests already matched")
            __iter__ = __getitem__ = items = keys = values = get = __contains__ = __len__ = _no

        old, new = build(BASE), build(changed(BASE, "a.txt", "ALPHA"))
        for t in (old, new):
            object.__setattr__(t.children["docs"], "children", Closed())
        got = [tuple(x) for x in mod.diff(old, new)]
        assert got == [("a.txt", "modified")], got

    return [
        (1, "a file's digest is the SHA-256 of its bytes (text, binary, empty)", file_digest_is_sha256),
        (1, "nodes expose is_dir, digest and children by name", node_shape),
        (1, "two files with the same bytes have the same digest", same_bytes_same_file_digest),
        (1, "building the same directory twice gives the same root digest", deterministic),
        (1, "an empty directory is a node, and removing it changes the root", empty_dir_kept),
        (1, "an empty directory and an empty file do not share a digest", empty_dir_is_not_empty_file),
        (1, "renaming a file changes its directory's digest, not the file's", rename_changes_parent),
        (1, "a deep change reaches the root and leaves sibling subtrees alone", deep_change_reaches_root_only_along_its_path),
        (1, "moving a file to another directory changes the root", move_between_dirs_changes_root),
        (1, "swapping the contents of two files changes the root", swap_contents_changes_root),
        (1, "the order of the directory listing does not change any digest", listing_order_does_not_matter),
        (1, "symlinks are skipped (file link, broken link, link that makes a cycle)", symlinks_skipped),
        (1, "a 3 MB binary file hashes correctly", big_file),
        (2, 'get_hash: "" is the root; files and directories at any depth', lookup_basics),
        (2, "get_hash: a missing path, or a path through a file, is None", lookup_missing_is_none),
        (3, "diff: identical trees give []", diff_identical_is_empty),
        (3, "diff: added, removed and modified files, sorted", diff_three_kinds),
        (3, "diff: an added or removed directory lists itself and everything under it", diff_added_directory_lists_everything),
        (3, "diff: a removed empty directory is reported", diff_empty_dir),
        (3, "diff: file replaced by a directory is removed + added", diff_type_change),
        (3, "diff: a rename shows as removed + added", diff_rename_is_remove_plus_add),
        (3, "diff: never opens a subtree whose digests match", diff_never_opens_equal_subtrees),
    ]


# ------------------------------------------------------------------ 02 snapshot + diff
def checks_02(mod):
    def snap(spec):
        with tree(spec) as root:
            return mod.snapshot(root)

    EXPECT = {"a.txt": sha("alpha"), "empty.txt": sha(""), "docs/b.txt": sha("beta"),
              "docs/copy.txt": sha("alpha"), "docs/deep/c.bin": sha(b"\x00\xff\xfe binary")}

    def whole_snapshot():
        got = snap(BASE)
        assert got == EXPECT, got

    def keys_relative():
        got = snap(BASE)
        assert all(not k.startswith(("/", ".")) for k in got), sorted(got)
        assert "docs/deep/c.bin" in got

    def same_name_different_dirs():
        got = snap({"x": {"f": "1"}, "y": {"f": "2"}, "f": "3"})
        assert got == {"x/f": sha("1"), "y/f": sha("2"), "f": sha("3")}, got

    def empty_file_kept():
        assert snap({"e": ""}) == {"e": sha("")}

    def empty_root():
        assert snap({}) == {} and snap({"only": {"dirs": {}}}) == {}

    def trailing_slash_and_pathlib():
        import pathlib
        with tree(BASE) as root:
            assert mod.snapshot(root + os.sep) == EXPECT
            assert mod.snapshot(pathlib.Path(root)) == EXPECT

    def symlinks_skipped():
        with tree(BASE) as root:
            os.symlink(os.path.join(root, "a.txt"), os.path.join(root, "link.txt"))
            os.symlink(root, os.path.join(root, "docs", "loop"))
            os.symlink("nowhere", os.path.join(root, "broken"))
            assert mod.snapshot(root) == EXPECT

    def big_file():
        data = os.urandom(3 * 1024 * 1024 + 17)
        assert snap({"big": data}) == {"big": sha(data)}

    A = {"keep": "1", "gone": "2", "edit": "3", "d/x": "4"}
    B = {"keep": "1", "edit": "33", "d/x": "4", "d/y": "5", "new": "6"}

    def diff_three_kinds():
        got = mod.diff_snapshots(A, B)
        assert got == {"added": ["d/y", "new"], "removed": ["gone"], "modified": ["edit"]}, got

    def diff_identical_and_empty():
        empty = {"added": [], "removed": [], "modified": []}
        assert mod.diff_snapshots(A, dict(A)) == empty
        assert mod.diff_snapshots({}, {}) == empty
        assert mod.diff_snapshots({}, A)["added"] == sorted(A)
        assert mod.diff_snapshots(A, {})["removed"] == sorted(A)

    def diff_sorted():
        old = {}
        new = {name: "h" for name in ["z", "b/a", "a", "m", "b"]}
        assert mod.diff_snapshots(old, new)["added"] == sorted(new)
        assert mod.diff_snapshots(new, old)["removed"] == sorted(new)
        both = mod.diff_snapshots(new, {k: "other" for k in new})
        assert both["modified"] == sorted(new) and both["added"] == [] and both["removed"] == []

    def diff_inputs_untouched():
        a, b = dict(A), dict(B)
        mod.diff_snapshots(a, b)
        assert a == A and b == B

    def end_to_end():
        with tree(BASE) as old_root, tree(changed(changed(BASE, "a.txt", None), "docs/b.txt", "B")) as new_root:
            got = mod.diff_snapshots(mod.snapshot(old_root), mod.snapshot(new_root))
        assert got == {"added": [], "removed": ["a.txt"], "modified": ["docs/b.txt"]}, got

    def renames():
        old = {"a": "h1", "b": "h2", "dup1": "h3", "dup2": "h3", "stay": "h4"}
        new = {"x/a": "h1", "b": "h2x", "dupA": "h3", "stay": "h4", "fresh": "h9"}
        assert [tuple(p) for p in mod.find_renames(old, new)] == [("a", "x/a")]
        assert mod.find_renames(old, dict(old)) == []

    return [
        (1, "snapshot maps every regular file to the SHA-256 of its bytes", whole_snapshot),
        (1, 'keys are relative to the root and use "/"', keys_relative),
        (1, "the same file name in different directories gives different keys", same_name_different_dirs),
        (1, "an empty file is in the snapshot", empty_file_kept),
        (1, "an empty root, or a root with only directories, gives {}", empty_root),
        (1, "the root may be a str with a trailing separator or a pathlib.Path", trailing_slash_and_pathlib),
        (1, "symlinks are skipped (file link, broken link, link that makes a cycle)", symlinks_skipped),
        (1, "a 3 MB binary file hashes correctly", big_file),
        (2, "diff: added, removed, modified", diff_three_kinds),
        (2, "diff: identical and empty snapshots", diff_identical_and_empty),
        (2, "diff: every list is sorted, and the lists do not overlap", diff_sorted),
        (2, "diff: does not change its inputs", diff_inputs_untouched),
        (2, "snapshot + diff on two real directories", end_to_end),
        (3, "find_renames pairs a removed and an added path with the same bytes, only when unambiguous", renames),
    ]


# ------------------------------------------------------------------ 03 tree + sizes
def checks_03(mod):
    SPEC = {"a.txt": "12345", "empty.txt": "", "docs": {"b.txt": "x" * 10, "deep": {"c.bin": b"\x00" * 30}},
            "hollow": {}}
    TREE = {"a.txt": 5, "empty.txt": 0, "docs": {"b.txt": 10, "deep": {"c.bin": 30}}, "hollow": {}}

    def build():
        with tree(SPEC) as root:
            got = mod.build_tree(root)
        assert got == TREE, got

    def build_symlinks():
        with tree(SPEC) as root:
            os.symlink(os.path.join(root, "a.txt"), os.path.join(root, "link.txt"))
            os.symlink(root, os.path.join(root, "docs", "loop"))
            assert mod.build_tree(root) == TREE

    def build_empty_root():
        with tree({}) as root:
            assert mod.build_tree(root) == {}

    def build_bytes_not_chars():
        with tree({"u.txt": "héllo"}) as root:          # 5 characters, 6 bytes
            assert mod.build_tree(root) == {"u.txt": 6}

    def sizes():
        got = mod.dir_sizes(TREE)
        assert got == {"": 45, "docs": 40, "docs/deep": 30, "hollow": 0}, got

    def sizes_edge():
        assert mod.dir_sizes({}) == {"": 0}
        assert mod.dir_sizes({"f": 7}) == {"": 7}
        assert mod.dir_sizes({"a": {"b": {"c": {}}}}) == {"": 0, "a": 0, "a/b": 0, "a/b/c": 0}

    def sizes_same_name():
        got = mod.dir_sizes({"x": {"d": {"f": 1}}, "y": {"d": {"f": 2}}})
        assert got == {"": 3, "x": 1, "x/d": 1, "y": 2, "y/d": 2}, got

    def sizes_input_untouched():
        import copy
        t = copy.deepcopy(TREE)
        mod.dir_sizes(t)
        assert t == TREE

    def threshold():
        got = [tuple(x) for x in mod.over_threshold(TREE, 29)]
        assert got == [("", 45), ("docs", 40), ("docs/deep", 30)], got

    def threshold_strict():
        assert [tuple(x) for x in mod.over_threshold(TREE, 30)] == [("", 45), ("docs", 40)]
        assert mod.over_threshold(TREE, 45) == []
        assert [tuple(x) for x in mod.over_threshold({"a": {}}, -1)] == [("", 0), ("a", 0)]

    def threshold_ties():
        t = {"b": {"f": 5}, "a": {"f": 5}, "c": {"f": 9}}
        assert [tuple(x) for x in mod.over_threshold(t, 4)] == [("", 19), ("c", 9), ("a", 5), ("b", 5)]

    def deep():
        t = {}
        node = t
        for _ in range(20000):
            node["d"] = {"f": 1}
            node = node["d"]
        got = mod.dir_sizes(t)
        assert got[""] == 20000 and len(got) == 20001

    return [
        (1, "build_tree: nested dicts, file sizes in bytes, empty directory kept", build),
        (1, "build_tree: symlinks skipped (also one that makes a cycle)", build_symlinks),
        (1, "build_tree: an empty root gives {}", build_empty_root),
        (1, "build_tree: size is bytes on disk, not characters", build_bytes_not_chars),
        (2, 'dir_sizes: every directory, root as "", totals include all levels', sizes),
        (2, "dir_sizes: empty tree, one file, a chain of empty directories", sizes_edge),
        (2, "dir_sizes: the same directory name under two parents", sizes_same_name),
        (2, "dir_sizes: does not change its input", sizes_input_untouched),
        (2, "over_threshold: largest first", threshold),
        (2, "over_threshold: strictly greater than the limit", threshold_strict),
        (2, "over_threshold: equal totals are ordered by path", threshold_ties),
        (3, "dir_sizes works on a tree 20,000 levels deep", deep),
    ]


# ------------------------------------------------------------------ 04 flatten + rebuild
def checks_04(mod):
    Point = collections.namedtuple("Point", "x y")
    OBJ = [1, (2, [3, "four"]), {"k": 5, "m": {"n": [6, None]}}, [], (), {}, (7,)]
    LEAVES = [1, 2, 3, "four", 5, 6, None, 7]

    def flat():
        assert mod.flatten(OBJ) == LEAVES, mod.flatten(OBJ)

    def flat_leaf_and_empty():
        assert mod.flatten(5) == [5] and mod.flatten("abc") == ["abc"] and mod.flatten(None) == [None]
        assert mod.flatten([]) == [] and mod.flatten({}) == [] and mod.flatten(([], {})) == []

    def flat_dict_order():
        assert mod.flatten({"b": 1, "a": 2, 3: 0}) == [1, 2, 0]

    def flat_leaf_types():
        s, b = {1, 2}, b"xy"
        got = mod.flatten([s, b, 1.5, True])
        assert got == [s, b, 1.5, True] and got[0] is s

    def round_trip():
        got = mod.rebuild(OBJ, mod.flatten(OBJ))
        assert got == OBJ
        assert type(got[1]) is tuple and type(got[1][1]) is list and type(got[6]) is tuple
        assert type(got[3]) is list and type(got[4]) is tuple and type(got[5]) is dict

    def new_values():
        got = mod.rebuild(OBJ, list("abcdefgh"))
        assert got == ["a", ("b", ["c", "d"]), {"k": "e", "m": {"n": ["f", "g"]}}, [], (), {}, ("h",)], got

    def leaves_can_be_containers():
        assert mod.rebuild([0, (0,)], [[1, 2], {"z": 3}]) == [[1, 2], ({"z": 3},)]

    def single_leaf():
        assert mod.rebuild(5, [9]) == 9 and mod.rebuild([], []) == []

    def wrong_count():
        for leaves in ([1], [1, 2, 3], []):
            try:
                mod.rebuild([0, (0,)], leaves)
            except ValueError:
                continue
            raise AssertionError(f"rebuild([0, (0,)], {leaves}) must raise ValueError")

    def input_untouched():
        import copy
        before = copy.deepcopy(OBJ)
        got = mod.rebuild(OBJ, list("abcdefgh"))
        assert OBJ == before and got is not OBJ and got[2] is not OBJ[2]

    def any_iterable():
        assert mod.rebuild([0, [0]], iter("xy")) == ["x", ["y"]]
        assert mod.rebuild((0, 0), (n for n in (1, 2))) == (1, 2)

    def deep():
        obj = [[[[[[[[[[1]]]]]]]]], {"a": ({"b": [2]},)}]
        assert mod.flatten(obj) == [1, 2] and mod.rebuild(obj, [8, 9]) == [[[[[[[[[[8]]]]]]]]], {"a": ({"b": [9]},)}]

    def namedtuples():
        got = mod.rebuild([Point(1, (2, 3))], [7, 8, 9])
        assert got == [Point(7, (8, 9))] and type(got[0]) is Point

    return [
        (1, "flatten: lists, tuples and dict values, left to right; empty containers add nothing", flat),
        (1, "flatten: a lone leaf, a string, None, empty containers", flat_leaf_and_empty),
        (1, "flatten: dict values in insertion order, keys are not leaves", flat_dict_order),
        (1, "flatten: sets, bytes, floats and bools are leaves", flat_leaf_types),
        (1, "flatten: ten levels deep", deep),
        (2, "rebuild(obj, flatten(obj)) == obj, with the same container types", round_trip),
        (2, "rebuild: new values land in the right places", new_values),
        (2, "rebuild: a replacement value that is a container is placed as is", leaves_can_be_containers),
        (2, "rebuild: obj is a single leaf; obj is empty", single_leaf),
        (2, "rebuild: too few or too many leaves raises ValueError", wrong_count),
        (2, "rebuild: returns new containers and leaves the input alone", input_untouched),
        (2, "rebuild: leaves can be any iterable", any_iterable),
        (3, "rebuild keeps a namedtuple's type", namedtuples),
    ]


# ------------------------------------------------------------------ 05 key-value store
def checks_05(mod):
    def basics():
        kv = mod.KV()
        assert kv.get("a") is None
        kv.set("a", 1)
        kv.set("a", 2)
        assert kv.get("a") == 2
        assert kv.delete("a") is True and kv.get("a") is None and kv.delete("a") is False

    def falsy_values():
        kv = mod.KV()
        kv.set("z", 0)
        kv.set("e", "")
        assert kv.get("z") == 0 and kv.get("e") == "" and kv.delete("z") is True

    def no_transaction():
        kv = mod.KV()
        assert kv.commit() is False and kv.rollback() is False

    def rollback_one():
        kv = mod.KV()
        kv.set("a", 1)
        kv.set("b", 2)
        kv.begin()
        kv.set("a", 10)
        kv.set("a", 11)
        kv.set("new", 3)
        assert kv.delete("b") is True
        assert (kv.get("a"), kv.get("b"), kv.get("new")) == (11, None, 3)
        assert kv.rollback() is True
        assert (kv.get("a"), kv.get("b"), kv.get("new")) == (1, 2, None)
        assert kv.rollback() is False

    def commit_one():
        kv = mod.KV()
        kv.set("a", 1)
        kv.begin()
        kv.set("a", 2)
        kv.delete("a")
        kv.set("b", 3)
        assert kv.commit() is True
        assert kv.get("a") is None and kv.get("b") == 3
        assert kv.commit() is False and kv.rollback() is False and kv.get("b") == 3

    def nested_rollback_inner():
        kv = mod.KV()
        kv.set("a", 1)
        kv.begin()
        kv.set("a", 2)
        kv.begin()
        kv.set("a", 3)
        kv.set("b", 9)
        assert kv.rollback() is True
        assert kv.get("a") == 2 and kv.get("b") is None
        assert kv.rollback() is True
        assert kv.get("a") == 1 and kv.rollback() is False

    def nested_commit_inner_rollback_outer():
        kv = mod.KV()
        kv.set("a", 1)
        kv.begin()
        kv.begin()
        kv.set("a", 3)
        kv.set("b", 9)
        assert kv.commit() is True
        assert kv.get("a") == 3
        assert kv.rollback() is True            # the outer one is still open
        assert kv.get("a") == 1 and kv.get("b") is None
        assert kv.rollback() is False

    def nested_commit_keeps_outer_value():
        kv = mod.KV()
        kv.set("a", 1)
        kv.begin()
        kv.set("a", 2)
        kv.begin()
        kv.set("a", 3)
        kv.commit()
        kv.rollback()
        assert kv.get("a") == 1

    def nested_commit_both():
        kv = mod.KV()
        kv.begin()
        kv.set("a", 1)
        kv.begin()
        kv.set("b", 2)
        kv.delete("a")
        assert kv.commit() is True and kv.commit() is True and kv.commit() is False
        assert kv.get("a") is None and kv.get("b") == 2

    def delete_inside_then_rollback():
        kv = mod.KV()
        kv.set("a", 1)
        kv.begin()
        kv.delete("a")
        kv.set("a", 5)
        kv.delete("a")
        kv.rollback()
        assert kv.get("a") == 1

    def three_levels():
        kv = mod.KV()
        for level in range(3):
            kv.begin()
            kv.set("k", level)
        assert kv.get("k") == 2
        kv.rollback()
        assert kv.get("k") == 1
        kv.commit()
        assert kv.get("k") == 1
        kv.rollback()
        assert kv.get("k") is None and kv.commit() is False

    def begin_is_cheap():
        kv = mod.KV()
        for i in range(200000):
            kv.set(i, i)
        start = time.perf_counter()
        for i in range(3000):
            kv.begin()
            kv.set(i, -1)
        for _ in range(3000):
            kv.rollback()
        took = time.perf_counter() - start
        assert kv.get(5) == 5 and kv.get(199999) == 199999
        assert took < 1.0, f"3000 nested transactions on 200,000 keys took {took:.1f} s: begin() copies the store"

    return [
        (1, "get / set / delete outside a transaction", basics),
        (1, "0 and '' are real values", falsy_values),
        (1, "commit and rollback with no open transaction return False", no_transaction),
        (1, "rollback undoes sets, new keys and deletes", rollback_one),
        (1, "commit keeps the changes and closes the transaction", commit_one),
        (1, "delete, set, delete in one transaction, then rollback", delete_inside_then_rollback),
        (2, "nested: rollback closes only the innermost transaction", nested_rollback_inner),
        (2, "nested: commit inner, rollback outer undoes the inner changes too", nested_commit_inner_rollback_outer),
        (2, "nested: after inner commit, outer rollback restores the value from before the outer begin", nested_commit_keeps_outer_value),
        (2, "nested: commit closes one level at a time", nested_commit_both),
        (2, "three levels: rollback, commit, rollback", three_levels),
        (3, "begin() does not copy the store (3000 nested transactions on 200,000 keys < 1 s)", begin_is_cheap),
    ]


CHECKS = {"01": checks_01, "02": checks_02, "03": checks_03, "04": checks_04, "05": checks_05}
