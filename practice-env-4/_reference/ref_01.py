"""Reference for 01-hash-tree. BUG selects a seeded bug (used to grade your tests)."""
import hashlib
import os
from dataclasses import dataclass, field

BUG = None
BUGS = ["no_names", "drops_empty_dirs", "no_domain", "follows_symlinks", "hash_of_name",
        "lookup_root_none", "lookup_missing_raises", "lookup_first_level_only",
        "diff_no_removed", "diff_unsorted", "diff_added_dir_top_only", "diff_type_change_modified",
        "diff_modified_dirs"]


@dataclass
class Node:
    name: str
    is_dir: bool
    digest: str
    children: dict = field(default_factory=dict)   # name -> Node, directories only


def _file_digest(path):
    if BUG == "hash_of_name":
        return hashlib.sha256(os.path.basename(path).encode()).hexdigest()
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 16), b""):   # constant memory for big files
            h.update(chunk)
    return h.hexdigest()


def build(path, name=""):
    if not os.path.isdir(path):
        return Node(name, False, _file_digest(path))
    children = {}
    with os.scandir(path) as entries:
        for entry in entries:
            if entry.is_symlink() and BUG != "follows_symlinks":
                continue
            child = build(entry.path, entry.name)
            if BUG == "drops_empty_dirs" and child.is_dir and not child.children:
                continue
            children[entry.name] = child
    # The digest covers each child's type, name and digest, in sorted name order.
    # "dir\0" keeps an empty directory different from an empty file.
    h = hashlib.sha256(b"" if BUG == "no_domain" else b"dir\0")
    for child_name in sorted(children):
        child = children[child_name]
        kind = "d" if child.is_dir else "f"
        label = "" if BUG == "no_names" else child_name
        h.update(f"{kind} {label}\0{child.digest}\n".encode("utf-8", "surrogateescape"))
    return Node(name, True, h.hexdigest(), children)


def get_hash(tree, path):
    parts = [p for p in path.split("/") if p]
    if BUG == "lookup_root_none" and not parts:
        return None
    if BUG == "lookup_first_level_only":
        parts = parts[-1:]
    node = tree
    for part in parts:
        if BUG == "lookup_missing_raises":
            node = node.children[part]
            continue
        if not node.is_dir or part not in node.children:
            return None
        node = node.children[part]
    return node.digest


def _join(prefix, name):
    return f"{prefix}/{name}" if prefix else name


def diff(old, new):
    out = []

    def everything(node, path, kind):
        out.append((path, kind))
        if BUG == "diff_added_dir_top_only":
            return
        for name, child in node.children.items():
            everything(child, _join(path, name), kind)

    def walk(a, b, path):
        if a.is_dir == b.is_dir and a.digest == b.digest:
            return                                   # equal subtree: never opened
        if a.is_dir != b.is_dir:
            if BUG == "diff_type_change_modified":
                out.append((path, "modified"))
                return
            everything(a, path, "removed")
            everything(b, path, "added")
            return
        if not a.is_dir:
            out.append((path, "modified"))
            return
        if BUG == "diff_modified_dirs" and path:
            out.append((path, "modified"))
        for name in set(a.children) | set(b.children):
            child_path = _join(path, name)
            if name not in b.children:
                if BUG != "diff_no_removed":
                    everything(a.children[name], child_path, "removed")
            elif name not in a.children:
                everything(b.children[name], child_path, "added")
            else:
                walk(a.children[name], b.children[name], child_path)

    walk(old, new, "")
    return sorted(out, reverse=(BUG == "diff_unsorted"))
