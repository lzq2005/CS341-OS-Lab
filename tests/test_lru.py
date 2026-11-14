"""Correctness tests for LRU.

Run from the repository root:  python -B -m unittest discover -s tests -v
"""

import random
import unittest

from src.algorithms.lru import LRU


def run(cache, keys):
    return [cache.access(k) for k in keys]


def reference_lru(capacity, keys):
    """Deliberately naive list-based model used to cross-check the real class."""
    cache, out = [], []
    for k in keys:
        if k in cache:
            cache.remove(k)
            cache.append(k)
            out.append(True)
        else:
            out.append(False)
            cache.append(k)
            if len(cache) > capacity:
                cache.pop(0)
    return out


class TestLRUInterface(unittest.TestCase):
    def test_default_capacity_and_property(self):
        self.assertEqual(LRU().capacity, 100)
        self.assertEqual(LRU(capacity=7).capacity, 7)

    def test_invalid_capacity(self):
        for bad in (1.5, "3", None, True):
            with self.assertRaises(TypeError):
                LRU(bad)
        for bad in (0, -1):
            with self.assertRaises(ValueError):
                LRU(bad)

    def test_invalid_key(self):
        c = LRU(3)
        for bad in ("A", 1.0, None, True, (1,)):
            with self.assertRaises(TypeError):
                c.access(bad)
        with self.assertRaises(ValueError):
            c.access(-1)
        self.assertEqual((c.hits, c.misses), (0, 0))   # rejected input is not counted

    def test_returns_real_bool(self):
        c = LRU(2)
        self.assertIs(c.access(1), False)
        self.assertIs(c.access(1), True)

    def test_instances_are_isolated(self):
        a, b = LRU(3), LRU(3)
        run(a, [0, 1, 2])
        self.assertEqual(len(b), 0)
        self.assertFalse(b.access(0))
        self.assertEqual((b.hits, b.misses), (0, 1))

    def test_debug_state_is_detached(self):
        c = LRU(3)
        run(c, [0, 1])
        state = c.debug_state()
        state["queue"].append(99)
        self.assertEqual(c.debug_state()["queue"], [0, 1])


class TestLRUBehaviour(unittest.TestCase):
    def test_cold_start_misses(self):
        c = LRU(5)
        self.assertEqual(run(c, [0, 1, 2]), [False] * 3)
        self.assertEqual((c.hits, c.misses), (0, 3))

    def test_repeated_key_hits(self):
        c = LRU(2)
        self.assertEqual(run(c, [7] * 5), [False] + [True] * 4)

    def test_capacity_one(self):
        self.assertEqual(run(LRU(1), [0, 0, 1, 1, 0]), [False, True, False, True, False])

    def test_capacity_larger_than_trace(self):
        c = LRU(100)
        run(c, [0, 1, 2, 0, 1, 2])
        self.assertEqual((c.hits, c.misses, len(c)), (3, 3, 3))

    def test_eviction_on_full_cache(self):
        c = LRU(2)
        run(c, [0, 1, 2])
        self.assertEqual(len(c), 2)
        self.assertEqual(c.misses, 3)

    def test_never_exceeds_capacity(self):
        rng = random.Random(0)
        for capacity in (1, 2, 10):
            c = LRU(capacity)
            for _ in range(3000):
                c.access(rng.randint(0, 50))
                self.assertLessEqual(len(c), capacity)

    def test_stats_consistent(self):
        rng = random.Random(1)
        c = LRU(5)
        results = [c.access(rng.randint(0, 20)) for _ in range(500)]
        self.assertEqual(c.hits, sum(results))
        self.assertEqual(c.hits + c.misses, 500)
        self.assertAlmostEqual(c.miss_ratio, c.misses / 500)

    def test_empty_miss_ratio(self):
        self.assertEqual(LRU(3).miss_ratio, 0.0)

    def test_random_traces_match_reference_model(self):
        for seed, capacity, universe in ((1, 1, 5), (2, 2, 6), (3, 5, 12), (4, 20, 30), (5, 50, 40)):
            rng = random.Random(seed)
            keys = [rng.randint(0, universe) for _ in range(5000)]
            self.assertEqual(run(LRU(capacity), keys), reference_lru(capacity, keys),
                             f"capacity={capacity} seed={seed}")

    def test_hit_refreshes_order(self):
        c = LRU(3)
        run(c, [0, 1, 2, 0])                       # 0 becomes most recent
        self.assertEqual(c.debug_state()["queue"], [1, 2, 0])
        self.assertFalse(c.access(3))              # evicts 1 (least recently used)
        self.assertNotIn(1, c)
        self.assertEqual(c.debug_state()["queue"], [2, 0, 3])

    def test_checklist_sequence(self):
        # capacity 2, requests 0 1 0 2 0  ->  F F T F T
        self.assertEqual(run(LRU(2), [0, 1, 0, 2, 0]), [False, False, True, False, True])

    def test_longer_sequence(self):
        self.assertEqual(run(LRU(3), [0, 1, 2, 0, 3, 0, 1]),
                         [False, False, False, True, False, True, False])

    def test_loop_larger_than_cache_thrashes(self):
        c = LRU(3)
        run(c, [0, 1, 2, 3] * 5)
        self.assertEqual(c.hits, 0)


if __name__ == "__main__":
    unittest.main(verbosity=2)
