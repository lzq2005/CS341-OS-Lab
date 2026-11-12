"""Reproducible Week 2 sweep. Missing algorithms produce plans, not measurements."""

import argparse
import csv
import hashlib
import json
import math
import platform
import re
import sys
from dataclasses import asdict
from datetime import datetime, timezone
from pathlib import Path
from uuid import uuid4

from src.algorithm_registry import discover_algorithms
from src.algorithm_validation import validate_registration
from src.experiment import PROJECT_ROOT, compare_algorithms
from src.workloads import (
    _validate_counts, _validate_seed, generate_uniform_requests,
    generate_hotspot_requests, generate_sequential_requests, generate_zipf_requests,
)

DEFAULT_CONFIG = PROJECT_ROOT / "configs" / "week2.json"
OUTPUT_ROOT = PROJECT_ROOT / "data" / "results" / "week2"
WORKLOADS = ("uniform", "hotspot", "sequential", "zipf")
COLUMNS = (
    "run_id", "phase", "workload", "algorithm", "seed", "num_requests", "num_keys",
    "capacity", "small_ratio", "hits", "misses", "hit_ratio", "miss_ratio",
    "miss_ratio_reduction_vs_fifo", "trace_sha256", "workload_params",
    "algorithm_params", "is_test_data", "reproducibility_verified",
)
PLAN_COLUMNS = ("workload", "algorithm", "seed", "num_requests", "num_keys",
                "capacity", "small_ratio", "status", "reason")


def load_config(path=DEFAULT_CONFIG):
    config = json.loads(Path(path).read_text(encoding="utf-8"))
    return validate_config(config)


def validate_config(config):
    for scale in (config, config["smoke"]):
        _validate_counts(scale["num_requests"], scale["num_keys"])
        if scale["num_requests"] == 0:
            raise ValueError("Week 2 requires nonempty traces")
        capacities = scale["capacities"]
        if not isinstance(capacities, list) or not capacities or len(set(capacities)) != len(capacities):
            raise ValueError("capacities must be a nonempty unique list")
        for capacity in capacities:
            _validate_counts(0, capacity)
            if capacity < 2:
                raise ValueError("Week 2 sweep capacities must be at least 2")
    _validate_seed(config["seed"])
    if config["seed"] is None:
        raise ValueError("Week 2 requires an explicit reproducible seed")
    if config["small_ratio"] != 0.10:
        raise ValueError("Week 2 fixes small_ratio=0.10; no Week 3 parameter sweep")
    if (not isinstance(config["workloads"], list) or not config["workloads"]
            or len(set(config["workloads"])) != len(config["workloads"])
            or any(name not in WORKLOADS for name in config["workloads"])):
        raise ValueError("unsupported or duplicate workload")
    if config["warmup_requests"] != 0:
        raise ValueError("this protocol uses cold-cache evaluation without warmup")
    if config["scope"] != "Synthetic Workload Evaluation":
        raise ValueError("only synthetic evaluation is supported")
    return config


def generate_trace(name, count, keys, seed):
    if name == "uniform":
        return tuple(generate_uniform_requests(count, keys, seed=seed)), {}
    if name == "hotspot":
        params = {"hot_fraction": 0.2, "hot_probability": 0.8}
        return tuple(generate_hotspot_requests(count, keys, seed=seed, **params)), params
    if name == "sequential":
        return tuple(generate_sequential_requests(count, keys)), {"start": 0, "uses_seed": False}
    if name == "zipf":
        return tuple(generate_zipf_requests(count, keys, seed=seed, alpha=1.0)), {"alpha": 1.0}
    raise ValueError(f"unsupported workload: {name}")


def trace_digest(trace):
    return hashlib.sha256(json.dumps(trace, separators=(",", ":")).encode("utf-8")).hexdigest()


def miss_ratio_reduction(fifo_mr, s3fifo_mr):
    """Ordinary signed relative reduction, NOT the paper Fig. 6 metric."""
    for value in (fifo_mr, s3fifo_mr):
        if isinstance(value, bool) or not isinstance(value, (int, float)):
            raise TypeError("miss ratios must be real numbers")
        if not math.isfinite(value) or not 0 <= value <= 1:
            raise ValueError("miss ratios must be finite and within [0, 1]")
    return (fifo_mr - s3fifo_mr) / fifo_mr if fifo_mr > 0 else None


def _write_json(path, value):
    with path.open("x", encoding="utf-8") as handle:
        json.dump(value, handle, indent=2, ensure_ascii=False, allow_nan=False)
        handle.write("\n")


