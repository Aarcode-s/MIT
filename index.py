"""
index.py : the index (staging area) and the `add` command

The index lists what will go into the next commit.

    working folder  --add-->  index  --commit-->  history

On disk (.mit/index), one line per file:
    100644 ce013625030ba8dba906f756967f9e9ca394464a src/hello.txt
    mode   SHA-1 of the blob                        path from project root

In memory, a dictionary (key = path, value = (mode, sha1)):
    {"src/hello.txt": ("100644", "ce0136...")}

The path is the key because each path has one current content, while two
different files may share the same hash.

Modes in Git: 100644 normal file, 100755 executable, 120000 symlink.
We only write 100644 for now.

Only FILES are stored, never folders. Folders exist just as part of a path,
so an empty folder cannot be tracked.
"""

import fnmatch
from pathlib import Path

from objects import ObjectStore
from repository import MITError

# folders (or files) that must never be staged
IGNORED = {".mit", ".git", "__pycache__" , "venv" , ".venv" , ".vscode" , ".mitignore"}


def load_ignore_patterns(repo_root: Path) -> list[str]:
    """Read ignore patterns from .mitignore if it exists."""
    ignore_file = repo_root / ".mitignore"
    if not ignore_file.is_file():
        return []
    patterns = []
    for line in ignore_file.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if line and not line.startswith("#"):
            patterns.append(line)
    return patterns


def is_ignored_path(relative: Path, patterns: list[str] | None = None) -> bool:
    """Return True if relative path matches built-in ignores or .mitignore."""
    if IGNORED & set(relative.parts):
        return True
    if not patterns:
        return False
    posix_path = relative.as_posix()
    for pattern in patterns:
        if pattern.endswith("/"):
            dir_name = pattern.rstrip("/")
            if dir_name in relative.parts[:-1]:
                return True
        elif fnmatch.fnmatch(relative.name, pattern) or fnmatch.fnmatch(posix_path, pattern):
            return True
    return False


def read_index(mit_dir: Path) -> dict:
    """File on disk -> dictionary."""
    entries = {}
    index_file = mit_dir / "index"
    if index_file.exists():
        for line in index_file.read_text(encoding="utf-8").splitlines():
            # split at most 2 times, so spaces inside a file name survive
            mode, sha1, path = line.split(" ", 2)
            entries[path] = (mode, sha1)
    return entries


def write_index(mit_dir: Path, entries: dict):
    """Dictionary -> file on disk (sorted by path, so output is predictable)."""
    lines = [f"{mode} {sha1} {path}\n"
             for path, (mode, sha1) in sorted(entries.items())]
    # this rewrites the whole file each time
    (mit_dir / "index").write_text("".join(lines), encoding="utf-8")


def add(repo_root: Path, paths: list):
    """Save files as blobs and record them in the index.

    Note: files you delete are NOT yet removed from the index.
    """
    mit_dir = repo_root / ".mit"
    store = ObjectStore(mit_dir)
    entries = read_index(mit_dir)          # start from what is already staged
    ignore_patterns = load_ignore_patterns(repo_root)

    for raw in paths:                      # raw = what the user typed
        target = Path(raw).resolve()       # full path
        if not target.exists() or not target.is_relative_to(repo_root):
            raise MITError(f"Invalid path: {raw}")

        # a file: just itself. A folder: everything inside, at every depth
        files = [target] if target.is_file() else target.rglob("*")

        for file in files:
            relative = file.relative_to(repo_root)   # e.g. src/a.py
            if not file.is_file() or is_ignored_path(relative, ignore_patterns):
                continue                             # skip this one

            # read the content and save it as a blob
            sha1 = store.hash_object(file.read_bytes(), "blob", write=True)
            # add a new entry, or replace the old hash for this path.
            # as_posix() uses "/" even on Windows
            entries[relative.as_posix()] = ("100644", sha1)

    # save once, after all paths are processed
    write_index(mit_dir, entries)