"""03 - Directory tree and size report. See README.md."""


def build_tree(root) -> dict:
    """Part 1. Nested dict: a directory is {name: child}, a file is its size in bytes."""
    raise NotImplementedError


def dir_sizes(tree: dict) -> dict:
    """Part 2. {directory path: total bytes under it}. The root is ""."""
    raise NotImplementedError


def over_threshold(tree: dict, limit: int) -> list:
    """Part 2. (path, total) for each directory with total > limit, largest first."""
    raise NotImplementedError
