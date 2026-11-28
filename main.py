"""Copy entry.png into the output directory for the news-image harness."""

import hashlib
import os
import shutil
import sys


def sha256_of(path):
    digest = hashlib.sha256()
    with open(path, "rb") as handle:
        for chunk in iter(lambda: handle.read(65536), b""):
            digest.update(chunk)
    return digest.hexdigest()


def main():
    here = os.path.dirname(os.path.abspath(__file__))
    source = os.path.join(here, "entry.png")
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    target = os.path.join(out_dir, "entry.png")
    if not os.path.isfile(source):
        print("entry.png is missing next to main.py", file=sys.stderr)
        return 1
    before = sha256_of(source)
    os.makedirs(out_dir, exist_ok=True)
    shutil.copyfile(source, target)
    after = sha256_of(target)
    if before != after:
        print("copy mismatch: source and target hashes differ", file=sys.stderr)
        return 1
    size = os.path.getsize(target)
    if size == 0 or size != os.path.getsize(source):
        print("copied entry.png is empty or the wrong size", file=sys.stderr)
        return 1
    print(f"entry.png copied: {size} bytes, sha256 {after}")
    return 0

if __name__ == "__main__":
    sys.exit(main())