def _write_csv(path, rows, columns=COLUMNS):
    with path.open("x", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=columns)
        writer.writeheader()
        writer.writerows(rows)


def _run_scale(config, phase, registrations, run_id, test_mode):
    scale = config["smoke"] if phase == "smoke" else config
    rows, plans, manifests = [], [], []
    ready = {name: entry for name, entry in registrations.items() if entry.status == "READY"}
    for name in config["workloads"]:
        trace, params = generate_trace(name, scale["num_requests"], scale["num_keys"], config["seed"])
        repeated, _ = generate_trace(name, scale["num_requests"], scale["num_keys"], config["seed"])
        if trace != repeated:
            raise RuntimeError(f"{name} trace did not reproduce")
        digest = trace_digest(trace)
        if len(trace) != scale["num_requests"] or any(not 0 <= key < scale["num_keys"] for key in trace):
            raise RuntimeError(f"invalid generated trace: {name}")
        manifests.append({
            "phase": phase, "workload": name, "seed": config["seed"],
            "num_requests": len(trace), "num_keys": scale["num_keys"],
            "parameters": params, "trace_sha256": digest, "reproducibility_verified": True,
            "observed_unique_keys": len(set(trace)), "first_10": list(trace[:10]),
        })
        for capacity in scale["capacities"]:
            for algorithm, entry in registrations.items():
                plans.append(dict(
                    workload=name, algorithm=algorithm, seed=config["seed"],
                    num_requests=len(trace), num_keys=scale["num_keys"], capacity=capacity,
                    small_ratio=config["small_ratio"] if algorithm == "S3FIFO" else "",
                    status="COMPLETED" if entry.status == "READY" else entry.status,
                    reason=entry.reason,
                ))
            if not ready:
                continue
            # Factories bind capacities here, not once at import time.
            arguments = dict(
                workload=name, seed=config["seed"], capacity=capacity,
                num_keys=scale["num_keys"], workload_params=params,
                algorithm_params={algorithm: {"small_ratio": config["small_ratio"]}
                                  for algorithm in ready if algorithm == "S3FIFO"},
                is_test_data=test_mode,
            )
            factories = {algorithm: entry.factory(capacity, config["small_ratio"])
                         for algorithm, entry in ready.items()}
            first = compare_algorithms(factories, trace, **arguments)
            second = compare_algorithms(factories, trace, **arguments)
            if first != second:
                raise RuntimeError("cache results did not reproduce on fresh instances")
            fifo = next((result for result in first if result.algorithm == "FIFO"), None)
            for result in first:
                if result.trace_sha256 != digest:
                    raise RuntimeError("algorithm was not evaluated on the declared trace")
                reduction = None
                if result.algorithm == "S3FIFO" and fifo:
                    reduction = miss_ratio_reduction(fifo.miss_ratio, result.miss_ratio)
                row = asdict(result)
                row.update(run_id=run_id, phase=phase,
                           small_ratio=config["small_ratio"] if result.algorithm == "S3FIFO" else "",
                           miss_ratio_reduction_vs_fifo="" if reduction is None else reduction,
                           reproducibility_verified=True)
                rows.append(row)
    return rows, plans, manifests


