"""Plot Week-2 results (Member 3).

Reads the framework CSVs (cache_size_results.csv / performance_results.csv, columns
run_id,phase,workload,algorithm,seed,...,capacity,small_ratio,hits,misses,miss_ratio,
...,is_test_data,...), averages over seeds and writes figures + summary_results.csv.

Usage (from repo root):
    python src/plot_results.py                                   # default run dir
    python src/plot_results.py --run-dir data/results/week2/week2_full_001 --out figures
    python src/plot_results.py --run-dir <dir> --phase <phase>   # if a CSV holds several phases
    python src/plot_results.py --demo                            # fake-data preview
"""

import argparse
import csv
import math
import random
import statistics
import sys
from collections import defaultdict
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_RUN_DIR = ROOT / "data" / "results" / "week2" / "week2_full_001"
RESULT_FILES = ("cache_size_results.csv", "performance_results.csv")
TRUE_VALUES = {"true", "1", "yes"}
STYLE = {  # fixed colours/markers so all figures look the same
    "FIFO": ("tab:blue", "s"),
    "LRU": ("tab:green", "^"),
    "S3FIFO": ("tab:red", "o"),
    "S3-FIFO": ("tab:red", "o"),
}


def style_of(name):
    return STYLE.get(name, (None, "x"))


def _to_float(value):
    try:
        v = float(value)
    except (TypeError, ValueError):
        return None
    return None if math.isnan(v) else v


# ------------------------------------------------------------------ loading
def load_rows(run_dir, include_test=False):
    """Return normalised rows: phase, workload, algorithm, capacity, small_ratio, seed, miss/hit ratio."""
    rows, seen = [], set()
    for name in RESULT_FILES:
        path = Path(run_dir) / name
        if not path.is_file():
            continue
        with open(path, newline="", encoding="utf-8-sig") as f:
            for r in csv.DictReader(f):
                if not include_test and r.get("is_test_data", "").strip().lower() in TRUE_VALUES:
                    continue
                capacity = _to_float(r.get("capacity") or r.get("cache_size"))
                miss_ratio = _to_float(r.get("miss_ratio"))
                if capacity is None or miss_ratio is None:
                    continue
                hit_ratio = _to_float(r.get("hit_ratio"))
                row = dict(
                    phase=r.get("phase", ""),
                    workload=r["workload"],
                    algorithm=r["algorithm"],
                    capacity=int(capacity),
                    small_ratio=_to_float(r.get("small_ratio")),
                    seed=r.get("seed", ""),
                    miss_ratio=miss_ratio,
                    hit_ratio=1.0 - miss_ratio if hit_ratio is None else hit_ratio,
                )
                key = (r.get("run_id"), r.get("trace_sha256"), *row.values())
                if key in seen:       # same run listed in both files
                    continue
                seen.add(key)
                rows.append(row)
    return rows


LABEL = {"miss_ratio": "Miss ratio", "hit_ratio": "Hit ratio"}


def aggregate(rows, metric="miss_ratio"):
    """{(workload, algorithm, capacity, small_ratio): (mean, std, n_seeds)}"""
    groups = defaultdict(list)
    for r in rows:
        groups[(r["workload"], r["algorithm"], r["capacity"], r["small_ratio"])].append(r[metric])
    return {k: (statistics.fmean(v), statistics.pstdev(v) if len(v) > 1 else 0.0, len(v))
            for k, v in groups.items()}


def select_main(rows, main_ratio):
    """Keep one configuration per algorithm: rows with no ratio, or ratio == main_ratio."""
    kept = [r for r in rows if r["small_ratio"] is None or abs(r["small_ratio"] - main_ratio) < 1e-9]
    s3 = {r["algorithm"] for r in rows if r["small_ratio"] is not None and "S3" in r["algorithm"]}
    kept_algs = {r["algorithm"] for r in kept}
    for alg in s3 - kept_algs:
        print(f"[warn] no {alg} rows with small_ratio={main_ratio}; it is left out of the main plots")
    return kept


def write_summary(rows, out_dir):
    miss, hit = aggregate(rows, "miss_ratio"), aggregate(rows, "hit_ratio")
    path = Path(out_dir) / "summary_results.csv"
    with open(path, "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["workload", "algorithm", "capacity", "small_ratio", "miss_ratio_mean",
                    "miss_ratio_std", "hit_ratio_mean", "n_seeds"])
        for key in sorted(miss, key=lambda k: (k[0], k[1], k[2], k[3] or 0)):
            wl, alg, cap, ratio = key
            w.writerow([wl, alg, cap, "" if ratio is None else ratio,
                        f"{miss[key][0]:.6f}", f"{miss[key][1]:.6f}", f"{hit[key][0]:.6f}", miss[key][2]])
    return path


