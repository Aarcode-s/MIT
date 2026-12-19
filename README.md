# MIT — A Git-like Version Control System

MIT is a lightweight, educational version control system implemented from scratch in pure Python. It mirrors Git's core internals—content-addressable SHA-1 object storage, zlib compression, a staging area (index), nested tree objects, commits, branch references, history traversal, and working-tree status comparison—using only the Python standard library.

---

## Motivation and Purpose

Version control tools like Git are essential to modern software development, yet their internals often feel like a black box. MIT was built to demystify how Git actually works under the hood by implementing its foundational building blocks cleanly and readably:

- How files become immutable, deduplicated **blob** objects
- How a flat staging **index** is converted bottom-up into nested **tree** objects
- How **commit** snapshots link together into a directed history chain via `parent` hashes
- How `HEAD` and branch references track the latest commit
- How `status` compares `HEAD`, the index, and the working directory

---

## Features

- **Repository initialization (`init`)** — Creates the `.mit/` directory layout (`objects/`, `refs/heads/`, `refs/tags/`, `HEAD`, `config`, `index`)
- **Content-addressable object store (`hash-object`, `cat-file`)** — Stores objects as zlib-compressed `<type> <size>\0<content>` payloads addressed by Git-compatible SHA-1 hashes
- **Staging area / Index (`add`, `ls-files`)** — Tracks staged file modes, SHA-1 blob hashes, and POSIX-style relative paths (handles filenames with spaces and binary files)
- **Ignore rules (`.mitignore`)** — Skips built-in metadata directories (`.mit`, `.git`, `__pycache__`, `venv`, `.venv`, `.vscode`, `.mitignore`) as well as simple patterns declared in `.mitignore`
- **Tree generation and inspection (`write-tree`, `ls-tree`)** — Recursively converts the flat index into sorted Git-format binary tree objects
- **Commit creation (`commit`)** — Writes commit objects with tree hash, optional parent hash, author/committer timestamps with timezone offset, and commit message, then advances the current branch reference
- **History traversal (`log`)** — Walks backward from `HEAD` along `parent` pointers, displaying commits newest-first
- **Repository status (`status`)** — Compares `HEAD` vs. index (staged changes) and index vs. working directory (unstaged modifications, deletions, and untracked files), displaying the active branch name from `HEAD`
- **Zero external dependencies** — Runs entirely on the Python standard library

---

## Architecture Overview

```mermaid
flowchart LR
    WD["Working Directory"] -->|"mit add"| IDX["Index (.mit/index)"]
    IDX -->|"mit write-tree"| TREE["Tree Objects (.mit/objects)"]
    WD -.->|"blob hashing"| BLOB["Blob Objects (.mit/objects)"]
    BLOB --> IDX
    TREE -->|"mit commit"| COMMIT["Commit Objects (.mit/objects)"]
    COMMIT -->|"parent hash"| COMMIT
    BRANCH["Branch Ref (refs/heads/master)"] -->|"points to latest"| COMMIT
    HEAD["HEAD"] -->|"symbolic ref"| BRANCH
```

### How the Core Concepts Connect

- **Blob Objects** store raw file contents (with no filename or path). Two identical files share the exact same SHA-1 hash and are stored only once.
- **Tree Objects** represent a single directory. Each entry stores `<mode> <name>\0<20-raw-hash-bytes>`, pointing either to a blob (`100644`) or a nested subtree (`40000`).
- **Commit Objects** record a snapshot by pointing to a root **tree** hash, an optional **parent** commit hash, author and committer metadata with Unix timestamp and timezone offset, and the commit message.
- **Branch References** (such as `.mit/refs/heads/master`) are plain text files containing the 40-character SHA-1 hash of the latest commit on that branch.
- **HEAD** (`.mit/HEAD`) contains a symbolic reference (`ref: refs/heads/master`) identifying the active branch. The branch file is created automatically when the first commit is made.

---

## Project Directory Structure

