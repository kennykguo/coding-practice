import hashlib, os, tempfile, shutil


def snapshot(root, current_path = "") -> dict:
    """part 1. {relative path: sha-256 hex digest} for every regular file under root."""
    res = {}

    # base case -> file reached
    for entry in os.scandir(root):
        if not entry.is_dir():
           # it's a file
            with open(entry.path, "rb") as f:
                contents = f.read()
                res[os.path.join(current_path, entry.name)] = hashlib.sha256(contents).hexdigest()
        else: # it's a directory
            res = res | snapshot(entry, os.path.join(current_path, entry.name))

    return res

# finished in 16 minutes




def diff_snapshots(old: dict, new: dict) -> dict:
    """part 2. {"added": [...], "removed": [...], "modified": [...]}, each list sorted."""
    total_keys = old | new
    res = {}
    res["added"] = []
    res["removed"] = []
    res["modified"] = []
    for key in total_keys:
        # get the entry, see if it's in both old or new
        if key in old and key in new:
            # both dictionaries, check if changed
            if old[key] != new[key]:
                # add modified
                res["modified"].append(key)
        if key not in old:
            # was added
            res["added"].append(key)
        if key not in new:
            # was removed
            res["removed"].append(key)

    res["added"].sort()
    res["removed"].sort()
    res["modified"].sort()
    return res

# finished in 10 minutes

from collections import Counter

def find_renames(old: dict, new: dict) -> list:

    resulting = diff_snapshots(old, new) # path -> digest
    # old - path -> digest dict
    # new - path -> digest dict
    removed = resulting["removed"] # list
    added = resulting["added"] # list

    res = []
    count_removed = Counter(old[key] for key in removed)
    count_added = Counter(new[key] for key in added)

    # two loops
    for prev in old:
        for after in new:
            if prev in removed and after in added and old[prev] == new[after] and count_removed[old[prev]] == 1 and count_added[new[after]] == 1: # digests are the same
                res.append((prev, after))

    return sorted(res)
# took quite long... 30+ minutes


# ---- your tests ----

# path relative to root -> sha256
# only regular files?


with tempfile.TemporaryDirectory() as tmp_dir:
    docs = tmp_dir + "/docs"
    hollow = tmp_dir + "/hollow"
    os.makedirs(docs, exist_ok = True)
    os.makedirs(hollow, exist_ok = True)
    open(docs + "/b.txt", "w").write("hi")
    open(tmp_dir + "/a.txt", "w").write("hi")

#     print(os.walk(tmp_dir))
    res = snapshot(tmp_dir)
    print(res)
    open(docs + "/b.txt", "w").write("hihihi")
    os.remove(tmp_dir + "/a.txt")
    open(docs + "/new.txt", "w").write("hi")
    new = snapshot(tmp_dir)
    print(diff_snapshots(res, new))

    open(tmp_dir + "/c.txt", "w").write("hi123")
    new2 = snapshot(tmp_dir)

    print("---")
    print("res", res)
    print("after", new2)
    print("renames", find_renames(res, new2))
