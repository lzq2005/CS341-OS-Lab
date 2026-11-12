import random
import unittest

from src.algorithms.s3fifo import S3FIFO


class S3FIFOTests(unittest.TestCase):
    def test_hits_saturate_without_reordering_and_update_metrics(self):
        cache = S3FIFO(4)
        self.assertEqual(cache.miss_ratio, 0.0)
        self.assertFalse(cache.access(0))
        self.assertFalse(cache.access(1))
        for _ in range(5):
            self.assertTrue(cache.access(0))

        self.assertEqual(list(cache._small.items()), [(0, 3), (1, 0)])
        self.assertEqual((cache.hits, cache.misses), (5, 2))
        self.assertAlmostEqual(cache.miss_ratio, 2 / 7)

    def test_one_hit_in_small_demotes_and_ghost_hit_is_a_miss(self):
        cache = S3FIFO(4)
        for key in (0, 0, 1, 2, 3, 4):
            cache.access(key)

        self.assertEqual(list(cache._ghost), [0])
        self.assertNotIn(0, cache._small)
        self.assertFalse(cache.access(0))
        self.assertEqual(list(cache._main.items()), [(0, 0)])
        self.assertNotIn(0, cache._ghost)
        self.assertTrue(cache.access(0))
        self.assertEqual((cache.hits, cache.misses), (2, 6))

    def test_two_hits_in_small_promote_and_reset_frequency(self):
        cache = S3FIFO(4)
        for key in (0, 0, 0, 1, 2, 3, 4):
            cache.access(key)

        self.assertEqual(list(cache._main.items()), [(0, 0)])
        self.assertEqual(list(cache._small), [2, 3, 4])
        self.assertEqual(list(cache._ghost), [1])

    def test_main_rotates_a_hot_entry_and_evicts_a_cold_entry(self):
        cache = S3FIFO(4, small_ratio=0.50)
        for key in (0, 1, 2, 3, 4, 0, 1, 2, 0):
            cache.access(key)
        self.assertEqual(list(cache._main.items()), [(0, 1), (1, 0), (2, 0)])

        self.assertFalse(cache.access(5))
        self.assertEqual(list(cache._main.items()), [(2, 0), (0, 0)])
        self.assertNotIn(1, cache._ghost)

    def test_main_evicts_when_promotions_exceed_its_target(self):
        cache = S3FIFO(4, small_ratio=0.25)
        for key in (0, 0, 0, 1, 1, 1, 2, 2, 2, 3, 3, 3, 4):
            cache.access(key)

        self.assertEqual(list(cache._main.items()), [(1, 0), (2, 0), (3, 0)])
        self.assertEqual(list(cache._small), [4])
        self.assertEqual(list(cache._ghost), [])

    def test_ghost_expires_oldest_entry(self):
        cache = S3FIFO(4, small_ratio=0.50)
        for key in (0, 1, 2, 3, 4, 5, 6):
            cache.access(key)

        self.assertEqual(list(cache._ghost), [1, 2])
        self.assertFalse(cache.access(0))
        self.assertIn(0, cache._small)
        self.assertNotIn(0, cache._main)

    def test_ghost_hit_survives_eviction_on_the_same_request(self):
        cache = S3FIFO(4, small_ratio=0.50)
        for key in (0, 1, 2, 3, 4, 5):
            cache.access(key)
        self.assertEqual(list(cache._ghost), [0, 1])

        self.assertFalse(cache.access(0))
        self.assertIn(0, cache._main)
        self.assertEqual(list(cache._ghost), [1, 2])

    def test_minimum_capacity_keeps_both_queue_targets(self):
        cache = S3FIFO(2)
        self.assertEqual((cache.capacity, cache.small_ratio), (2, 0.10))
        self.assertEqual((cache._small_target, cache._main_target), (1, 1))
        self.assertEqual(
            [cache.access(key) for key in (0, 0, 0, 1, 0)],
            [False, True, True, False, True],
        )

    def test_small_ratio_is_configurable(self):
        for ratio, target in ((0.05, 5), (0.10, 10), (0.20, 20)):
            with self.subTest(ratio=ratio):
                cache = S3FIFO(100, small_ratio=ratio)
                self.assertEqual(cache._small_target, target)
                self.assertEqual(cache._main_target, 100 - target)

    def test_capacity_queue_separation_and_counters_on_random_trace(self):
        rng = random.Random(341)
        trace = [rng.randrange(25) for _ in range(1000)]
        for capacity in (2, 4, 10, 20):
            for ratio in (0.05, 0.10, 0.20, 0.50):
                with self.subTest(capacity=capacity, ratio=ratio):
                    cache = S3FIFO(capacity, small_ratio=ratio)
                    for key in trace:
                        was_resident = key in cache._small or key in cache._main
                        self.assertIs(cache.access(key), was_resident)
                        small = set(cache._small)
                        main = set(cache._main)
                        ghost = set(cache._ghost)
                        self.assertIn(key, small | main)
                        self.assertLessEqual(len(small | main), capacity)
                        self.assertLessEqual(len(ghost), cache._main_target)
                        self.assertTrue(small.isdisjoint(main))
                        self.assertTrue(ghost.isdisjoint(small | main))
                    self.assertEqual(cache.hits + cache.misses, len(trace))

    def test_invalid_configuration(self):
        for capacity in (0, -1, 1):
            with self.subTest(capacity=capacity), self.assertRaises(ValueError):
                S3FIFO(capacity)
        for capacity in (1.5, True):
            with self.subTest(capacity=capacity), self.assertRaises(TypeError):
                S3FIFO(capacity)
        for ratio in (-0.1, 0.0, 1.0, float("inf"), float("nan")):
            with self.subTest(ratio=ratio), self.assertRaises(ValueError):
                S3FIFO(10, small_ratio=ratio)
        for ratio in (True, "0.10"):
            with self.subTest(ratio=ratio), self.assertRaises(TypeError):
                S3FIFO(10, small_ratio=ratio)

    def test_invalid_keys_leave_cache_unchanged(self):
        cache = S3FIFO(4)
        for key in (True, "0", 0.5, None):
            with self.subTest(key=key), self.assertRaises(TypeError):
                cache.access(key)
        with self.assertRaises(ValueError):
            cache.access(-1)
        self.assertEqual((cache.hits, cache.misses), (0, 0))
        self.assertEqual(cache.debug_state()["frequencies"], {})

    def test_debug_state_is_detached_from_cache(self):
        cache = S3FIFO(4)
        cache.access(0)
        state = cache.debug_state()
        state["small"].clear()
        state["frequencies"][0] = 99
        self.assertEqual(cache.debug_state()["small"], [0])
        self.assertEqual(cache.debug_state()["frequencies"], {0: 0})


if __name__ == "__main__":
    unittest.main()