# ------------------------------------------------------------------- plots
def _format_capacity_axis(ax, caps):
    ax.set_xlabel("Cache size (# objects)")
    if len(caps) > 1 and max(caps) / max(min(caps), 1) >= 8:
        ax.set_xscale("log")
        ax.minorticks_off()
        ax.set_xticks(sorted(caps))
        ax.set_xticklabels([str(c) for c in sorted(caps)], rotation=45, fontsize=8)


def _draw_lines(ax, series, title, ylabel="Miss ratio"):
    """series: {label: [(capacity, mean, std), ...]}"""
    caps = set()
    for label, pts in sorted(series.items()):
        pts = sorted(pts)
        xs, ys, es = zip(*pts)
        color, marker = style_of(label)
        ax.plot(xs, ys, marker=marker, color=color, label=label)
        if any(e > 0 for e in es):
            ax.fill_between(xs, [y - e for y, e in zip(ys, es)], [y + e for y, e in zip(ys, es)],
                            color=color, alpha=0.15)
        caps.update(xs)
    _format_capacity_axis(ax, caps)
    ax.set_ylabel(ylabel)
    ax.set_title(title)
    ax.grid(alpha=0.3)
    ax.legend()


def plot_vs_size(agg, out_dir, metric="miss_ratio"):
    label = LABEL[metric]
    by_wl = defaultdict(lambda: defaultdict(list))
    for (wl, alg, cap, _), (mean, std, _) in agg.items():
        by_wl[wl][alg].append((cap, mean, std))

    workloads = sorted(by_wl)

    for wl in workloads:
        fig, ax = plt.subplots(figsize=(6, 4))
        _draw_lines(ax, by_wl[wl], f"{label} vs cache size ({wl})", label)
        if metric == "miss_ratio" and wl.lower() == "sequential":
            ax.set_ylim(0, 1)
        fig.tight_layout()
        fig.savefig(Path(out_dir) / f"{metric}_vs_size_{wl}.png", dpi=200)
        plt.close(fig)

    cols = min(len(workloads), 3)
    nrows = math.ceil(len(workloads) / cols)
    fig, axes = plt.subplots(nrows, cols, figsize=(5 * cols, 3.8 * nrows), squeeze=False)

    for ax, wl in zip(axes.flat, workloads):
        _draw_lines(ax, by_wl[wl], f"{label} ({wl})", label)
        if metric == "miss_ratio" and wl.lower() == "sequential":
            ax.set_ylim(0, 1)

    for ax in list(axes.flat)[len(workloads):]:
        ax.axis("off")

    fig.tight_layout()
    fig.savefig(Path(out_dir) / f"{metric}_vs_size_all.png", dpi=200)
    plt.close(fig)


