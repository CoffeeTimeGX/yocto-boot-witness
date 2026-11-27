"""Print manifest-ready references for boot artifacts or evidence files."""
import argparse
import hashlib
import json
from pathlib import Path


def fingerprint(path, root):
    resolved = path.resolve(strict=True)
    digest = hashlib.sha256()
    with resolved.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    recorded = resolved.relative_to(root) if resolved.is_relative_to(root) else resolved
    return {"path": recorded.as_posix(), "sha256": digest.hexdigest()}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--run-dir", type=Path, required=True, help="directory of the campaign manifest")
    parser.add_argument("files", type=Path, nargs="+")
    args = parser.parse_args()
    try:
        refs = [fingerprint(path, args.run_dir.resolve(strict=True)) for path in args.files]
    except OSError as exc:
        parser.exit(2, f"{exc}\n")
    print(json.dumps(refs, indent=2))
