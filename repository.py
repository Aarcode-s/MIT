"""
repository.py : creating a MIT repository (the `init` command)

A repository is just a hidden folder, .mit, inside your project:

    .mit/
    |-- objects/      every saved object (blobs now, trees and commits later)
    |-- refs/
    |   |-- heads/    branches
    |   |-- tags/     tags
    |-- HEAD          which branch you are on
    |-- config        repository settings
    |-- index         the staging area
"""

from pathlib import Path


class MITError(Exception):
    """Our own error type, so expected problems (bad path, no repo) can be
    caught and shown as a short message instead of a traceback."""


class Repository:
    def __init__(self, path="."):
        # resolve() turns a relative path like "." into a full (absolute) path
        self.path = Path(path).resolve()
        # "/" joins paths. We use .mit, not .git, to avoid clashing with real Git
        self.mit_dir = self.path / ".mit"

    def create(self):
        if not self.path.is_dir():
            raise MITError(f"Directory does not exist: {self.path}")
        if self.mit_dir.exists():
            # never overwrite an existing repository, its history would be at risk
            raise MITError(f"Repository already exists at {self.mit_dir}")

        # parents=True also creates any missing folders above (.mit, refs)
        (self.mit_dir / "objects").mkdir(parents=True)
        (self.mit_dir / "refs" / "heads").mkdir(parents=True)
        (self.mit_dir / "refs" / "tags").mkdir(parents=True)

        # HEAD points to the current branch. The branch file itself
        # (refs/heads/master) appears only after the first commit.
        (self.mit_dir / "HEAD").write_text("ref: refs/heads/master\n", encoding="utf-8")

        # same layout as Git's config file; our code does not read it yet
        (self.mit_dir / "config").write_text(
            "[core]\n\trepositoryformatversion = 0\n\tbare = false\n",
            encoding="utf-8",
        )

        # empty index: nothing is staged yet
        (self.mit_dir / "index").write_bytes(b"")

        return self.mit_dir