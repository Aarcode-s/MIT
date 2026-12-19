
"""
status.py : show the status of the repository

Compare:

    HEAD  <---->  INDEX  <---->  WORKING DIRECTORY

HEAD vs INDEX:
    Staged changes.

INDEX vs WORKING DIRECTORY:
    Unstaged changes and untracked files.
"""

from pathlib import Path

from commit import get_parent_commit
from index import is_ignored_path, load_ignore_patterns, read_index
from objects import ObjectStore
from repository import MITError
from trees import parse_tree


def get_head_tree(store: ObjectStore, mit_dir: Path):
    """
    Get the root tree hash from the latest commit.

    Return None if there is no commit yet.
    """

    # Get the latest commit hash from the current branch.
    commit_hash = get_parent_commit(mit_dir)

    if commit_hash is None:
        return None

    # Read the commit object.
    obj_type, content = store.read_object(commit_hash)

    if obj_type != "commit":
        raise MITError("HEAD does not point to a commit object")

    # Find the tree hash inside the commit content.
    for line in content.decode("utf-8").splitlines():

        if line.startswith("tree "):
            return line[5:]

    raise MITError("Commit object does not contain a tree")


def flatten_tree(
    store: ObjectStore,
    tree_hash: str,
    prefix: str = ""
) -> dict:
    """
    Convert nested tree objects into a flat dictionary.
    """

    files = {}

    obj_type, content = store.read_object(tree_hash)

    if obj_type != "tree":
        raise MITError(f"Expected tree object, got {obj_type}")

    for mode, name, sha1 in parse_tree(content):

        if prefix:
            path = f"{prefix}/{name}"
        else:
            path = name

        if mode == "40000":

            child_files = flatten_tree(
                store,
                sha1,
                path
            )

            files.update(child_files)

        else:
            files[path] = (mode, sha1)

    return files


def get_head_files(store: ObjectStore, mit_dir: Path) -> dict:
    """
    Get all files from the latest commit.
    """

    head_tree = get_head_tree(store, mit_dir)

    if head_tree is None:
        return {}

    return flatten_tree(store, head_tree)


def get_working_files(
    store: ObjectStore,
    mit_dir: Path,
    tracked_paths: set
) -> dict:
    """
    Calculate hashes of files in the working directory.

    Do not write new blob objects.
    Skip ignored untracked files.
    """

    root = mit_dir.parent
    ignore_patterns = load_ignore_patterns(root)

    working_files = {}

    for path in root.rglob("*"):

        if not path.is_file():
            continue

        relative_path = path.relative_to(root)
        relative_path_str = relative_path.as_posix()

        # Check whether the path matches built-in ignores or .mitignore.
        is_ignored = is_ignored_path(relative_path, ignore_patterns)

        # Keep already tracked files, even inside ignored folders.
        if is_ignored and relative_path_str not in tracked_paths:
            continue

        content = path.read_bytes()

        sha1 = store.hash_object(
            content,
            "blob",
            write=False
        )

        working_files[relative_path_str] = (
            "100644",
            sha1
        )

    return working_files


def get_status(store: ObjectStore, mit_dir: Path) -> dict:
    """
    Compare HEAD, INDEX and WORKING DIRECTORY.
    """

    # Files in the latest commit.
    head_files = get_head_files(store, mit_dir)

    # Files in the staging area.
    index_files = read_index(mit_dir)

    # Files tracked by either HEAD or INDEX.
    tracked_paths = set(head_files) | set(index_files)

    # Files currently present in the working directory.
    working_files = get_working_files(
        store,
        mit_dir,
        tracked_paths
    )

    staged = {}
    unstaged = {}
    untracked = []

    # -----------------------------------------
    # HEAD vs INDEX
    # -----------------------------------------

    all_head_index_paths = set(head_files) | set(index_files)

    for path in sorted(all_head_index_paths):

        head_entry = head_files.get(path)
        index_entry = index_files.get(path)

        if head_entry is None:
            staged[path] = "new file"

        elif index_entry is None:
            staged[path] = "deleted"

        elif head_entry != index_entry:
            staged[path] = "modified"

    # -----------------------------------------
    # INDEX vs WORKING DIRECTORY
    # -----------------------------------------

    all_index_working_paths = set(index_files) | set(working_files)

    for path in sorted(all_index_working_paths):

        index_entry = index_files.get(path)
        working_entry = working_files.get(path)

        if index_entry is None:
            untracked.append(path)

        elif working_entry is None:
            unstaged[path] = "deleted"

        elif index_entry != working_entry:
            unstaged[path] = "modified"

    return {
        "staged": staged,
        "unstaged": unstaged,
        "untracked": untracked
    }


def get_current_branch(mit_dir: Path) -> str:
    """Return the active branch name from HEAD."""
    head = (mit_dir / "HEAD").read_text(encoding="utf-8").strip()
    if head.startswith("ref: refs/heads/"):
        return head[len("ref: refs/heads/"):]
    if head.startswith("ref: "):
        return head[5:]
    raise MITError("Detached HEAD is not supported yet")


def show_status(store: ObjectStore, mit_dir: Path):

    status = get_status(store, mit_dir)
    branch = get_current_branch(mit_dir)

    print(f"On branch {branch}")
    print()

    print("Changes to be committed:")

    if status["staged"]:
        for path, change in status["staged"].items():
            print(f"    {change}: {path}")
    else:
        print("    (no changes staged for commit)")

    print()

    print("Changes not staged for commit:")

    if status["unstaged"]:
        for path, change in status["unstaged"].items():
            print(f"    {change}: {path}")
    else:
        print("    (no changes)")

    print()

    print("Untracked files:")

    if status["untracked"]:
        for path in status["untracked"]:
            print(f"    {path}")
    else:
        print("    (no untracked files)")
