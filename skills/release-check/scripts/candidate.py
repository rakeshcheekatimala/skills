#!/usr/bin/env python3
"""Print an ID for a Git checkout, or compare it with a previously recorded ID."""
import argparse
import hashlib
import os
from pathlib import Path
import stat
import subprocess
import sys


def git(repo, *args, allow_missing=False):
    result = subprocess.run(["git", "-C", repo, *args], capture_output=True)
    if result.returncode and not (allow_missing and result.returncode == 1):
        raise ValueError(f"git {args[0]} failed")
    return result.stdout


def candidate(repo):
    root = Path(os.fsdecode(git(repo, "rev-parse", "--show-toplevel").removesuffix(b"\n")))
    head = git(root, "rev-parse", "--verify", "--quiet", "HEAD", allow_missing=True)
    index = git(root, "ls-files", "--stage", "-z")
    paths = set(git(root, "ls-files", "--cached", "--others", "--exclude-standard", "-z").split(b"\0"))
    if any(entry.startswith(b"160000 ") for entry in index.split(b"\0")) or any(
        name.endswith(b"/") for name in paths
    ):
        raise ValueError("use an artifact ID or a project snapshot for repositories with submodules or nested checkouts")

    digest = hashlib.sha256()

    def record(data):
        digest.update(len(data).to_bytes(8, "big"))
        digest.update(data)

    record(head)
    record(index)
    for name in sorted(paths - {b""}):
        path = root / os.fsdecode(name)
        record(name)
        # A tracked directory may have been replaced by a symlink in the worktree.
        # Never read through that symlink when collecting its former children.
        if any(parent.is_symlink() for parent in path.parents if parent != root and root in parent.parents):
            record(b"missing")
            continue
        try:
            mode = path.lstat().st_mode
        except (FileNotFoundError, NotADirectoryError):
            record(b"missing")
        else:
            if stat.S_ISLNK(mode):
                record(b"symlink")
                record(os.fsencode(os.readlink(path)))
            elif stat.S_ISREG(mode):
                record(b"executable" if mode & stat.S_IXUSR else b"file")
                content = hashlib.sha256()
                with path.open("rb") as source:
                    for chunk in iter(lambda: source.read(1024 * 1024), b""):
                        content.update(chunk)
                record(content.digest())
            elif stat.S_ISDIR(mode):
                record(b"directory")
            else:
                raise ValueError("unsupported file type in checkout")
    return f"git-sha256:{digest.hexdigest()}"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("repo", nargs="?", type=Path, default=Path("."))
    parser.add_argument("--expect", help="Candidate ID recorded before verification")
    args = parser.parse_args()
    try:
        actual = candidate(args.repo)
    except (OSError, ValueError) as error:
        print(f"BLOCKED | {error}", file=sys.stderr)
        return 2
    if args.expect is not None and actual != args.expect:
        print(f"BLOCKED | candidate changed | current {actual}", file=sys.stderr)
        return 2
    print(actual)
    return 0


if __name__ == "__main__":
    sys.exit(main())
