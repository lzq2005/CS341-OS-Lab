"""Synthetic request workloads."""

import random
import math


def generate_uniform_requests(
    num_requests: int, num_keys: int, seed: int | None = 42
) -> list[int]:
    """Return independent uniform requests from keys 0 through num_keys - 1.

    num_requests must be a nonnegative integer; num_keys must be a positive
    integer. seed may be an integer or None. Booleans are not accepted as
    integers. Invalid types raise TypeError; invalid counts raise ValueError.
    A fixed seed reproduces the sequence without changing global random state.
    """
    for name, value in (("num_requests", num_requests), ("num_keys", num_keys)):
        if isinstance(value, bool) or not isinstance(value, int):
            raise TypeError(f"{name} must be an integer")
    if num_requests < 0:
        raise ValueError("num_requests must be nonnegative")
    if num_keys <= 0:
        raise ValueError("num_keys must be positive")
    if seed is not None and (isinstance(seed, bool) or not isinstance(seed, int)):
        raise TypeError("seed must be an integer or None")

    rng = random.Random(seed)
    return [rng.randrange(num_keys) for _ in range(num_requests)]


def _validate_counts(num_requests: int, num_keys: int) -> None:
    for name, value in (("num_requests", num_requests), ("num_keys", num_keys)):
        if isinstance(value, bool) or not isinstance(value, int):
            raise TypeError(f"{name} must be an integer")
    if num_requests < 0:
        raise ValueError("num_requests must be nonnegative")
    if num_keys <= 0:
        raise ValueError("num_keys must be positive")


def _validate_seed(seed: int | None) -> None:
    if seed is not None and (isinstance(seed, bool) or not isinstance(seed, int)):
        raise TypeError("seed must be an integer or None")


def _finite_number(name: str, value: float) -> None:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise TypeError(f"{name} must be a real number")
    if not math.isfinite(value):
        raise ValueError(f"{name} must be finite")


def generate_hotspot_requests(
    num_requests: int, num_keys: int, seed: int | None = 42,
    hot_fraction: float = 0.20, hot_probability: float = 0.80,
) -> list[int]:
    """Choose the hot set with hot_probability, then sample uniformly within it.

    The hot set is the first floor(num_keys * hot_fraction) IDs, clamped to
    [1, num_keys - 1]. For one key every request is 0. Fractions describe
    expected probabilities, not exact quotas in a finite random sample.
    """
    _validate_counts(num_requests, num_keys)
    _validate_seed(seed)
    _finite_number("hot_fraction", hot_fraction)
    _finite_number("hot_probability", hot_probability)
    if not 0 < hot_fraction < 1:
        raise ValueError("hot_fraction must be between 0 and 1, exclusive")
    if not 0 <= hot_probability <= 1:
        raise ValueError("hot_probability must be between 0 and 1, inclusive")
    if num_keys == 1:
        return [0] * num_requests
    hot_count = max(1, min(num_keys - 1, math.floor(num_keys * hot_fraction)))
    rng = random.Random(seed)
    return [
        rng.randrange(hot_count) if rng.random() < hot_probability
        else rng.randrange(hot_count, num_keys)
        for _ in range(num_requests)
    ]


def generate_sequential_requests(
    num_requests: int, num_keys: int, start: int = 0,
) -> list[int]:
    """Cycle through IDs in ascending order, starting at start; no randomness."""
    _validate_counts(num_requests, num_keys)
    if isinstance(start, bool) or not isinstance(start, int):
        raise TypeError("start must be an integer")
    if not 0 <= start < num_keys:
        raise ValueError("start must be in [0, num_keys)")
    return [(start + index) % num_keys for index in range(num_requests)]


def generate_zipf_requests(
    num_requests: int, num_keys: int, seed: int | None = 42, alpha: float = 1.0,
) -> list[int]:
    """Sample a finite Zipf distribution: P(key=k) proportional to (k+1)^-alpha.

    alpha must be finite and positive. This bounded distribution supports
    alpha=1.0 without an unbounded Zipf sampler or rejection/clamping.
    """
    _validate_counts(num_requests, num_keys)
    _validate_seed(seed)
    _finite_number("alpha", alpha)
    if alpha <= 0:
        raise ValueError("alpha must be positive")
    if num_requests == 0:
        return []
    weights = [(rank + 1) ** (-alpha) for rank in range(num_keys)]
    return random.Random(seed).choices(range(num_keys), weights=weights, k=num_requests)
