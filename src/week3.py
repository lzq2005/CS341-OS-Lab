"""Run the Week 3 parameter sweep and three paired S3-FIFO ablations."""

import argparse
import csv
import hashlib
import itertools
import json
import platform
import statistics
import traceback
from collections import defaultdict
from dataclasses import asdict
from datetime import datetime, timezone
from functools import partial
from uuid import uuid4

from src.algorithms.s3fifo import S3FIFO
from src.algorithms.s3fifo_ablation import (
    WithoutGhost, WithoutMainFrequencyProtection, WithoutPromotion,
)
from src.experiment import PROJECT_ROOT, compare_algorithms
from src.week2 import generate_trace, miss_ratio_reduction, trace_digest

CONFIG_PATH = PROJECT_ROOT / "configs" / "week3.json"
OUTPUT_ROOT = PROJECT_ROOT / "data" / "results" / "week3"
WEEK2_RUN = OUTPUT_ROOT.parent / "week2" / "week2_full_20261115_pr4_20a28b2"
ORIGINAL = "S3FIFO"
VARIANTS = {
    "Without Ghost": WithoutGhost,
    "Without Small-to-Main Promotion": WithoutPromotion,
    "Without Main Frequency Protection": WithoutMainFrequencyProtection,
}
MEASURED = "measured"
REUSED = "reused_parameter_baseline"
OUTCOMES = ("hits", "misses", "hit_ratio", "miss_ratio")
MEASUREMENT_COLUMNS = (
    "workload", "algorithm", "seed", "capacity", "num_keys", "num_requests",
    *OUTCOMES, "workload_params", "algorithm_params", "trace_sha256", "is_test_data",
    "run_id", "phase", "small_ratio", "measurement_source", "reproducibility_verified",
)


def protocol(phase):
    config = json.loads(CONFIG_PATH.read_text(encoding="utf-8"))
    smoke = config.pop("smoke")
    if config["warmup_requests"] != 0:
        raise ValueError("Week 3 requires a cold cache and zero warmup")
    if phase == "smoke":
        config.update(smoke)
    return config


def generate_input(workload, seed, config):
    args = workload, config["num_requests"], config["num_keys"], seed
    trace, params = generate_trace(*args)
    if (trace, params) != generate_trace(*args):
        raise ValueError(f"input did not reproduce: {workload}, seed {seed}")
    if len(trace) != config["num_requests"] or any(
        type(key) is not int or not 0 <= key < config["num_keys"] for key in trace
    ):
        raise ValueError(f"invalid input: {workload}, seed {seed}")
    return trace, {
        "workload": workload, "seed": seed, "num_requests": len(trace),
        "num_keys": config["num_keys"], "workload_params": params,
        "trace_sha256": trace_digest(trace), "observed_unique_keys": len(set(trace)),
        "reproducibility_verified": True,
    }


def measure(config, *, phase, run_id):
    """Use a single immutable trace for all capacities, ratios and variants."""
    ratio_labels = {
        f"{ORIGINAL} {ratio:.0%}": ratio for ratio in config["small_ratios"]
    }
    baseline_ratio = config["baseline_ratio"]
    parameter, ablation, manifest = [], [], []
    for workload, seed in itertools.product(config["workloads"], config["seeds"]):
        trace, entry = generate_input(workload, seed, config)
        manifest.append(entry)
        for capacity in config["capacities"]:
            factories = {
                label: partial(S3FIFO, capacity, ratio)
                for label, ratio in ratio_labels.items()
            }
            factories.update({
                label: partial(variant, capacity, baseline_ratio)
                for label, variant in VARIANTS.items()
            })
            args = dict(
                workload=workload, seed=seed, capacity=capacity,
                num_keys=config["num_keys"], workload_params=entry["workload_params"],
            )
            results = compare_algorithms(factories, trace, **args)
            replay = compare_algorithms(factories, trace, **args)
            for result, repeated in zip(results, replay, strict=True):
                label = result.algorithm
                if result != repeated:
                    raise ValueError(f"replay failed: {label}, {workload}, {seed}, {capacity}")

                row = asdict(result)
                row.update(run_id=run_id, phase=phase, measurement_source=MEASURED,
                           reproducibility_verified=True)
                if label in ratio_labels:
                    ratio = ratio_labels[label]
                    row.update(algorithm=ORIGINAL, small_ratio=ratio)
                    parameter.append(row)
                    if ratio == baseline_ratio:
                        ablation.append(dict(row, measurement_source=REUSED))
                else:
                    row["small_ratio"] = baseline_ratio
                    ablation.append(row)
    return parameter, ablation, manifest