def validate_rows(rows, plans, manifests, *, run_id, phase, test_mode=False):
    """Validate completeness, arithmetic, metadata and per-workload trace identity."""
    expected = {(item["workload"], item["algorithm"], int(item["capacity"])): item
                for item in plans if item["status"] == "COMPLETED"}
    traces = {item["workload"]: item for item in manifests if item["phase"] == phase}
    seen = set()
    keyed = {}
    for row in rows:
        key = (row["workload"], row["algorithm"], int(row["capacity"]))
        if key in seen or key not in expected:
            raise ValueError("unexpected or duplicate result row")
        seen.add(key)
        keyed[key] = row
        plan = expected[key]
        for field in ("seed", "capacity", "num_keys", "num_requests", "small_ratio"):
            if str(row[field]) != str(plan[field]):
                raise ValueError(f"result metadata differs from plan: {field}")
        if row["run_id"] != run_id or row["phase"] != phase:
            raise ValueError("run/phase metadata mismatch")
        if str(row["is_test_data"]) != str(test_mode):
            raise ValueError("test/official data marker mismatch")
        if str(row["reproducibility_verified"]) != "True":
            raise ValueError("cache reproducibility was not verified")
        trace = traces[row["workload"]]
        if row["trace_sha256"] != trace["trace_sha256"] or not trace["reproducibility_verified"]:
            raise ValueError("unverified or unequal trace digest")
        if json.loads(row["workload_params"]) != trace["parameters"]:
            raise ValueError("workload parameters differ from trace manifest")
        algorithm_params = json.loads(row["algorithm_params"])
        if row["algorithm"] == "S3FIFO" and algorithm_params.get("small_ratio") != float(row["small_ratio"]):
            raise ValueError("S3FIFO parameter metadata mismatch")
        count, hits, misses = (int(row[field]) for field in ("num_requests", "hits", "misses"))
        hr, mr = float(row["hit_ratio"]), float(row["miss_ratio"])
        if count <= 0 or hits < 0 or misses < 0 or hits + misses != count:
            raise ValueError("hit/miss accounting mismatch")
        if not all(math.isfinite(value) and 0 <= value <= 1 for value in (hr, mr)):
            raise ValueError("invalid ratio")
        if not (math.isclose(hr + mr, 1.0, abs_tol=1e-12)
                and math.isclose(hr, hits / count, abs_tol=1e-12)
                and math.isclose(mr, misses / count, abs_tol=1e-12)):
            raise ValueError("ratio arithmetic mismatch")
    if seen != set(expected):
        raise ValueError("missing completed result rows")
    for (workload, algorithm, capacity), row in keyed.items():
        fifo = keyed.get((workload, "FIFO", capacity))
        reduction = row["miss_ratio_reduction_vs_fifo"]
        wanted = (miss_ratio_reduction(float(fifo["miss_ratio"]), float(row["miss_ratio"]))
                  if algorithm == "S3FIFO" and fifo else None)
        if wanted is None:
            if reduction != "":
                raise ValueError("reduction must be empty without a positive FIFO baseline")
        elif reduction == "" or not math.isclose(float(reduction), wanted, abs_tol=1e-12):
            raise ValueError("incorrect ordinary miss ratio reduction")
    return {"csv_integrity": "PASS", "measurement_rows": len(rows),
            "performance_evaluation": "PENDING" if not rows else "MEASURED"}


def _environment():
    return (f"Python: {sys.version}\nExecutable: {sys.executable}\nPlatform: {platform.platform()}\n"
            f"Machine: {platform.machine()}\nDependencies: Python standard library only\n"
            "Scope: single-process Python synthetic cache simulation\n"
            "No native multithreaded throughput measurement; no 6x speedup claim.\n")


