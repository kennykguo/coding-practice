import hashlib, os, tempfile, shutil
from dataclasses import dataclass, field


@dataclass
class Node:
    name: str
    is_dir: bool
    digest: str
    children: dict = field(default_factory=dict)   # name -> node (directories only)


# ---------------- part 1: build ----------------

def build(path):
    name = os.path.basename(path)

    # file: hash its bytes
    if os.path.isfile(path):
        with open(path, "rb") as f:
            digest = hashlib.sha256(f.read()).hexdigest()
        return Node(name, False, digest)

    # directory: build every child first
    node = Node(name, True, "")
    for entry in os.scandir(path):
        if entry.is_symlink():          # only if the interviewer says to skip symlinks
            continue
        node.children[entry.name] = build(entry.path)

    # then hash (is_dir, name, digest) of each child, in sorted order
    to_hash = []
    for child_name in sorted(node.children):
        child = node.children[child_name]
        to_hash.append((child.is_dir, child_name, child.digest))
    node.digest = hashlib.sha256(str(to_hash).encode()).hexdigest()
    return node


# ---------------- part 2: get_hash ----------------

def get_hash(tree, path):
    node = tree
    for part in path.split("/"):
        if part == "":                  # "" means the root; also ignores extra slashes
            continue
        if part not in node.children:   # missing, or trying to go through a file
            return None
        node = node.children[part]
    return node.digest


# ---------------- part 3: diff ----------------

def join(parent_path, name):
    if parent_path == "":
        return name
    return parent_path + "/" + name


def all_paths(node, path):
    # this node's path, plus every path below it
    result = [path]
    for child_name in node.children:
        child = node.children[child_name]
        result = result + all_paths(child, join(path, child_name))
    return result


def diff(old, new, path=""):
    if old.digest == new.digest:
        return []                       # nothing changed below here: skip

    rows = []
    names = set(old.children) | set(new.children)    # every child name on either side

    for name in names:
        child_path = join(path, name)
        a = old.children.get(name)      # None if not in old
        b = new.children.get(name)      # None if not in new

        if a is not None and b is not None and a.is_dir == b.is_dir:
            # same kind of thing on both sides
            if a.digest != b.digest:
                if a.is_dir:
                    rows = rows + diff(a, b, child_path)
                else:
                    rows.append((child_path, "modified"))
        else:
            # missing on one side, or file <-> folder
            if a is not None:
                for p in all_paths(a, child_path):
                    rows.append((p, "removed"))
            if b is not None:
                for p in all_paths(b, child_path):
                    rows.append((p, "added"))

    return sorted(rows)


# ---------------- tests ----------------

with tempfile.TemporaryDirectory() as d:
    os.makedirs(d + "/docs")
    os.makedirs(d + "/hollow")
    open(d + "/a.txt", "w").write("alpha")
    open(d + "/docs/b.txt", "w").write("beta")

    old = build(d)

    # part 1
    beta = hashlib.sha256(b"beta").hexdigest()
    assert old.children["docs"].children["b.txt"].digest == beta

    # part 2
    assert get_hash(old, "docs/b.txt") == beta
    assert get_hash(old, "") == old.digest
    assert get_hash(old, "nope") is None

    # part 3: the spec example
    open(d + "/docs/b.txt", "w").write("BETA")
    os.remove(d + "/a.txt")
    open(d + "/docs/new.txt", "w").write("n")
    new = build(d)
    assert diff(old, new) == [("a.txt", "removed"), ("docs/b.txt", "modified"), ("docs/new.txt", "added")]

    # whole folder removed
    old = build(d)
    shutil.rmtree(d + "/docs")
    assert diff(old, build(d)) == [("docs", "removed"), ("docs/b.txt", "removed"), ("docs/new.txt", "removed")]

print("all ok")
