import hashlib, os, tempfile
from dataclasses import dataclass, field


@dataclass
class Node:
    name: str
    is_dir: bool
    digest: str
    children: dict = field(default_factory=dict)   # name -> Node (directories only)


def is_file(filepath):
    if os.path.isfile(filepath):
        return True
    return False



# PATH IS A STRING.
def build(path) -> Node:
    """part 1. the tree for the directory at `path`, with a digest on every node."""
    # step by step to do this
    # each node is a directory or file
    # hashlib.sha256(file)
    # each hash is defined by it's files or subdirectory folders


    current = Node(name="", is_dir = None, digest = "", children = {}) # create a new node

    # check if path is a file or directory
    if is_file(path) == True:
        with open(path, "rb") as f:
            file_digest = hashlib.sha256(f.read()).hexdigest()
        current.digest = file_digest
        current.name = os.path.basename(path)
        current.is_dir = False
        return current

    # directory
    current.is_dir = True

    # populate children
    for child_path in os.scandir(path):
        child_path_text = child_path.path
        new_node = build(child_path_text)
        current.children[child_path.name] = new_node

    # hash the result of the children, and the current path
    h = hashlib.sha256()

    # collect the full hash of children's digests
    to_hash = []
    for k, v in sorted(current.children.items()):
        to_hash.append((v.is_dir, k, v.digest))

    to_hash = str(to_hash) # string of children's hashes
    h.update(to_hash.encode('utf-8'))
    new_digest = h.hexdigest()

    # populate digest and name
    current.digest = new_digest
    current.name = os.path.basename(path)
    return current





# eg. tree is at root
# path -> docs/b.txt
# path -> docs
# path -> b.txt


# subdir_a/subdir_b/nested_test.txt

def get_hash(tree: Node, path: str):

    """part 2. the digest stored at `path` inside `tree`, or None."""
    # path is a root path so then get it's base path
    # how do we know that we need to end?
    #
    parts = path.split("/")

#     print(parts)

    if path == "":
        return tree.digest

    next_folder = parts[0]
    if next_folder in tree.children:
        new_path = ("/").join(parts[1:])
        return get_hash(tree.children[next_folder], new_path)
    else:
        return None



def diff(old: Node, new: Node) -> list:
    """part 3. sorted (path, kind) pairs; kind is \"added\", \"removed\" or \"modified\"."""
    # when a new file is added
    # when a file is removed
    # when a file is modified

    # some sort of bfs check algorithm
    # rmb. one node per file/folder

    # new entire folder is added
    # new entire folder is removed
    res = []

    # renaming a folder
    # docs1/ -> docs2/
    def dfs(old, new, current_path):

        # check digests
        if old.digest == new.digest:
            return # no changes have been made

        total = set(list(old.children.keys()) + list(new.children.keys()))

        # files removed or deleted
        if len(total) == 0:
            if not old.is_dir and not new.is_dir: # both are files, with changed dgests
                res.append((current_path, "modified"))
            elif not old.is_dir:
                # file contents have changed
                res.append((current_path,"removed"))
                return
            elif not new.is_dir: # safety check anyways. but we know it's a file
                # file contents have changed
                res.append((current_path, "added"))
                return

        # digest changed, and current node has children, so it cannot be a file, it's a dir

        for key in total:

            # in both
            if key in old.children and key in new.children: # in both
                child_path = key if current_path == "" else current_path + "/" + key
                if old.children[key].is_dir != new.children[key].is_dir:
                # one is a file, one is a folder: treat it as "old f removed" + "new f added".
                    # do what your removed branch does for old f, then what your added branch does for new f.
                    # old side: same as the removed branch
                    if old.children[key].is_dir:
                        res.append((child_path, "removed"))
                    dfs(old.children[key], Node(key, True, "", {}), child_path)
                    # new side: same as the added branch
                    if new.children[key].is_dir:
                        res.append((child_path, "added"))
                    dfs(Node(key, True, "", {}), new.children[key], child_path)
                else:
                    # same type: your existing recursive call
                    dfs(old.children[key], new.children[key], child_path) # continue search
                # traverse that dir, and see what else changed

            # file or folder is removed
            elif key in old.children and key not in new.children:
                child_path = key if current_path == "" else current_path + "/" + key
                if old.children[key].is_dir:
                    res.append((child_path, "removed"))
                dummy = Node(old.name, True, "", {}) # dummy node
                dfs(old.children[key], dummy, child_path)

            # file or folder is added
            elif key not in old.children and key in new.children:
                child_path = key if current_path == "" else current_path + "/" + key
                if new.children[key].is_dir:
                    res.append((child_path, "added"))
                dummy = Node(new.name, True, "", {}) # dummy node
                dfs(dummy, new.children[key], child_path)

    dfs(old, new, "")
    return sorted(res)


def print_directory(filepath):
    if os.path.isfile(filepath):
        print("file", filepath)
    else:
        print("dir", filepath)
        for new_path in os.scandir(filepath): # dir entry
            new_path = new_path.path
            print_directory(new_path)


with tempfile.TemporaryDirectory() as tmp_dir:

    # 1. Create nested directories
    sub_dir = os.path.join(tmp_dir, "subdir_a", "subdir_b") # string
    os.makedirs(sub_dir, exist_ok=True) # make the directory
    root_file = os.path.join(tmp_dir, "root_test.txt") # file at root
    nested_file = os.path.join(sub_dir, "nested_test.txt") # file at subdir_a/subdir_b/

    with open(root_file, "w") as f:
        f.write("root content")

    with open(nested_file, "w") as f:
        f.write("nested content")

    assert os.path.exists(root_file)
    assert os.path.exists(nested_file)

    print(f"Created temp tree at: {tmp_dir}")
    print_directory(str(tmp_dir))

    print('-')
    x = build(tmp_dir)

    print ('--')
#     print(get_hash(x, "subdir_a/subdir_b/nested_test.txt"))
#     print(get_hash(x, "subdir_a/subdir_b"))
#     print(get_hash(x, "subdir_a"))
#     print(get_hash(x, "hi"))

    # change files
    open(nested_file, "w").write("CHANGED") # change a file
    os.remove(root_file) # delete a file
    open(os.path.join(sub_dir, "new.txt"), "w").write("hi") # add a file
    new = build(tmp_dir)

    got = diff(x, new)
    print('---')
    print(got)
