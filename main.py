"""
main.py : the command line program

Run every command from the project root (the folder that contains .mit):

    python main.py init
    python main.py add .
    python main.py ls-files
    python main.py hash-object -w <file>
    python main.py cat-file -p <hash>     (content)
    python main.py cat-file -t <hash>     (type)
    python main.py write-tree             (index -> trees, prints root hash)
    python main.py ls-tree <tree-hash>    (list one folder of a tree)

If main.py lives elsewhere, use its full path.
"""

import argparse  # reads command line arguments
import sys
from pathlib import Path

from commit import commit_changes
from index import add, read_index
from log import show_log
from objects import ObjectStore
from repository import MITError, Repository
from status import show_status
from trees import parse_tree, write_tree


def get_mit_dir() -> Path:
    """Return .mit in the current folder, or stop with a clear message."""
    mit_dir = Path.cwd() / ".mit"          # cwd = current working directory
    if not mit_dir.is_dir():
        raise MITError("Not a MIT repository. Run this from the project root.")
    return mit_dir


# ---- one function per command ----

def cmd_init(args):
    mit_dir = Repository(args.path).create()
    print(f"Initialized empty MIT repository in {mit_dir}")


def cmd_hash_object(args):
    store = ObjectStore(get_mit_dir())
    data = Path(args.file).read_bytes()    # bytes, so any file type works
    print(store.hash_object(data, write=args.write))


def cmd_cat_file(args):
    obj_type, content = ObjectStore(get_mit_dir()).read_object(args.object)
    if args.pretty:
        sys.stdout.buffer.write(content)   # write raw bytes unchanged
    else:
        print(obj_type)                    # -t was given


def cmd_add(args):
    get_mit_dir()                          # only checks we are in a repo
    add(Path.cwd().resolve(), args.paths)


def cmd_ls_files(args):
    for path, (mode, sha1) in read_index(get_mit_dir()).items():
        print(mode, sha1, path)


def cmd_write_tree(args):
    mit_dir = get_mit_dir()
    # index -> nested folders -> tree objects; prints the ROOT tree hash
    print(write_tree(ObjectStore(mit_dir), read_index(mit_dir)))


def cmd_ls_tree(args):
    obj_type, content = ObjectStore(get_mit_dir()).read_object(args.tree)
    if obj_type != "tree":
        raise MITError(f"{args.tree} is a {obj_type}, not a tree.")
    for mode, name, sha1 in parse_tree(content):
        kind = "tree" if mode == "40000" else "blob"
        # same look as git: 100644 blob <hash>    main.py
        print(f"{mode.zfill(6)} {kind} {sha1}\t{name}")

def cmd_commit(args):
    # get mit dir path

    mit_dir = get_mit_dir()

    # create object store
    store = ObjectStore(mit_dir)

    # create commit object and update branch reference

    commit_hash = commit_changes(
        mit_dir=mit_dir,
        store=store,
        author=args.author,
        message=args.message
    )

    # Display the new commit hash
    print(f"[{commit_hash}] {args.message}")

# --------------------------------------------------
# LOG COMMAND HANDLER
# --------------------------------------------------

def cmd_log(args):

    # Get the .mit directory
    mit_dir = get_mit_dir()

    # Create object storage
    store = ObjectStore(mit_dir)

    # Display commit history
    show_log(store, mit_dir)

def cmd_status(args):
    mit_dir = get_mit_dir()
    store = ObjectStore(mit_dir)
    show_status(store, mit_dir)




def main():
    parser = argparse.ArgumentParser(prog="mit", description="A Git-like version control system")
    subparsers = parser.add_subparsers(dest="command")

    # set_defaults(func=...) remembers which function runs for each command
    p = subparsers.add_parser("init", help="Initialize a repository")
    p.add_argument("path", nargs="?", default=".")      # "?" = optional
    p.set_defaults(func=cmd_init)

    p = subparsers.add_parser("hash-object", help="Compute object hash")
    p.add_argument("-w", "--write", action="store_true")  # flag: True if given
    p.add_argument("file")
    p.set_defaults(func=cmd_hash_object)

    p = subparsers.add_parser("cat-file", help="Read object contents or type")
    group = p.add_mutually_exclusive_group(required=True)  # exactly one of -p, -t
    group.add_argument("-p", "--pretty", action="store_true")
    group.add_argument("-t", "--object-type", action="store_true")
    p.add_argument("object")
    p.set_defaults(func=cmd_cat_file)

    p = subparsers.add_parser("add", help="Stage files")
    p.add_argument("paths", nargs="+")                   # "+" = one or more
    p.set_defaults(func=cmd_add)

    p = subparsers.add_parser("ls-files", help="Show the index")
    p.set_defaults(func=cmd_ls_files)

    p = subparsers.add_parser("write-tree", help="Save the index as tree objects")
    p.set_defaults(func=cmd_write_tree)

    p = subparsers.add_parser("ls-tree", help="Show the entries of a tree")
    p.add_argument("tree")
    p.set_defaults(func=cmd_ls_tree)

    p = subparsers.add_parser("commit", help="Create a commit object")
    p.add_argument("-m", "--message", required=True)
    p.add_argument("-a", "--author", default="Anonymous <anonymous@example.com>")
    p.set_defaults(func=cmd_commit)

    # --------------------------------------------------
    # LOG COMMAND
    # --------------------------------------------------

    log_parser = subparsers.add_parser(
        "log",
        help="Show commit history"
    )

    # Connect log command to its handler
    log_parser.set_defaults(func=cmd_log)


    p = subparsers.add_parser("status", help = "Show the status of the repository")
    p.set_defaults(func=cmd_status)


    args = parser.parse_args()
    if not hasattr(args, "func"):          # no command typed
        parser.print_help()
        return

    # all errors are handled here, so the commands above stay short
    try:
        args.func(args)
    except (MITError, OSError) as error:
        print(f"Error: {error}")
        sys.exit(1)                        # non-zero exit code = failure


# run main() only when this file is executed, not when it is imported
if __name__ == "__main__":
    main()