```text
MIT/
├── main.py            # CLI entry point (argparse) and command handlers
├── repository.py      # Repository creation (.mit/ layout) and MITError
├── objects.py         # SHA-1 hashing, zlib compression, object read/write
├── index.py           # Index read/write, .mitignore matching, `add` logic
├── trees.py           # Nested tree builder, binary writer, and parser
├── commit.py          # Commit object creation and branch ref updates
├── log.py             # Commit parsing and parent-chain history traversal
├── status.py          # HEAD / index / working directory comparison
├── init.py            # Empty placeholder file (unused)
├── .mitignore         # Default ignore patterns for tracked repositories
├── .gitignore         # Excludes .mit/, venv/, caches, etc. from Git
├── requirements.txt   # Documents zero external dependencies
├── screenshots/       # Genuine terminal demonstration screenshots
└── README.md          # Project documentation
```

---

## Installation

### Prerequisites

- **Python 3.10 or higher** (uses `str | None` union type syntax; verified on Python 3.12.10)
- No third-party packages are required

### Setup

```powershell
git clone https://github.com/<your-username>/MIT.git
cd MIT
python --version
```

No `pip install` step is needed because MIT depends solely on Python's standard library.

---

## Usage Instructions

Run every command from the root of the target repository (the folder containing `.mit/`). If `main.py` is in a different directory, invoke it using its full path (for example, `python C:\path\to\MIT\main.py <command>`).

---

## CLI Command Reference

| Command | Syntax | Description |
| :--- | :--- | :--- |
| `init` | `python main.py init [path]` | Initialize a new `.mit/` repository (defaults to `.`) |
| `hash-object` | `python main.py hash-object [-w\|--write] <file>` | Compute a file's blob SHA-1 hash; optionally save it with `-w` |
| `cat-file` | `python main.py cat-file (-p\|--pretty \| -t\|--object-type) <object>` | Print an object's raw content (`-p`) or type (`-t`) |
| `add` | `python main.py add <paths>...` | Hash file(s)/folder(s) as blobs and record them in the index |
| `ls-files` | `python main.py ls-files` | List all entries currently in `.mit/index` (`mode hash path`) |
| `write-tree` | `python main.py write-tree` | Convert the index into nested tree objects and print the root hash |
| `ls-tree` | `python main.py ls-tree <tree>` | List the direct entries of a tree object |
| `commit` | `python main.py commit -m "<message>" [-a "<author>"]` | Create a commit from the index and advance the active branch |
| `log` | `python main.py log` | Display commit history from the current branch tip backward |
| `status` | `python main.py status` | Show staged, unstaged, and untracked files on the current branch |

> **Notes:**
> - `commit` defaults `--author` to `Anonymous <anonymous@example.com>` when `-a` is omitted.
> - `cat-file` requires **exactly one** of `-p` or `-t`.
> - All expected errors (missing repository, invalid path, empty commit, missing/invalid object, detached `HEAD`) print `Error: <message>` and exit with status code `1`.

---

## Example Workflow

Run the following PowerShell commands inside a fresh project folder (assuming `$mit` points to `main.py`, or run directly inside your test directory):

```powershell
# 1. Initialize a new MIT repository
python main.py init

# 2. Stage all files (respecting built-in ignores and .mitignore)
python main.py add .

# 3. Inspect the staging area (index)
python main.py ls-files

# 4. Build tree objects from the index and print the root tree hash
python main.py write-tree

# 5. Inspect the contents of a tree object
python main.py ls-tree <tree-hash>

# 6. Create a commit
python main.py commit -m "Initial commit"

# 7. View commit history
python main.py log

# 8. Check repository status
python main.py status
```

To inspect low-level objects directly:

```powershell
# Compute blob hash and store it in .mit/objects/
python main.py hash-object -w README.md

# Check an object's type (blob, tree, or commit)
python main.py cat-file -t <object-hash>

# Print an object's raw content
python main.py cat-file -p <object-hash>
```

---

## How Internals Work

### Object Storage

Every object in MIT uses Git's exact storage framing:

```text
<type> <byte-length>\0<raw-content>
```

For example, a blob containing `hello\n` is serialized as:

```text
blob 6\0hello\n
```

MIT hashes those bytes with **SHA-1** to produce a 40-character hexadecimal ID, compresses them with **zlib**, and writes them to:

```text
.mit/objects/<first-2-chars>/<remaining-38-chars>
```

Because object IDs depend strictly on header + content, MIT produces the **same SHA-1 hashes as Git** for blobs, binary files (including NUL bytes), and empty/nested trees (for example, the empty tree hash is `4b825dc642cb6eb9a060e54bf8d69288fbee4904`).

