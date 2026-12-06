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

    print(parts)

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
    raise NotImplementedError


# ---- your tests: plain test_* functions, plain assert ----


# if __name__ == "__main__":
#     for name, fn in list(globals().items()):
#         if name.startswith("test_") and callable(fn):
#             fn()
#             print("ok  ", name)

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
    print(type(sub_dir))
    os.makedirs(sub_dir, exist_ok=True)

    # 2. Create files inside the root and nested directories
    root_file = os.path.join(tmp_dir, "root_test.txt")
    nested_file = os.path.join(sub_dir, "nested_test.txt")

    with open(root_file, "w") as f:
        f.write("root content")

    with open(nested_file, "w") as f:
        f.write("nested content")

    # 3. Verify your test structure
    assert os.path.exists(root_file)
    assert os.path.exists(nested_file)

    print(f"Created temp tree at: {tmp_dir}")
    print_directory(str(tmp_dir))

    print('--')
    x = build(tmp_dir)
    print(x)

    print ('---')
    print(get_hash(x, "subdir_a/subdir_b/nested_test.txt"))
    print(get_hash(x, "subdir_a/subdir_b"))
    print(get_hash(x, "subdir_a"))
    print(get_hash(x, "hi"))
