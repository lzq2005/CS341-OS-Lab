"""Week 1 object-count experiment framework; no eviction algorithms included."""

import argparse
import csv
import hashlib
import inspect
import json
from collections.abc import Callable, Iterable, Mapping
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Protocol

from src.workloads import _validate_counts, _validate_seed

PROJECT_ROOT = Path(__file__).resolve().parents[1]
RESULTS_DIR = PROJECT_ROOT / "data" / "results"


class Cache(Protocol):
    def access(self, key: int) -> bool:
        """Return True for a hit and False for a miss."""
        ...


@dataclass(frozen=True)
class ExperimentResult:
    workload: str
    algorithm: str
    seed: int | None
    capacity: int
    num_keys: int | None
    num_requests: int
    hits: int
    misses: int
    hit_ratio: float
    miss_ratio: float
    workload_params: str
    algorithm_params: str
    trace_sha256: str
    is_test_data: bool


CSV_COLUMNS = tuple(ExperimentResult.__dataclass_fields__)


def _params_json(params: Mapping | None) -> str:
    return json.dumps(dict(params or {}), sort_keys=True, allow_nan=False,
                      separators=(",", ":"))


def _snapshot_requests(requests: Iterable[int], num_keys: int | None) -> tuple[int, ...]:
    if num_keys is not None:
        _validate_counts(0, num_keys)
    sequence = tuple(requests)
    for key in sequence:
        if isinstance(key, bool) or not isinstance(key, int):
            raise TypeError("request IDs must be integers")
        if key < 0 or (num_keys is not None and key >= num_keys):
            raise ValueError("request ID is outside the declared key space")
    return sequence


def _new_cache(cache_or_factory, capacity: int, algorithm_params: Mapping | None):
    """Reconstruct instance templates; invoke zero-argument factories once."""
    params = dict(algorithm_params or {})
    if "capacity" in params:
        raise ValueError("pass capacity separately, not in algorithm_params")
    if not inspect.isclass(cache_or_factory) and callable(
        getattr(cache_or_factory, "access", None)
    ):
        # Preserve configuration, never resident data or access history.
        if hasattr(cache_or_factory, "small_ratio"):
            params.setdefault("small_ratio", cache_or_factory.small_ratio)
        cache = type(cache_or_factory)(capacity=capacity, **params)
    elif callable(cache_or_factory):
        cache = cache_or_factory()
    else:
        raise TypeError("expected a cache instance or zero-argument factory")
    if inspect.isclass(cache) or not callable(getattr(cache, "access", None)):
        raise TypeError("factory must return a cache instance with access(key)")
    if hasattr(cache, "capacity") and cache.capacity != capacity:
        raise ValueError("cache capacity does not match experiment metadata")
    if hasattr(cache, "small_ratio"):
        params.setdefault("small_ratio", cache.small_ratio)
    for name, expected in params.items():
        if hasattr(cache, name) and getattr(cache, name) != expected:
            raise ValueError(f"cache {name} does not match algorithm_params")
    return cache, _params_json(params)


def _measure(cache, sequence, *, workload, algorithm, seed, capacity, num_keys,
             workload_params, algorithm_params, is_test_data):
    hits = 0
    misses = 0
    for key in sequence:
        hit = cache.access(key)
        if type(hit) is not bool:
            raise TypeError("cache.access(key) must return bool, not a truthy value")
        if hit:
            hits += 1
        else:
            misses += 1
    count = len(sequence)
    if hits + misses != count:
        raise RuntimeError("hit/miss accounting invariant failed")
    digest = hashlib.sha256(json.dumps(sequence, separators=(",", ":")).encode("utf-8"))
    return ExperimentResult(
        workload, algorithm or type(cache).__name__, seed, capacity, num_keys,
        count, hits, misses, hits / count if count else 0.0,
        misses / count if count else 0.0, workload_params, algorithm_params,
        digest.hexdigest(), is_test_data,
    )


def _validate_metadata(workload, seed, capacity, is_test_data):
    if not isinstance(workload, str) or not workload.strip():
        raise ValueError("workload must be a nonempty name")
    _validate_counts(0, capacity)
    _validate_seed(seed)
    if type(is_test_data) is not bool:
        raise TypeError("is_test_data must be bool")