def validate_rows(parameter, ablation, manifest, config, *, phase, run_id):
    """Require full Cartesian coverage, exact trace pairing and valid counts."""
    workload_seeds = set(itertools.product(config["workloads"], config["seeds"]))
    traces = {(entry["workload"], entry["seed"]): entry for entry in manifest}
    if set(traces) != workload_seeds or len(manifest) != len(workload_seeds):
        raise ValueError("missing or duplicate trace entries")
    trace_counts = {}
    for workload in config["workloads"]:
        digests = {traces[workload, seed]["trace_sha256"] for seed in config["seeds"]}
        trace_counts[workload] = len(digests)
        expected = 1 if workload == "sequential" else len(config["seeds"])
        if len(digests) != expected:
            raise ValueError(f"unexpected number of distinct traces: {workload}")

    baseline_ratio = config["baseline_ratio"]
    parameter_grid = {(ORIGINAL, ratio) for ratio in config["small_ratios"]}
    ablation_grid = {(label, baseline_ratio) for label in (ORIGINAL, *VARIANTS)}
    for rows, grid in ((parameter, parameter_grid), (ablation, ablation_grid)):
        expected = set(itertools.product(workload_seeds, config["capacities"], grid))
        seen = set()
        for row in rows:
            if set(row) != set(MEASUREMENT_COLUMNS):
                raise ValueError("invalid measurement fields")
            workload_seed = row["workload"], row["seed"]
            algorithm_ratio = row["algorithm"], row["small_ratio"]
            key = workload_seed, row["capacity"], algorithm_ratio
            if key not in expected or key in seen:
                raise ValueError(f"unexpected or duplicate measurement: {key}")
            seen.add(key)
            entry = traces[workload_seed]
            source = REUSED if rows is ablation and row["algorithm"] == ORIGINAL else MEASURED
            if (
                row["phase"] != phase or row["run_id"] != run_id
                or row["measurement_source"] != source or row["is_test_data"] is not False
                or row["reproducibility_verified"] is not True
                or entry["reproducibility_verified"] is not True
                or row["num_requests"] != config["num_requests"]
                or entry["num_requests"] != config["num_requests"]
                or row["num_keys"] != config["num_keys"]
                or entry["num_keys"] != config["num_keys"]
                or row["trace_sha256"] != entry["trace_sha256"]
                or json.loads(row["workload_params"]) != entry["workload_params"]
                or json.loads(row["algorithm_params"]) != {"small_ratio": row["small_ratio"]}
            ):
                raise ValueError(f"measurement metadata mismatch: {key}")
            hits, misses, count = row["hits"], row["misses"], row["num_requests"]
            if (
                type(hits) is not int or type(misses) is not int
                or min(hits, misses) < 0 or hits + misses != count or count <= 0
                or row["hit_ratio"] != hits / count or row["miss_ratio"] != misses / count
            ):
                raise ValueError(f"invalid hit/miss accounting: {key}")
        if seen != expected:
            raise ValueError(f"missing {len(expected - seen)} measurements")

    baselines = {
        (row["workload"], row["capacity"], row["seed"]): row
        for row in parameter if row["small_ratio"] == baseline_ratio
    }
    for row in ablation:
        if row["algorithm"] == ORIGINAL:
            key = row["workload"], row["capacity"], row["seed"]
            if dict(row, measurement_source=MEASURED) != baselines[key]:
                raise ValueError(f"invalid baseline reuse: {key}")
    return trace_counts


