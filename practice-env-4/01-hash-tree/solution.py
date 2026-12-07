"""01 - Hash tree: build, look up, diff. See README.md."""
from dataclasses import dataclass, field


@dataclass
class Node:
    name: str
    is_dir: bool
    digest: str
    children: dict = field(default_factory=dict)   # name -> Node (directories only)


def build(path) -> Node:
    """Part 1. The tree for the directory at `path`, with a digest on every node."""
    raise NotImplementedError


def get_hash(tree: Node, path: str):
    """Part 2. The digest stored at `path` inside `tree`, or None."""
    raise NotImplementedError


def diff(old: Node, new: Node) -> list:
    """Part 3. Sorted (path, kind) pairs; kind is "added", "removed" or "modified"."""
    raise NotImplementedError
