"""Reference for 02-snapshot-diff."""
import hashlib
import os

BUG = None
BUGS = ["absolute_keys", "basename_keys", "skips_empty_files", "follows_symlinks", "hash_of_name",
        "text_mode", "root_only", "no_modified", "no_removed", "unsorted", "modified_includes_added",
        "renames_ambiguous"]


def _digest(path):
    if BUG == "hash_of_name":
        return hashlib.sha256(os.path.basename(path).encode()).hexdigest()
    if BUG == "text_mode":
        with open(path, encoding="utf-8", errors="replace") as f:
            return hashlib.sha256(f.read().encode()).hexdigest()
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 16), b""):
            h.update(chunk)
    return h.hexdigest()


def snapshot(root):
    out = {}
    for dirpath, dirnames, filenames in os.walk(root):      # does not enter symlinked directories
        for name in filenames:
            full = os.path.join(dirpath, name)
            if os.path.islink(full) and BUG != "follows_symlinks":
                continue
            if BUG == "skips_empty_files" and os.path.getsize(full) == 0:
                continue
            key = os.path.relpath(full, root).replace(os.sep, "/")
            if BUG == "absolute_keys":
                key = full
            if BUG == "basename_keys":
                key = name
            out[key] = _digest(full)
        if BUG == "root_only":
            break
    return out


def diff_snapshots(old, new):
    added = [p for p in new if p not in old]
    removed = [] if BUG == "no_removed" else [p for p in old if p not in new]
    modified = [p for p in old if p in new and old[p] != new[p]]
    if BUG == "no_modified":
        modified = []
    if BUG == "modified_includes_added":
        modified += added
    rev = BUG == "unsorted"
    return {"added": sorted(added, reverse=rev), "removed": sorted(removed, reverse=rev),
            "modified": sorted(modified, reverse=rev)}


def find_renames(old, new):
    """Part 3. (old_path, new_path) pairs: same bytes, and the match is unambiguous."""
    d = diff_snapshots(old, new)
    by_digest_removed, by_digest_added = {}, {}
    for p in d["removed"]:
        by_digest_removed.setdefault(old[p], []).append(p)
    for p in d["added"]:
        by_digest_added.setdefault(new[p], []).append(p)
    pairs = []
    for digest, gone in by_digest_removed.items():
        came = by_digest_added.get(digest, [])
        if BUG == "renames_ambiguous":
            pairs += list(zip(sorted(gone), sorted(came)))
        elif len(gone) == 1 and len(came) == 1:
            pairs.append((gone[0], came[0]))
    return sorted(pairs)
