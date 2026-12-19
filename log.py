
from objects import ObjectStore
from repository import MITError

# --------------------------------------------------
# 1. READ ONE COMMIT OBJECT
# --------------------------------------------------

def read_commit(store: ObjectStore, commit_hash: str) -> dict:

    # Read the object from .mit/objects
    obj_type, content = store.read_object(commit_hash)

    # Make sure the object is a commit
    if obj_type != "commit":
        raise MITError(f"{commit_hash} is not a commit object")

    # Convert bytes into string
    content = content.decode()

    # Separate headers and commit message
    headers, message = content.split("\n\n", 1)

    # Create a dictionary to store commit information
    commit = {
        "hash": commit_hash,
        "tree": None,
        "parent": None,
        "author": None,
        "committer": None,
        "message": message.strip()
    }

    # Read each header line
    for line in headers.splitlines():

        # Split only at the first space
        key, value = line.split(" ", 1)

        # Store recognized commit information
        if key in commit:
            commit[key] = value

    return commit


# --------------------------------------------------
# 2. GET LATEST COMMIT HASH
# --------------------------------------------------

def get_latest_commit(mit_dir) -> str | None:

    # Read HEAD file
    head = (mit_dir / "HEAD").read_text(encoding="utf-8").strip()

    # Check whether HEAD points to a branch
    if not head.startswith("ref: "):
        raise MITError("Detached HEAD is not supported yet")

    # Get branch reference path
    # Example: refs/heads/master
    ref_path = mit_dir / head[5:]

    # If branch file does not exist,
    # the repository has no commits yet
    if not ref_path.exists():
        return None

    # Read latest commit hash
    commit_hash = ref_path.read_text(encoding="utf-8").strip()

    return commit_hash or None


# --------------------------------------------------
# 3. GET COMPLETE COMMIT HISTORY
# --------------------------------------------------

def get_commit_history(store: ObjectStore, mit_dir) -> list:

    # Start with the latest commit
    current_hash = get_latest_commit(mit_dir)

    # Store all commits here
    history = []

    # Follow parent commits until there are no more
    while current_hash:

        # Read current commit object
        commit = read_commit(store, current_hash)

        # Add commit to history
        history.append(commit)

        # Move backwards to its parent
        current_hash = commit["parent"]

    return history


# --------------------------------------------------
# 4. DISPLAY COMMIT HISTORY
# --------------------------------------------------

def show_log(store: ObjectStore, mit_dir):

    # Get complete commit history
    history = get_commit_history(store, mit_dir)

    # If no commits exist
    if not history:
        print("No commits yet")
        return

    # Display newest commit first
    for commit in history:

        print(f"commit {commit['hash']}")

        print(f"Tree: {commit['tree']}")

        if commit["parent"]:
            print(f"Parent: {commit['parent']}")

        print(f"Author: {commit['author']}")

        print()

        print(f"    {commit['message']}")

        print()