def verify_week2(parameter, *, directory=WEEK2_RUN):
    """Match all seed-42, 10% rows against both accepted Week 2 CSV tables."""
    fields = {
        "seed": int, "num_requests": int, "num_keys": int, "capacity": int,
        "small_ratio": float, "hits": int, "misses": int, "hit_ratio": float,
        "miss_ratio": float, "trace_sha256": str, "workload_params": json.loads,
        "algorithm_params": json.loads,
    }
    config_path = directory / "experiment_config.json"
    historical = json.loads(config_path.read_text(encoding="utf-8"))
    config = historical["config"]
    validation = json.loads((directory / "validation.json").read_text(encoding="utf-8"))
    if (
        historical["phase"] != "full" or historical["is_test_data"] is not False
        or validation["status"] != "COMPLETED" or config["warmup_requests"] != 0
        or config["seed"] != 42 or config["small_ratio"] != 0.10
    ):
        raise ValueError("incompatible Week 2 source")
    selected = {
        (row["workload"], row["capacity"]): row for row in parameter
        if row["seed"] == 42 and row["small_ratio"] == 0.10
    }
    expected = set(itertools.product(config["workloads"], config["capacities"]))
    matched = {}
    for filename in ("performance_results.csv", "cache_size_results.csv"):
        path = directory / filename
        seen = set()
        with path.open(newline="", encoding="utf-8") as handle:
            for old in csv.DictReader(handle):
                if old["algorithm"] != ORIGINAL:
                    continue
                key = old["workload"], int(old["capacity"])
                if (
                    key not in selected or key in seen or old["phase"] != "full"
                    or old["run_id"] != historical["run_id"]
                    or old["is_test_data"] != "False"
                    or old["reproducibility_verified"] != "True"
                ):
                    raise ValueError(f"{filename}: unexpected Week 2 baseline row {key}")
                seen.add(key)
                current = selected[key]
                for field, convert in fields.items():
                    value = convert(old[field])
                    current_value = json.loads(current[field]) if convert is json.loads else current[field]
                    if value != current_value:
                        raise ValueError(
                            f"{filename} {key} {field}: Week 2={value!r}, Week 3={current_value!r}"
                        )
        if seen != expected:
            raise ValueError(f"{filename}: incomplete Week 2 configuration coverage")
        matched[filename] = {"rows": len(seen), "sha256": file_digest(path)}
    if set(selected) != expected:
        raise ValueError("Week 3 seed-42 baseline coverage differs from Week 2")
    return {
        "status": "PASS", "week2_run_id": historical["run_id"],
        "unique_configurations_matched": len(expected), "source_csvs": matched,
    }


def summarize(rows, baseline_ratio):
    groups = defaultdict(list)
    reference = {}
    for row in rows:
        workload, capacity, seed = row["workload"], row["capacity"], row["seed"]
        groups[workload, capacity, row["algorithm"], row["small_ratio"]].append(row)
        if row["algorithm"] == ORIGINAL and row["small_ratio"] == baseline_ratio:
            reference[workload, capacity, seed] = row

    summary = []
    for (workload, capacity, algorithm, ratio), group in groups.items():
        paired_baselines = [reference[workload, capacity, row["seed"]] for row in group]
        # Compute percentage-point differences from exact miss counts.
        delta_pp = [
            100 * (row["misses"] - baseline["misses"]) / row["num_requests"]
            for row, baseline in zip(group, paired_baselines)
        ]
        reductions = [
            value for row, baseline in zip(group, paired_baselines)
            if (value := miss_ratio_reduction(baseline["miss_ratio"], row["miss_ratio"])) is not None
        ]
        stats = dict(
            workload=workload, capacity=capacity, algorithm=algorithm, small_ratio=ratio,
            small_target=max(1, min(capacity - 1, int(capacity * ratio))),
            n_seed_labels=len(group), n_unique_traces=len({row["trace_sha256"] for row in group}),
            seeds=",".join(str(seed) for seed in sorted(row["seed"] for row in group)),
            relative_reduction_n=len(reductions),
        )
        series = {name: [row[name] for row in group] for name in OUTCOMES}
        series.update(miss_delta_pp=delta_pp, abs_miss_delta_pp=list(map(abs, delta_pp)),
                      relative_miss_ratio_reduction=reductions)
        for name, values in series.items():
            stats[f"mean_{name}"] = statistics.mean(values) if values else None
            stats[f"sd_{name}"] = statistics.stdev(values) if len(values) > 1 else None
        summary.append(stats)
    return summary


