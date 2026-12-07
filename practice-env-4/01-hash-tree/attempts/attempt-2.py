"""01 - Hash tree: build, look up, diff. See README.md."""
from dataclasses import dataclass, field



import os
import shutil
import tempfile
import hashlib

@dataclass
class Node:
    name: str
    is_dir: bool
    digest: str
    children: dict = field(default_factory=dict)   # name -> Node (directories only)


def build(path) -> Node:
    """Part 1. The tree for the directory at `path`, with a digest on every node."""
    
    # if entry is a file, create the new node and hash it

    if os.path.isfile(path):
        with open(path, "rb") as f: # open the file and read all raw bytes
            contents = f.read()
            digest = hashlib.sha256(contents).hexdigest()
            return Node(os.path.basename(path), False, digest, {})

    # entry is a directory, recurse over it's children
    to_hash = []
    current = Node(os.path.basename(path), True, "", {})
    for child_path in os.scandir(path):
        child_path_text = child_path.name # get the child path
        current.children[child_path_text] = build(os.path.join(path, child_path_text))
        to_hash.append((current.children[child_path_text].digest, current.children[child_path_text].is_dir, current.children[child_path_text].name))
    
    h = hashlib.sha256(str(sorted(to_hash)).encode('utf-8')) # hash all of the digests of the children
    digest = h.hexdigest()
    current.digest = digest
    return current

    
# 10 mins




def get_hash(tree: Node, path: str):
    """Part 2. The digest stored at `path` inside `tree`, or None."""
    parts = path.split("/")
    # split the parts, then loop
    print("parts in get hash", parts)
    for part in parts:
        if part == "": # empty part, for edge cases
            continue
        if part not in tree.children:
            return None # it's not inside the children, so it doesn't exist
        else:
            tree = tree.children[part]
    return tree.digest
# 10 mins

def diff(old: Node, new: Node, current_path = "") -> list:
    """Part 3. Sorted (path, kind) pairs; kind is "added", "removed" or "modified"."""
    # bunch of diff cases
    # check the digest first, cuz if the digest doesn't change, then nothing changed

    if old.digest == new.digest:
        return []
    
    res = []

    # grab all of the keys
    all_keys = set(old.children) | set(new.children)
    print("all keys", all_keys)

    # loop over all keys
    for child in all_keys:
        # see if both children exist
        a = old.children.get(child, None)
        b = new.children.get(child, None)

        # bunch of cases, a and b exist, and both are either files or folders?
        if a and b and a.is_dir == b.is_dir:
            # check if file or folder
            if a.digest != b.digest:
                if a.is_dir: # both directories
                    res += diff(a, b, os.path.join(current_path, child))
                else:
                    # both are files
                    res.append((os.path.join(current_path, child), "modified"))

        # a doesn't exist, or b doesn't exist, or one is a file, one is a folder
        else:
            if a:
                if a.is_dir:
                    for path in all_paths(a, os.path.join(current_path, a.name)):
                        res.append((path, "removed"))
                else: # a file that got removed
                    res.append((os.path.join(current_path, a.name), "removed"))
            
            if b:
                if b.is_dir:
                    for path in all_paths(b, os.path.join(current_path, b.name)):
                        res.append((path, "added"))
                else: # a file that got removed
                    res.append((os.path.join(current_path, b.name), "added"))
        
    return sorted(res)
                    
# return 
def all_paths(tree, path):
    res = [path]
    for child in tree.children:
        res += all_paths(tree.children[child], os.path.join(path, child))
    return res


def print_directory(node):
    print(node.name)
    for child in node.children:
        print_directory(node.children[child])

with tempfile.TemporaryDirectory() as tmp_dir:
    docs_path = tmp_dir + "/docs"
    empty_path = tmp_dir + "/empty"
    os.makedirs(docs_path, exist_ok= True)
    os.makedirs(empty_path, exist_ok = True)
    open(tmp_dir + "/docs/a.txt", "w").write("hi")
    
    for root, dirs, files in os.walk(tmp_dir):
        print("Current path:", root)
        print("Subdirectories:", dirs)
        print("Files:", files)

    ### part 1
    result = build(tmp_dir)
    print("children", result.children)
    print_directory(result)
    
    print("---")
    ### part 2
    part2 = get_hash(result, "/docs")
    print("part2", part2)
    print("actual", result.children["docs"].digest)
    print("tree", result)
    print((tmp_dir + "/docs/").split("/"))
    assert(part2 == result.children["docs"].digest)


    # testing out all_paths
    print(all_paths(result, tmp_dir))
    print ("----")

    # part 3
    open(tmp_dir + "/docs/a.txt", "w").write("hihihi")
    open(tmp_dir + "/empty/b.txt", "w").write("hihihi")
    shutil.rmtree(tmp_dir + "/docs/")
    result2 = build(tmp_dir)

    print(diff(result, result2))



