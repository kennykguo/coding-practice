"""02 - Directory snapshot and diff. See README.md."""


def snapshot(root) -> dict:
    """Part 1. {relative path: SHA-256 hex digest} for every regular file under root."""
    raise NotImplementedError


def diff_snapshots(old: dict, new: dict) -> dict:
    """Part 2. {"added": [...], "removed": [...], "modified": [...]}, each list sorted."""
    raise NotImplementedError


def find_renames(old: dict, new: dict) -> list:
    """Part 3. Sorted (old path, new path) pairs."""
    raise NotImplementedError