def run_experiment(
    cache_or_factory: Cache | Callable[[], Cache], requests: Iterable[int], *,
    workload: str, algorithm: str | None = None, seed: int | None = 42,
    capacity: int = 100, num_keys: int | None = None,
    workload_params: Mapping | None = None, algorithm_params: Mapping | None = None,
    is_test_data: bool = False,
) -> ExperimentResult:
    """Run one cold-cache experiment. Factories must return a fresh empty cache.

    An instance is a configuration template, reconstructed with capacity and
    algorithm_params (plus small_ratio if exposed). It is never accessed.
    A zero-argument factory should bind all constructor arguments explicitly.
    Requests are nonnegative integer IDs. Empty input gives both ratios 0.0.
    """
    _validate_metadata(workload, seed, capacity, is_test_data)
    sequence = _snapshot_requests(requests, num_keys)
    workload_json = _params_json(workload_params)
    cache, params_json = _new_cache(cache_or_factory, capacity, algorithm_params)
    return _measure(
        cache, sequence, workload=workload, algorithm=algorithm, seed=seed,
        capacity=capacity, num_keys=num_keys, workload_params=workload_json,
        algorithm_params=params_json, is_test_data=is_test_data,
    )


def compare_algorithms(
    algorithms: Mapping[str, Cache | Callable[[], Cache]], requests: Iterable[int], *,
    workload: str, seed: int | None = 42, capacity: int = 100,
    num_keys: int | None = None, workload_params: Mapping | None = None,
    algorithm_params: Mapping[str, Mapping] | None = None, is_test_data: bool = False,
) -> list[ExperimentResult]:
    """Snapshot input once (including generators) and give each cache that order.

    Retain all instances and reject factories returning the same object.
    Constructor parameters are mapped by algorithm label.
    """
    _validate_metadata(workload, seed, capacity, is_test_data)
    if not algorithms:
        raise ValueError("provide at least one algorithm")
    sequence = _snapshot_requests(requests, num_keys)
    workload_json = _params_json(workload_params)
    caches = []
    for name, source in algorithms.items():
        if not isinstance(name, str) or not name.strip():
            raise ValueError("algorithm names must be nonempty strings")
        cache, params_json = _new_cache(source, capacity, (algorithm_params or {}).get(name))
        if any(cache is previous[1] for previous in caches):
            raise ValueError("each factory must return a distinct fresh cache")
        caches.append((name, cache, params_json))
    return [
        _measure(cache, sequence, workload=workload, algorithm=name, seed=seed,
                 capacity=capacity, num_keys=num_keys, workload_params=workload_json,
                 algorithm_params=params_json, is_test_data=is_test_data)
        for name, cache, params_json in caches
    ]


def save_results_csv(
    results: Iterable[ExperimentResult], path: str | Path | None = None,
) -> Path:
    """Write a new UTF-8 CSV using the fixed schema; never overwrite a file.

    The default destination is data/results/experiments.csv. Explicit paths
    are supported, including temporary directories used by automated tests.
    """
    rows = list(results)
    if not rows:
        raise ValueError("provide at least one result")
    if any(not isinstance(row, ExperimentResult) for row in rows):
        raise TypeError("results must contain ExperimentResult instances")
    destination = Path(path) if path is not None else RESULTS_DIR / "experiments.csv"
    destination.parent.mkdir(parents=True, exist_ok=True)
    with destination.open("x", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=CSV_COLUMNS)
        writer.writeheader()
        writer.writerows(asdict(row) for row in rows)
    return destination


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--demo", action="store_true", help="run test-only FakeCache demo")
    parser.add_argument("--output", type=Path, default=RESULTS_DIR.parents[1] / "tests" / "examples" / "week1_fakecache_demo.csv")
    args = parser.parse_args()
    if not args.demo:
        parser.error("Week 1 CLI only supports --demo; algorithms are not implemented")
    # FakeCache lives under tests and has no eviction logic.
    from tests.fake_cache import FakeCache
    from src.workloads import (
        generate_uniform_requests, generate_hotspot_requests,
        generate_sequential_requests, generate_zipf_requests,
    )
    workloads = [
        ("uniform", generate_uniform_requests(8, 10), 42, {}),
        ("hotspot", generate_hotspot_requests(8, 10), 42,
         {"hot_fraction": 0.2, "hot_probability": 0.8}),
        ("sequential", generate_sequential_requests(8, 10), None, {"start": 0}),
        ("zipf", generate_zipf_requests(8, 10), 42, {"alpha": 1.0}),
    ]
    results = []
    for name, requests, seed, params in workloads:
        result = run_experiment(
            lambda: FakeCache(capacity=3), requests, workload=name,
            seed=seed, capacity=3, num_keys=10, workload_params=params,
            is_test_data=True,
        )
        results.append(result)
        print(f"TEST DATA ONLY | {name}: requests={requests}, "
              f"hits={result.hits}, misses={result.misses}, hit_ratio={result.hit_ratio}")
    print(f"TEST DATA ONLY CSV: {save_results_csv(results, args.output)}")


if __name__ == "__main__":
    main()
