"""
objects.py : the object store (saving and reading content)

Every object has this format:

    <type> <size>\\0<content>          e.g.  blob 6\\0hello\\n

  type    : blob (file content), tree (folder), commit (snapshot + message)
  size    : number of bytes in the content
  \\0      : a zero byte that separates header from content

The SHA-1 of those bytes is the object's name. Same content gives the same
hash, so identical files are stored only once.

The object is zlib-compressed and saved as
    .mit/objects/<first 2 hash characters>/<remaining 38>
Splitting by 2 characters avoids one folder holding a huge number of files.

A blob does NOT store the file name. Names live in the index.
"""

import hashlib  # SHA-1
import zlib  # compression
from pathlib import Path

from repository import MITError


class ObjectStore:
    def __init__(self, mit_dir: Path):
        self.objects_dir = mit_dir / "objects"

    def hash_object(self, data: bytes, obj_type: str = "blob", write: bool = False) -> str:
        """Return the SHA-1 of the object. Save it too if write is True."""
        # header + content; encode() turns the header text into bytes
        full_data = f"{obj_type} {len(data)}\0".encode() + data
        # hexdigest() gives 40 hex characters (20 bytes of hash)
        sha1 = hashlib.sha1(full_data).hexdigest()
        if write:
            self.write_object(sha1, full_data)
        return sha1

    def write_object(self, sha1: str, data: bytes):
        # sha1[:2] = first two characters, sha1[2:] = the rest
        object_file = self.objects_dir / sha1[:2] / sha1[2:]
        # exist_ok=True: no error if the folder is already there
        object_file.parent.mkdir(parents=True, exist_ok=True)
        # if the file exists, it already holds this exact content
        if not object_file.exists():
            object_file.write_bytes(zlib.compress(data))

    def read_object(self, sha1: str) -> tuple[str, bytes]:
        """Return (type, content) of a saved object. Needs the full hash."""
        object_file = self.objects_dir / sha1[:2] / sha1[2:]
        if not object_file.is_file():
            raise MITError(f"Object {sha1} does not exist.")
        try:
            full_data = zlib.decompress(object_file.read_bytes())
            # split only once (the 1): the content may contain zero bytes too
            header, content = full_data.split(b"\0", 1)
            obj_type, size = header.split(b" ", 1)
            # integrity check: the length must match the header
            if len(content) != int(size):
                raise MITError("Object size mismatch.")
            return obj_type.decode(), content
        except (zlib.error, ValueError) as error:
            # bad compression or bad header
            raise MITError("Corrupted object.") from error