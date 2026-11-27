"""Inventory a layer's net changes, including untracked files, using Git's NUL format."""
import argparse
import json
import os
import subprocess
from pathlib import Path


def git(repo, *args):
    return subprocess.check_output(["git", "-C", repo, *args])


def inventory(repo, base):
    root = Path(repo).resolve()
    commit = git(root, "rev-parse", "--verify", "--end-of-options", base + "^{commit}").strip().decode()
    changes = []
    fields = iter(git(root, "diff", "--relative", "--name-status", "-z", "-M", commit, "--", ".").split(b"\0"))
    for status in fields:
        if not status:
            break
        entry = {"status": status.decode(), "path": os.fsdecode(next(fields))}
        if status.startswith((b"R", b"C")):
            entry["previous_path"] = entry["path"]
            entry["path"] = os.fsdecode(next(fields))
        changes.append(entry)
    for path in git(root, "ls-files", "--others", "--exclude-standard", "-z", "--", ".").split(b"\0"):
        if path:
            changes.append({"status": "?", "path": os.fsdecode(path)})
    return {"base": commit, "changes": changes}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repo", default=".")
    parser.add_argument("--base", default="HEAD")
    args = parser.parse_args()
    print(json.dumps(inventory(args.repo, args.base), indent=2))
