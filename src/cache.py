"""Building features takes most of the time, so keep them in data-raw until code or data change."""
import glob, hashlib, os, pickle
from pathlib import Path
from data import load
from features import build

def cached_rows():
    files = sorted(glob.glob("data-raw/*.csv"))
    here = Path(__file__).parent
    key = hashlib.sha256(b"".join((here / f).read_bytes() for f in ("data.py", "features.py"))
                         + repr([(f, os.path.getsize(f)) for f in files]).encode()).hexdigest()[:16]
    path = Path(f"data-raw/rows-{key}.pickle")
    if path.exists():
        return pickle.loads(path.read_bytes())
    rows = list(build(load()))
    for old in Path("data-raw").glob("rows-*.pickle"):
        old.unlink()
    path.write_bytes(pickle.dumps(rows))
    return rows