def run_suite(config, *, phase="full", output_root=OUTPUT_ROOT, run_id=None, test_mode=False):
    validate_config(config)
    if phase not in ("smoke", "full"):
        raise ValueError("phase must be smoke or full")
    run_id = run_id or (datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ") + "_" + uuid4().hex[:8])
    if not re.fullmatch(r"[A-Za-z0-9_-]+", run_id):
        raise ValueError("run_id must be a safe directory name")
    directory = Path(output_root) / run_id
    directory.mkdir(parents=True, exist_ok=False)
    _write_json(directory / "experiment_config.json", dict(
        config=config, run_id=run_id, phase=phase, is_test_data=test_mode,
        stage_label="Week 2 (planned 2026/11/16-11/22)",
        started_at_utc=datetime.now(timezone.utc).isoformat(),
        repetitions=2, scale_changes="Smoke only; full configuration unchanged",
    ))
    (directory / "environment_info.txt").write_text(_environment(), encoding="utf-8")
    source_hashes = {str(path.relative_to(PROJECT_ROOT)).replace("\\", "/"):
                     hashlib.sha256(path.read_bytes()).hexdigest()
                     for folder in ("src", "configs") for path in sorted((PROJECT_ROOT / folder).rglob("*"))
                     if path.is_file() and path.suffix in (".py", ".json")}
    _write_json(directory / "source_hashes.json", source_hashes)
    try:
        registrations = discover_algorithms()
        for entry in registrations.values():
            validate_registration(entry)
        _write_json(directory / "algorithm_status.json", {name: entry.record() for name, entry in registrations.items()})
        # Every full run first exercises the smoke matrix with fresh caches.
        smoke_rows, smoke_plans, manifests = _run_scale(config, "smoke", registrations, run_id, test_mode)
        validate_rows(smoke_rows, smoke_plans, manifests, run_id=run_id, phase="smoke", test_mode=test_mode)
        if phase == "full":
            rows, plans, full_manifests = _run_scale(config, "full", registrations, run_id, test_mode)
            manifests.extend(full_manifests)
        else:
            rows, plans = smoke_rows, smoke_plans
        validation = validate_rows(rows, plans, manifests, run_id=run_id, phase=phase, test_mode=test_mode)
        _write_json(directory / "trace_manifest.json", manifests)
        _write_csv(directory / "smoke_results.csv", smoke_rows)
        _write_csv(directory / "smoke_plan.csv", smoke_plans, PLAN_COLUMNS)
        _write_csv(directory / "performance_results.csv", rows)
        _write_csv(directory / "cache_size_results.csv", sorted(
            rows, key=lambda row: (row["workload"], row["algorithm"], row["capacity"])))
        _write_csv(directory / "experiment_plan.csv", plans, PLAN_COLUMNS)
        validation.update(
            status="COMPLETED" if all(entry.status == "READY" for entry in registrations.values()) else "PENDING",
            planned_measurements=len(plans),
            pending_measurements=sum(item["status"] != "COMPLETED" for item in plans),
            smoke_measurements=len(smoke_rows), trace_reproducibility="PASS",
            completed_at_utc=datetime.now(timezone.utc).isoformat(),
        )
        _write_json(directory / "validation.json", validation)
        _write_json(directory / "artifact_hashes.json", {
            path.name: hashlib.sha256(path.read_bytes()).hexdigest()
            for path in sorted(directory.iterdir()) if path.is_file()
        })
        return directory, validation
    except Exception as error:
        _write_json(directory / "failure.json", {"status": "ERROR", "reason": f"{type(error).__name__}: {error}"})
        raise


def validate_run(directory):
    directory = Path(directory)
    hashes = json.loads((directory / "artifact_hashes.json").read_text(encoding="utf-8"))
    for name, digest in hashes.items():
        if Path(name).name != name or hashlib.sha256((directory / name).read_bytes()).hexdigest() != digest:
            raise ValueError(f"artifact checksum mismatch: {name}")
    record = json.loads((directory / "experiment_config.json").read_text(encoding="utf-8"))
    manifests = json.loads((directory / "trace_manifest.json").read_text(encoding="utf-8"))

    def read_csv(name, columns):
        with (directory / name).open(encoding="utf-8", newline="") as handle:
            reader = csv.DictReader(handle)
            if reader.fieldnames != list(columns):
                raise ValueError(f"incorrect CSV schema: {name}")
            return list(reader)

    rows = read_csv("performance_results.csv", COLUMNS)
    cache_size = read_csv("cache_size_results.csv", COLUMNS)
    if sorted(rows, key=lambda row: (row["workload"], row["algorithm"], int(row["capacity"]))) != cache_size:
        raise ValueError("cache-size view differs from performance results")
    summary = validate_rows(rows, read_csv("experiment_plan.csv", PLAN_COLUMNS), manifests,
                            run_id=record["run_id"], phase=record["phase"], test_mode=record["is_test_data"])
    validate_rows(read_csv("smoke_results.csv", COLUMNS), read_csv("smoke_plan.csv", PLAN_COLUMNS), manifests,
                  run_id=record["run_id"], phase="smoke", test_mode=record["is_test_data"])
    # Independently regenerate input rather than trusting only stored hashes.
    for entry in manifests:
        trace, params = generate_trace(entry["workload"], entry["num_requests"], entry["num_keys"], entry["seed"])
        if trace_digest(trace) != entry["trace_sha256"] or params != entry["parameters"]:
            raise ValueError("input trace could not be regenerated")
    return summary


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", type=Path, default=DEFAULT_CONFIG)
    parser.add_argument("--phase", choices=("smoke", "full"), default="full")
    parser.add_argument("--run-id")
    parser.add_argument("--output-root", type=Path, default=OUTPUT_ROOT)
    parser.add_argument("--validate-run", type=Path)
    parser.add_argument("--require-all", action="store_true", help="exit 2 if any algorithm is not READY")
    args = parser.parse_args()
    if args.validate_run:
        print(json.dumps(validate_run(args.validate_run), indent=2))
        return 0
    directory, summary = run_suite(load_config(args.config), phase=args.phase,
                                   output_root=args.output_root, run_id=args.run_id)
    print(f"Run directory: {directory}")
    print(json.dumps(summary, indent=2))
    return 2 if args.require_all and summary["status"] != "COMPLETED" else 0


if __name__ == "__main__":
    raise SystemExit(main())
