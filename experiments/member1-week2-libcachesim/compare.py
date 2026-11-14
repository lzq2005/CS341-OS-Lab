"""Compare cachesim's measured object miss ratios with the recorded Python run."""

import csv
import re
import sys
from decimal import Decimal
from pathlib import Path


def compare(python_results, output_dir):
    summary = re.compile(r"cache size\s+(\d+),\s+(\d+) req, miss ratio ([\d.]+), byte miss ratio ([\d.]+)")
    rows = []
    with python_results.open(encoding="utf-8", newline="") as stream:
        expected_rows = list(csv.DictReader(stream))
    for ratio in ("0.05", "0.10", "0.20"):
        log = (output_dir / f"cachesim-{ratio}.log").read_text(encoding="utf-8")
        measurements = summary.findall(log)
        if sorted(int(capacity) for capacity, *_ in measurements) != [100, 500]:
            raise ValueError(f"Expected one final measurement per capacity at ratio {ratio}")
        for capacity, count, c_mr, byte_mr in measurements:
            if int(count) != 10000 or Decimal(c_mr) != Decimal(byte_mr):
                raise ValueError(f"Unexpected request count or size mode at {capacity}, {ratio}")
            python_row, = (
                row for row in expected_rows if (row["capacity"], row["small_ratio"]) == (capacity, ratio)
            )
            py_mr = Decimal(python_row["miss_ratio"])
            rows.append((int(capacity), ratio, int(count), py_mr, c_mr, (Decimal(c_mr) - py_mr) * 100))
    header = ("capacity", "small_ratio", "requests", "python_miss_ratio", "c_miss_ratio", "c_minus_python_pp")
    with (output_dir / "comparison.csv").open("w", encoding="utf-8", newline="") as stream:
        writer = csv.writer(stream)
        writer.writerow(header)
        writer.writerows(sorted(rows))
    print((output_dir / "comparison.csv").read_text(encoding="utf-8"))


if __name__ == "__main__":
    compare(Path(sys.argv[1]), Path(sys.argv[2]))
