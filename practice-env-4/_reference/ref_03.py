"""Reference for 03-tree-size-report."""
import os

BUG = None
BUGS = ["drops_empty_dirs", "direct_only", "root_missing", "threshold_ge", "sort_by_path",
        "follows_symlinks", "size_zero_files_dropped", "leading_slash", "counts_entries",
        "includes_files"]


def build_tree(root):
    tree = {}
    with os.scandir(root) as entries:
        for entry in entries:
            if entry.is_symlink() and BUG != "follows_symlinks":
                continue
            if entry.is_dir():
                sub = build_tree(entry.path)
                if BUG == "drops_empty_dirs" and not sub:
                    continue
                tree[entry.name] = sub
            else:
                size = 1 if BUG == "counts_entries" else entry.stat().st_size
                if BUG == "size_zero_files_dropped" and size == 0:
                    continue
                tree[entry.name] = size
    return tree


def dir_sizes(tree):
    """path -> total bytes under it. Root is "". Iterative post-order: no recursion limit."""
    sizes = {}
    lead = "/" if BUG == "leading_slash" else ""
    stack = [(lead, tree, False)]
    while stack:
        path, node, children_done = stack.pop()
        if not children_done:
            stack.append((path, node, True))
            for name, value in node.items():
                if isinstance(value, dict):
                    stack.append((f"{path}/{name}" if path else name, value, False))
            continue
        total = 0
        for name, value in node.items():
            if isinstance(value, dict):
                total += 0 if BUG == "direct_only" else sizes[f"{path}/{name}" if path else name]
            else:
                total += value
                if BUG == "includes_files":
                    sizes[f"{path}/{name}" if path else name] = value
        sizes[path] = total
    if BUG == "root_missing":
        del sizes[lead]
    return sizes


def over_threshold(tree, limit):
    """(path, total) for directories with total > limit: largest first, then by path."""
    keep = [(p, s) for p, s in dir_sizes(tree).items() if (s >= limit if BUG == "threshold_ge" else s > limit)]
    if BUG == "sort_by_path":
        return sorted(keep)
    return sorted(keep, key=lambda item: (-item[1], item[0]))
