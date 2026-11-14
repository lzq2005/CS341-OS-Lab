"""Recreate the three inputs used by the recorded libCacheSim run."""

import argparse
import csv
import gzip
import hashlib
import io
import struct
import sys
import tarfile
from itertools import islice
from pathlib import Path
from zipfile import ZipFile

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT.parents[1]))

from src.algorithms.s3fifo import S3FIFO

REVISION = "6bc49d9630572721b41cd08adfa982775f3cb1de"
TRACE_HASH = "f55b9a1d6c3d7194c4364b0fc0725175fe63c1cdbde089306e46a113dcb82cc2"
ID_HASH = "0b714cd0088b2225b0c857a1c7024380b72f453a987990c4fdfc5fdb318e3b06"
SOURCE_TAR_HASH = "e96ff6c8ff180aff4c21057fb6b6d45c8671c8016b29f281954e814b0f4ec4e3"
PYTHON_CSV_HASH = "b5191ff561b3bd7e3de7d7d5902e63fd32d141f11f980b107bf9d8d378b8f250"


def check_hash(data, expected, label):
    if hashlib.sha256(data).hexdigest() != expected:
        raise ValueError(f"{label} does not match the recorded SHA-256")


def source_tar(archive, prefix):
    output = io.BytesIO()
    with tarfile.open(fileobj=output, mode="w") as tar:
        for entry in archive.infolist():
            if entry.is_dir() or not entry.filename.startswith(prefix + "libCacheSim/"):
                continue
            name = entry.filename.removeprefix(prefix)
            if name.startswith(("libCacheSim/data/", "libCacheSim/doc/")):
                continue
            data = archive.read(entry)
            info = tarfile.TarInfo(name)
            info.size = len(data)
            tar.addfile(info, io.BytesIO(data))
    result = output.getvalue()
    check_hash(result, SOURCE_TAR_HASH, "libCacheSim source tar")
    return result


def sample_trace(archive, prefix):
    with archive.open(prefix + "libCacheSim/data/twitter_cluster52.csv") as stream:
        with io.TextIOWrapper(stream, encoding="utf-8") as text:
            if next(text).strip() != "# time, object, size, next_access_vtime":
                raise ValueError("Unexpected author CSV header")
            requests = [tuple(map(int, row)) for row in islice(csv.reader(text), 10000)]
    if len(requests) != 10000:
        raise ValueError("Expected exactly 10,000 source requests")
    keys = [key for _, key, _, _ in requests]
    check_hash("".join(f"{key}\n" for key in keys).encode(), ID_HASH, "ordered object IDs")
    trace = b"".join(struct.pack("<IQIq", timestamp, key, 1, -1) for timestamp, key, _, _ in requests)
    check_hash(trace, TRACE_HASH, "oracleGeneral trace")
    return keys, trace


def python_baseline(keys):
    output = io.StringIO(newline="")
    writer = csv.writer(output)
    writer.writerow(("capacity", "small_ratio", "requests", "hits", "misses", "miss_ratio"))
    for capacity in (100, 500):
        for ratio in (0.05, 0.10, 0.20):
            cache = S3FIFO(capacity, ratio)
            for key in keys:
                cache.access(key)
            if cache.hits + cache.misses != len(keys):
                raise ValueError("Python cache did not count every request")
            writer.writerow((capacity, f"{ratio:.2f}", len(keys), cache.hits, cache.misses, f"{cache.miss_ratio:.4f}"))
    data = output.getvalue().encode("ascii")
    check_hash(data, PYTHON_CSV_HASH, "Python comparison baseline")
    return data


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("author_zip", type=Path)
    parser.add_argument("output", type=Path, help="a new directory for the experiment")
    args = parser.parse_args()

    with ZipFile(args.author_zip) as archive:
        if archive.comment != REVISION.encode("ascii"):
            raise ValueError(f"Expected the author's ZIP for {REVISION}")
        prefix, = {entry.split("/", 1)[0] + "/" for entry in archive.namelist()}
        source = source_tar(archive, prefix)
        keys, trace = sample_trace(archive, prefix)
    files = {
        "libcachesim-6bc49d9.tar.gz": gzip.compress(source, mtime=0),
        "twitter52-first10000.oracleGeneral.bin": trace,
        "python-results.csv": python_baseline(keys),
        "run.sh": (ROOT / "run.sh").read_bytes().replace(b"\r\n", b"\n"),
        "compare.py": (ROOT / "compare.py").read_bytes().replace(b"\r\n", b"\n"),
    }
    args.output.mkdir()
    for name, data in files.items():
        (args.output / name).write_bytes(data)
    manifest = "".join(f"{hashlib.sha256(data).hexdigest()}  {name}\n" for name, data in files.items())
    (args.output / "SHA256SUMS").write_bytes(manifest.encode("ascii"))
    print(f"Prepared {args.output} using {sys.version.split()[0]}")


if __name__ == "__main__":
    main()
