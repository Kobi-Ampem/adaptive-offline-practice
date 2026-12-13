"""The ASSISTments 2009 to 2010 skill-builder data: download, hash check and loading.

The data is not redistributed here. `python -m oap.data fetch` downloads the original release
from the copy the pyBKT authors publish and checks it against the hash recorded below, so every
result in this repo is computed from the same bytes.
"""

import argparse
import hashlib
import sys
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
DATA_DIR = ROOT / "data"
RAW = DATA_DIR / "assistments_2009_skill_builder.csv"
URL = "https://raw.githubusercontent.com/CAHLR/pyBKT-examples/master/data/as.csv"
SHA256 = "f22e3fb7872c1784ce93b0f9ebabbe0cbcac4f896fd8b4a11667b9715d77dbdc"


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for block in iter(lambda: f.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()


def check(path: Path, expected: str = SHA256) -> None:
    got = sha256(path)
    if got != expected:
        raise ValueError(f"{path} has SHA-256 {got}, expected {expected}: not the release this repo uses")


def fetch(path: Path = RAW, url: str = URL) -> Path:
    """Download the raw file if it is missing, then check its hash either way."""
    if not path.exists():
        path.parent.mkdir(parents=True, exist_ok=True)
        tmp = path.with_suffix(".part")
        urllib.request.urlretrieve(url, tmp)
        tmp.rename(path)
    check(path)
    return path


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("command", choices=["fetch"])
    parser.parse_args(argv)
    print(f"ok: {fetch()}")


if __name__ == "__main__":
    sys.exit(main())