### Blobs, Trees, and Commits

- **Blob**: Raw file bytes only; filenames live in the index and trees.
- **Tree**: Binary sequence of `<mode> <name>\0<20-byte-raw-sha1>` entries sorted in Git byte order (directories are sorted as `<name>/` so `a.txt` precedes `a/`). Written bottom-up recursively so each parent tree references the hashes of its children.
- **Commit**: Plain UTF-8 text containing:
  ```text
  tree <root-tree-hash>
  parent <previous-commit-hash>   # omitted for the initial commit
  author <name> <unix-timestamp> <tz-offset>
  committer <name> <unix-timestamp> <tz-offset>

  <commit message>
  ```

### Index (Staging Area)

`.mit/index` is a sorted plain-text manifest with one line per staged file:

```text
100644 3b18e512dba79e4c8300dd08aeb37f8e728b8dad hello.txt
```

Paths are stored with forward slashes (`/`) for cross-platform consistency, and `line.split(" ", 2)` preserves spaces inside filenames. Empty directories are not tracked because only files are recorded.

### How `status` Works

`status` performs a three-way comparison across `HEAD`, the index, and the working directory:

1. **Changes to be committed** (`HEAD` vs. `index`):
   - In index only → `new file`
   - In `HEAD` only → `deleted`
   - Hash/mode differs → `modified`
2. **Changes not staged for commit** (`index` vs. working directory):
   - In index only → `deleted`
   - Hash/mode differs → `modified`
3. **Untracked files**:
   - Present in working directory (and not ignored), absent from index

Working-directory hashing runs with `write=False`, so running `status` never writes new objects to `.mit/objects/`. Already-tracked files remain visible even if they happen to live inside an ignored path.

---

## Screenshots

All screenshots below were captured from genuine PowerShell command executions in an isolated temporary demonstration repository.

### Repository Initialization
![Init](screenshots/01-init.png)

### Staging Files
![Add](screenshots/02-add.png)

### Inspecting Staged Files (`ls-files`)
![ls-files](screenshots/03-ls-files.png)

### Writing Tree Objects (`write-tree`)
![write-tree](screenshots/04-write-tree.png)

### Inspecting a Tree (`ls-tree`)
![ls-tree](screenshots/05-ls-tree.png)

### Creating a Commit (`commit`)
![Commit](screenshots/06-commit.png)

### Commit History (`log`)
![Log](screenshots/07-log.png)

### Clean Repository Status (`status`)
![Clean Status](screenshots/08-clean-status.png)

### Modified and Untracked Files (`status`)
![Modified Status](screenshots/09-modified-status.png)

---

## Current Limitations

MIT intentionally focuses on core repository mechanics and does **not** currently implement:

- Branching and switching (`branch`, `checkout`, `switch`)
- Merging or conflict resolution (`merge`, `rebase`)
- Remote operations (`clone`, `fetch`, `pull`, `push`)
- Removing/unstaging files (`rm`, `reset`, `restore`) — deleted files are detected in `status`, but `add` does not remove them from the index
- File diffs (`diff`)
- Detached `HEAD` state (raises a clean error)
- Executable (`100755`) and symlink (`120000`) file modes (all files are staged as `100644`)
- Short/abbreviated SHA-1 object lookup (full 40-character hashes are required)
- Full `.gitignore` negation/anchoring syntax (`.mitignore` supports comments, directory rules ending with `/`, and `fnmatch` glob patterns)
- Reading repository settings from `.mit/config`
- Tags (`tag`)

---

## Future Improvements

- Add `rm` and `restore` / `reset` commands to unstage files and remove deleted entries from the index
- Implement `branch` and `checkout` (including working-tree updates)
- Add `diff` between working tree, index, and commits
- Support abbreviated SHA-1 hashes and recursive `ls-tree -r`
- Add support for `100755` executable mode and detached `HEAD`
- Implement automated unit tests using `pytest` or `unittest`

---

## Technology Stack

- **Language:** Python 3.12 (compatible with Python 3.10+)
- **Standard Library Modules:** `argparse`, `datetime`, `fnmatch`, `hashlib`, `pathlib`, `sys`, `zlib`
- **External Dependencies:** None
