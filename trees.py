"""
tree.py : write-tree (turn the index into tree objects)

PROBLEM
The index is a FLAT list of paths:
    100644 aaa... main.py
    100644 bbb... src/utils.py
    100644 ccc... src/lib/math.py

But a commit needs the folder STRUCTURE. A tree object stores ONE folder:
its files (blobs) and its sub-folders (other trees).

    root tree
    |-- blob  main.py
    `-- tree  src
        |-- blob  utils.py
        `-- tree  lib
            `-- blob  math.py

TREE FORMAT (the content of a tree object, repeated for every entry):

    <mode> <name>\\0<20 raw bytes of the hash>

    example entry for main.py:
    b"100644 main.py\\0" + bytes.fromhex("aaa...")

  mode : 100644 file, 100755 executable, 40000 folder (NO leading zero)
  hash : 20 RAW bytes, not the 40 hex characters
  The object is then saved with type "tree": "tree <size>\\0<entries>"

WHY BOTTOM-UP
A folder's entry needs the hash of its children. So we must save the
innermost folder first (lib), then src, then the root.
That is exactly what recursion does.

Because the hash depends only on the content, two folders with identical
files always give the same tree hash. Git relies on this everywhere.
"""

from objects import ObjectStore


def build_nested(entries: dict) -> dict:
    """Flat index -> nested dictionaries.

    entries = {
        "main.py":          ("100644", "aaa"),
        "src/utils.py":     ("100644", "bbb"),
        "src/lib/math.py":  ("100644", "ccc"),
    }
    becomes
        {
          "main.py": ("100644", "aaa"),                  # file  -> tuple
          "src": {                                       # folder -> dict
              "utils.py": ("100644", "bbb"),
              "lib": {"math.py": ("100644", "ccc")},
          },
        }
    """
    root = {}
    for path, (mode, sha1) in entries.items():
        parts = path.split("/")            # "src/lib/math.py" -> ["src", "lib", "math.py"]
        node = root
        for folder in parts[:-1]:          # every part except the file name
            # go into the folder, creating it if this is the first file in it
            node = node.setdefault(folder, {})
        node[parts[-1]] = (mode, sha1)     # put the file inside its folder
    return root


def write_node(store: ObjectStore, node: dict) -> str:
    """Save ONE folder as a tree object and return its hash.
    Sub-folders are saved first (recursion).

    Example: node = {"utils.py": ("100644", "bbb"), "lib": {...}}
    1. "lib" is a dict -> write_node(lib) first -> returns hash "lll"
    2. build entries:  100644 utils.py\\0<bbb>   and   40000 lib\\0<lll>
    3. save them as a tree object -> returns this folder's hash
    """
    items = []   # (sort key, mode, name, hash)

    for name, value in node.items():
        if isinstance(value, dict):
            # a folder: save it first, we need its hash for our entry
            sha1 = write_node(store, value)
            # Git sorts a folder as if its name ended with "/"
            items.append((name + "/", "40000", name, sha1))
        else:
            mode, sha1 = value
            items.append((name, mode, name, sha1))

    # Sort by raw bytes. Order matters: a different order = a different hash.
    # Example: file "a.txt" vs folder "a": sorted as "a.txt" and "a/".
    # "." comes before "/", so a.txt goes first, even though "a" is shorter.
    items.sort(key=lambda item: item[0].encode())

    data = b"".join(
        f"{mode} {name}".encode()       # b"100644 main.py"
        + b"\0"                          # separator
        + bytes.fromhex(sha1)            # 40 hex chars -> 20 raw bytes
        for _, mode, name, sha1 in items
    )
    return store.hash_object(data, "tree", write=True)


def write_tree(store: ObjectStore, entries: dict) -> str:
    """Whole index -> root tree hash.
    An empty index gives the well known empty tree hash 4b825dc6...
    """
    return write_node(store, build_nested(entries))


def parse_tree(content: bytes) -> list:
    """Read a tree object's content back into [(mode, name, hash), ...].

    content = b"100644 main.py\\0<20 bytes>40000 src\\0<20 bytes>"
    We cannot split on spaces or newlines, because the 20 hash bytes can
    contain ANY byte value. So we walk through the bytes with a position.
    """
    entries = []
    pos = 0
    while pos < len(content):
        nul = content.index(b"\0", pos)                # end of "<mode> <name>"
        mode, name = content[pos:nul].split(b" ", 1)   # split once only
        sha1 = content[nul + 1: nul + 21].hex()        # next 20 bytes -> hex
        entries.append((mode.decode(), name.decode(), sha1))
        pos = nul + 21                                 # jump to the next entry
    return entries