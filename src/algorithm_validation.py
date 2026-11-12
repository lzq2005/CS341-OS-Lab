"""Acceptance checks, not replacement cache implementations.

S3FIFO requires a read-only state hook; opaque implementations remain blocked.
Paper Algorithm 1 is the semantic reference; project queue rounding is separate.
"""

import math
from src import algorithm_adapters


def _require(condition, message):
    if not condition:
        raise AssertionError(message)


def _access(cache, key):
    result = cache.access(key)
    _require(type(result) is bool, "access must return an actual bool")
    return result


def _state(cache, name="S3FIFO"):
    hook = algorithm_adapters.SNAPSHOTS.get(name)
    if hook:
        state = hook(cache)
    elif callable(getattr(cache, "debug_state", None)):
        state = cache.debug_state()
    else:
        raise RuntimeError("read-only S3FIFO snapshot hook required; see docs/week2_integration.md")
    small, main, ghost = (set(state[key]) for key in ("small", "main", "ghost"))
    _require(not small & main and not ghost & (small | main), "queues must have distinct IDs")
    _require(len(small) + len(main) <= cache.capacity, "resident count exceeds capacity")
    expected_small = max(1, min(cache.capacity - 1, math.floor(cache.capacity * cache.small_ratio)))
    _require(state["small_capacity"] == expected_small, "incorrect small target/rounding")
    _require(state["main_capacity"] == cache.capacity - expected_small, "incorrect main target")
    _require(len(ghost) <= state["main_capacity"], "Ghost IDs exceed the documented bound")
    frequencies = state["frequencies"]
    _require(set(frequencies) == small | main, "frequency keys must describe exactly resident objects")
    _require(all(type(freq) is int and 0 <= freq <= 3 for freq in frequencies.values()),
             "resident frequency must be capped to [0, 3]")
    return state, small, main, ghost


def _common(registration):
    first, second = registration.create(20), registration.create(20)
    _require(first is not second, "constructor reused a singleton")
    _require([_access(first, 0), _access(first, 0), _access(second, 0)] == [False, True, False],
             "cold start/repeated access/state isolation failed")
    for capacity in (2, 10, 100, 500, 1000, 2000):
        cache = registration.create(capacity)
        _require(_access(cache, 1) is False, "new cache must be empty")
    for capacity, exception in ((0, ValueError), (-1, ValueError), (True, TypeError), (1.5, TypeError)):
        try:
            registration.create(capacity)
        except exception:
            continue
        raise AssertionError(f"invalid capacity {capacity!r} was not rejected correctly")


def _known_fifo_lru(registration):
    cache = registration.create(2)
    expected = [False, False, True, False, registration.name == "LRU"]
    _require([_access(cache, key) for key in (0, 1, 0, 2, 0)] == expected,
             "known FIFO/LRU eviction sequence failed")
    cache = registration.create(1)
    _require([_access(cache, key) for key in (0, 0, 1, 0)] == [False, True, False, False],
             "capacity=1 failed")
    cache = registration.create(2)
    _require(all(not _access(cache, key) for key in list(range(5)) * 3),
             "cyclic scan larger than capacity must miss for FIFO/LRU")


def _s3fifo(registration):
    cache = registration.create(20, 0.10)
    _, small, main, ghost = _state(cache)
    _require(not small | main | ghost, "new S3FIFO state must be empty")
    # Admission frequency zero; one hit must not trigger eager promotion.
    _require(_access(cache, 0) is False, "cold request must miss")
    state, small, main, _ = _state(cache)
    _require(0 in small and state["frequencies"][0] == 0, "cold admission must enter S with freq=0")
    _require(_access(cache, 0) is True, "resident request must hit")
    state, small, main, _ = _state(cache)
    _require(0 in small and 0 not in main and state["frequencies"][0] == 1,
             "hits must update frequency without eager S-to-M promotion")
    for _ in range(10):
        _require(_access(cache, 0), "repeated resident access must hit")
    state, _, _, _ = _state(cache)
    _require(state["frequencies"][0] == 3, "counter saturation must be 3")
    promoted = False
    for key in range(1, 81):
        _access(cache, key)
        state, _, main, _ = _state(cache)
        if 0 in main:
            _require(state["frequencies"][0] == 0, "S-to-M move must reset access bits")
            promoted = True
            break
    _require(promoted, "reused S object was not promoted during eviction")

    # Exactly one hit (freq=1) is insufficient for promotion in Algorithm 1.
    cache = registration.create(20)
    _access(cache, 0)
    _access(cache, 0)
    found_ghost = False
    for key in range(1, 81):
        _access(cache, key)
        _, _, main, ghost = _state(cache)
        _require(0 not in main, "freq=1 S object incorrectly promoted; paper threshold is >1")
        if 0 in ghost:
            found_ghost = True
            break
    _require(found_ghost, "quick demotion did not record the object ID in Ghost")
    _require(_access(cache, 0) is False, "Ghost Hit must count as a cache miss")
    _, _, main, ghost = _state(cache)
    _require(0 in main and 0 not in ghost, "Ghost request must enter M and leave G")
    _require(_access(cache, 0) is True, "resident M access must hit")
    # Exercise eviction/reinsertion and assert state invariants after every access.
    for key in list(range(100)) * 3:
        _access(cache, key)
        _state(cache)
    tiny = registration.create(2)
    for key in list(range(8)) * 2:
        _access(tiny, key)
        _state(tiny)


def validate_registration(registration):
    if registration.implementation is None:
        return registration
    registration.checks = []
    try:
        _common(registration)
        registration.checks.append("interface/cold-start/capacities/isolation/invalid-capacity: PASS")
        if registration.name == "S3FIFO":
            _s3fifo(registration)
            registration.checks.append("S3FIFO state/ghost/promotion/frequency/bounds: PASS")
        else:
            _known_fifo_lru(registration)
            registration.checks.append("known eviction sequences/capacity=1/scan: PASS")
    except Exception as error:
        registration.status = "UNVALIDATED" if isinstance(error, RuntimeError) else "INVALID"
        registration.reason = f"{type(error).__name__}: {error}"
        return registration
    registration.status = "READY"
    registration.reason = "automated acceptance checks passed; not a proof of full algorithm correctness"
    return registration
