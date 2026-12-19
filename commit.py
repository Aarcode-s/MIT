
from datetime import datetime
from pathlib import Path

from index import read_index
from objects import ObjectStore
from repository import MITError
from trees import write_tree

# --------------------------------------------------
# 1. CREATE COMMIT OBJECT
# --------------------------------------------------

def create_commit(
    store: ObjectStore,
    tree_hash: str,
    parent_hash: str | None,
    author: str,
    message: str
) -> str:

    # Get current date and time with local timezone
    now = datetime.now().astimezone()

    # Unix timestamp (seconds since January 1, 1970)
    timestamp = int(now.timestamp())

    # Timezone offset, for example +0530
    timezone = now.strftime("%z")

    # Every commit must point to a tree
    content = f"tree {tree_hash}\n"

    # Add parent only if a previous commit exists
    # First commit has no parent
    if parent_hash:
        content += f"parent {parent_hash}\n"

    # Add author, committer and commit message
    content += (
        f"author {author} {timestamp} {timezone}\n"
        f"committer {author} {timestamp} {timezone}\n"
        f"\n"
        f"{message.rstrip()}\n"
    )

    # Convert string into bytes and save as commit object
    commit_hash = store.hash_object(
        content.encode(),
        "commit",
        write=True
    )

    return commit_hash


# --------------------------------------------------
# 2. GET PREVIOUS COMMIT
# --------------------------------------------------

def get_parent_commit(mit_dir: Path) -> str | None:

    # Read HEAD file
    head = (mit_dir / "HEAD").read_text(encoding="utf-8").strip()

    # Check whether HEAD points to a branch
    if not head.startswith("ref: "):
        raise MITError("Detached HEAD is not supported yet")

    # Remove "ref: " to get branch reference path
    # Example: refs/heads/master
    ref_path = mit_dir / head[5:]

    # If branch file does not exist, this is the first commit
    if not ref_path.exists():
        return None

    # Read previous commit hash
    parent_hash = ref_path.read_text(encoding="utf-8").strip()

    # Return None if branch file is empty
    return parent_hash or None


# --------------------------------------------------
# 3. UPDATE CURRENT BRANCH
# --------------------------------------------------

def update_branch_ref(mit_dir: Path, commit_hash: str):

    # Read HEAD to find the current branch
    head = (mit_dir / "HEAD").read_text(encoding="utf-8").strip()

    # We currently support symbolic HEAD only
    if not head.startswith("ref: "):
        raise MITError("Detached HEAD is not supported yet")

    # Get the branch reference path
    ref_path = mit_dir / head[5:]

    # Make sure the branch directory exists
    ref_path.parent.mkdir(parents=True, exist_ok=True)

    # Update branch with the new commit hash
    ref_path.write_text(commit_hash + "\n", encoding="utf-8")


# --------------------------------------------------
# 4. COMPLETE COMMIT PROCESS
# --------------------------------------------------

def commit_changes(
    mit_dir: Path,
    store: ObjectStore,
    author: str,
    message: str
) -> str:

    # Step 1: Read staged files from index
    entries = read_index(mit_dir)

    # Do not create a commit if nothing is staged
    if not entries:
        raise MITError("Nothing to commit")

    # Step 2: Convert index entries into a tree object
    tree_hash = write_tree(store, entries)

    # Step 3: Find the previous commit
    parent_hash = get_parent_commit(mit_dir)

    # Step 4: Create and store the commit object
    commit_hash = create_commit(
        store,
        tree_hash,
        parent_hash,
        author,
        message
    )

    # Step 5: Update the current branch
    update_branch_ref(mit_dir, commit_hash)

    # Return the newly created commit hash
    return commit_hash