def file_digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def write_json(path, value):
    with path.open("x", encoding="utf-8") as handle:
        json.dump(value, handle, indent=2, allow_nan=False)
        handle.write("\n")


def write_csv(path, rows, columns):
    with path.open("x", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=columns)
        writer.writeheader()
        writer.writerows(rows)
    with path.open(newline="", encoding="utf-8") as handle:
        reader = csv.DictReader(handle)
        expected = [{key: "" if value is None else str(value) for key, value in row.items()}
                    for row in rows]
        if reader.fieldnames != list(columns) or list(reader) != expected:
            raise ValueError(f"CSV readback mismatch: {path}")


def run(phase, *, output_root=OUTPUT_ROOT):
    started = datetime.now(timezone.utc)
    run_id = f"{phase}_{started:%Y%m%dT%H%M%SZ}_{uuid4().hex[:12]}"
    directory = output_root / run_id
    directory.mkdir(parents=True)
    print(f"Week 3 {phase} output: {directory}", flush=True)
    try:
        config = protocol(phase)
        parameter, ablation, traces = measure(config, phase=phase, run_id=run_id)
        trace_counts = validate_rows(parameter, ablation, traces, config, phase=phase, run_id=run_id)
        history = verify_week2(parameter) if phase == "full" else {"status": "FULL_ONLY"}
        reused = sum(row["measurement_source"] == REUSED for row in ablation)
        summaries = {}
        for study, rows, new, reused_rows in (
            ("parameter", parameter, len(parameter), 0),
            ("ablation", ablation, len(ablation) - reused, reused),
        ):
            summary = summarize(rows, config["baseline_ratio"])
            summaries[study] = summary
            write_csv(directory / f"{study}_results.csv", rows, MEASUREMENT_COLUMNS)
            write_csv(directory / f"{study}_summary.csv", summary, tuple(summary[0]))
            write_json(directory / f"{study}_validation.json", {
                "status": "PASS", "phase": phase, "measurement_rows": len(rows),
                "new_measurements": new, "reused_parameter_baselines": reused_rows,
                "fresh_cache_replays_verified": new, "reused_baselines_verified": reused_rows,
                "csv_readback": "PASS", "design_coverage_and_accounting": "PASS",
                "trace_regeneration_and_pairing": "PASS", "week2_10_percent_seed_42": history,
                "seeds": config["seeds"], "distinct_traces_by_workload": trace_counts,
                "sequential": "Three seed labels refer to one deterministic input.",
            })
        write_json(directory / "trace_manifest.json", traces)

        plot_version = None
        if phase == "full":
            from src.week3_plots import make_figures
            plot_version = make_figures(directory, summaries, config)
        paths = (
            "configs/week3.json", "requirements-week3.txt", "src/week3.py", "src/week3_plots.py",
            "src/week2.py", "src/workloads.py", "src/experiment.py",
            "src/algorithms/s3fifo.py", "src/algorithms/s3fifo_ablation.py",
        )
        write_json(directory / "run_manifest.json", {
            "status": "PASS", "run_id": run_id, "phase": phase, "config": config,
            "started_at_utc": started.isoformat(),
            "completed_at_utc": datetime.now(timezone.utc).isoformat(),
            "python": platform.python_version(), "platform": platform.platform(),
            "matplotlib": plot_version, "object_size_units": 1,
            "new_measurements": len(parameter) + len(ablation) - reused,
            "verification_replays": len(parameter) + len(ablation) - reused,
            "source_sha256": {name: file_digest(PROJECT_ROOT / name) for name in paths},
            "artifact_sha256": {
                path.relative_to(directory).as_posix(): file_digest(path)
                for path in sorted(directory.rglob("*")) if path.is_file()
            },
        })
    except Exception:
        (directory / "failure.log").write_text(traceback.format_exc(), encoding="utf-8")
        raise
    print(f"PASS: {len(parameter)} parameter rows, {len(ablation)} ablation rows "
          f"({reused} verified reuse)", flush=True)
    return directory


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--phase", required=True, choices=("smoke", "full"))
    args = parser.parse_args()
    run(args.phase)


if __name__ == "__main__":
    main()