def plot_algorithm_bars(agg, out_dir, capacity=None, metric="miss_ratio"):
    label = LABEL[metric]
    caps = sorted({k[2] for k in agg})
    cap = capacity if capacity in caps else caps[len(caps) // 2]
    workloads = sorted({k[0] for k in agg})
    algs = sorted({k[1] for k in agg})
    width = 0.8 / len(algs)
    fig, ax = plt.subplots(figsize=(1.8 * len(workloads) + 3, 4))
    for i, alg in enumerate(algs):
        vals = [next((v[0] for k, v in agg.items() if k[:3] == (wl, alg, cap)), 0.0) for wl in workloads]
        xs = [j + i * width for j in range(len(workloads))]
        bars = ax.bar(xs, vals, width, label=alg, color=style_of(alg)[0])
        for b, v in zip(bars, vals):
            ax.text(b.get_x() + b.get_width() / 2, v, f"{v:.3f}", ha="center", va="bottom", fontsize=7)
    ax.set_xticks([j + width * (len(algs) - 1) / 2 for j in range(len(workloads))])
    ax.set_xticklabels(workloads)
    ax.set_ylabel(label)
    ax.set_title(f"{label}: algorithm comparison across workloads (cache size = {cap})")
    ax.legend()
    ax.grid(axis="y", alpha=0.3)
    fig.tight_layout()
    fig.savefig(Path(out_dir) / f"algorithm_comparison_{metric}.png", dpi=200)
    plt.close(fig)


def plot_small_ratio(full_agg, out_dir):
    """S3-FIFO miss ratio for each small-queue ratio (needs >= 2 ratios in the data)."""
    by_wl = defaultdict(lambda: defaultdict(list))
    for (wl, alg, cap, ratio), (mean, std, _) in full_agg.items():
        if "S3" in alg and ratio is not None:
            by_wl[wl][f"small = {ratio:.0%}"].append((cap, mean, std))
    by_wl = {wl: s for wl, s in by_wl.items() if len(s) >= 2}
    if not by_wl:
        print("[info] fewer than 2 small_ratio values in the data; skipping the small-ratio figure")
        return False
    workloads = sorted(by_wl)
    fig, axes = plt.subplots(1, len(workloads), figsize=(5 * len(workloads), 3.8), squeeze=False)
    for ax, wl in zip(axes[0], workloads):
        _draw_lines(ax, by_wl[wl], wl, "Miss ratio")
    fig.suptitle("S3-FIFO: effect of small queue ratio")
    fig.tight_layout()
    fig.savefig(Path(out_dir) / "s3fifo_small_ratio.png", dpi=200)
    plt.close(fig)
    return True


# -------------------------------------------------------------------- demo
def demo_rows():
    """Fake-results preview built with the real algorithms (NOT experiment data)."""
    sys.path.insert(0, str(ROOT))
    from src.algorithms.fifo import FIFO
    from src.algorithms.lru import LRU
    from src.algorithms.s3fifo import S3FIFO

    n_obj, n_req = 1000, 10000
    rows = []
    for seed in (1, 2):
        rng = random.Random(seed)
        traces = {
            "zipf": rng.choices(range(n_obj), [1 / (i + 1) for i in range(n_obj)], k=n_req),
            "uniform": [rng.randrange(n_obj) for _ in range(n_req)],
            "scan_mix": [rng.randrange(50) if i % 3 else n_obj + i for i in range(n_req)],
        }
        for wl, trace in traces.items():
            for cap in (25, 50, 100, 200, 400):
                configs = [("FIFO", None, FIFO(cap)), ("LRU", None, LRU(cap))]
                configs += [("S3FIFO", r, S3FIFO(cap, r)) for r in (0.05, 0.10, 0.20)]
                for alg, ratio, cache in configs:
                    for k in trace:
                        cache.access(k)
                    rows.append(dict(phase="demo", workload=wl, algorithm=alg, capacity=cap, small_ratio=ratio,
                                     seed=seed, miss_ratio=cache.miss_ratio,
                                     hit_ratio=1 - cache.miss_ratio))
    return rows


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--run-dir", default=str(DEFAULT_RUN_DIR), help="folder holding the result CSVs")
    p.add_argument("--out", default=str(ROOT / "figures"), help="output folder")
    p.add_argument("--main-small-ratio", type=float, default=0.10,
                   help="S3-FIFO ratio used in the main comparison plots (default 0.10)")
    p.add_argument("--bar-capacity", type=int, help="capacity for the bar chart (default: median)")
    p.add_argument("--phase", help="only use rows of this phase (smoke and full are never mixed)")
    p.add_argument("--include-test-data", action="store_true", help="keep rows flagged is_test_data")
    p.add_argument("--demo", action="store_true", help="plot generated fake data into <out>/demo_preview")
    a = p.parse_args()

    out = Path(a.out)
    if a.demo:
        out = out / "demo_preview"
        rows = demo_rows()
        print("[demo] using generated data; do not commit these figures as results")
    else:
        rows = load_rows(a.run_dir, a.include_test_data)
        if not rows:
            print(f"No usable result rows in {a.run_dir}. The CSVs may still be empty "
                  "(experiment not run yet) or only contain is_test_data rows.")
            return 1
        if a.phase:
            rows = [r for r in rows if r["phase"] == a.phase]
        phases = sorted({r["phase"] for r in rows})
        if len(phases) > 1:
            print(f"Rows from several phases found: {phases}. Smoke and full data must not be mixed; "
                  "pass --phase <name> or use one run directory per phase.")
            return 2
        if not rows:
            print(f"No rows for phase {a.phase!r}.")
            return 1
    out.mkdir(parents=True, exist_ok=True)

    full_agg = aggregate(rows)
    print("wrote", write_summary(rows, out))
    for metric in ("miss_ratio", "hit_ratio"):
        agg = aggregate(select_main(rows, a.main_small_ratio), metric)
        plot_vs_size(agg, out, metric)
        plot_algorithm_bars(agg, out, a.bar_capacity, metric)
    plot_small_ratio(full_agg, out)

    readme = out / "README.md"
    readme.write_text(
        "# Week 2 Experiment Results\n\n"
        "Note: These results are from a single-seed experiment (seed=42). "
        "The standard deviation reported in summary_results.csv is 0.0 "
        "because only one seed was used; it does not indicate that there "
        "is no variation across independent random seeds.\n",
        encoding="utf-8",
    )

    print("figures saved in", out)
    return 0


if __name__ == "__main__":
    sys.exit(main())
