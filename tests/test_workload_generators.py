"""Additional generator coverage; the original 13 tests are kept unchanged."""

import random
import unittest
from collections import Counter

from src.workloads import (
    generate_uniform_requests as uniform, generate_hotspot_requests as hotspot,
    generate_sequential_requests as sequential, generate_zipf_requests as zipf,
)

GENERATORS = (uniform, hotspot, sequential, zipf)
RANDOM_GENERATORS = (uniform, hotspot, zipf)


class WorkloadGeneratorTests(unittest.TestCase):
    def test_all_lengths_and_id_ranges(self):
        for generator in GENERATORS:
            for count in (0, 1, 1000):
                for keys in (1, 2, 100):
                    with self.subTest(generator=generator.__name__, count=count, keys=keys):
                        values = generator(count, keys)
                        self.assertEqual(len(values), count)
                        self.assertTrue(all(type(key) is int and 0 <= key < keys for key in values))

    def test_random_defaults_equal_explicit_seed_42(self):
        for generator in RANDOM_GENERATORS:
            with self.subTest(generator=generator.__name__):
                self.assertEqual(generator(1000, 100), generator(1000, 100, seed=42))
                self.assertEqual(generator(1000, 100), generator(1000, 100))

    def test_random_explicit_seed_reproducibility(self):
        for generator in RANDOM_GENERATORS:
            for seed in (0, -7, 123):
                with self.subTest(generator=generator.__name__, seed=seed):
                    self.assertEqual(generator(1000, 100, seed=seed),
                                     generator(1000, 100, seed=seed))

    def test_random_distinct_seeds(self):
        for generator in RANDOM_GENERATORS:
            with self.subTest(generator=generator.__name__):
                self.assertNotEqual(generator(1000, 100, seed=42),
                                    generator(1000, 100, seed=43))

    def test_random_none_seed_supported(self):
        for generator in RANDOM_GENERATORS:
            with self.subTest(generator=generator.__name__):
                self.assertEqual(len(generator(10, 5, seed=None)), 10)

    def test_random_global_state_unchanged(self):
        before = random.getstate()
        for generator in RANDOM_GENERATORS:
            generator(50, 10)
            generator(50, 10, seed=None)
        self.assertEqual(random.getstate(), before)

    def test_all_invalid_count_values(self):
        for generator in GENERATORS:
            for requests, keys in ((-1, 10), (1, 0), (0, 0), (1, -1)):
                with self.subTest(generator=generator.__name__, requests=requests, keys=keys):
                    with self.assertRaises(ValueError):
                        generator(requests, keys)

    def test_all_invalid_count_types(self):
        for generator in GENERATORS:
            for invalid in (None, True, False, 1.5, "10"):
                for args in ((invalid, 10), (10, invalid)):
                    with self.subTest(generator=generator.__name__, args=args):
                        with self.assertRaises(TypeError):
                            generator(*args)

    def test_random_invalid_seed_types(self):
        for generator in RANDOM_GENERATORS:
            for seed in (True, 1.5, "42", [], {}):
                with self.subTest(generator=generator.__name__, seed=seed):
                    with self.assertRaises(TypeError):
                        generator(0, 10, seed=seed)

    def test_sequential_wrap_and_start(self):
        self.assertEqual(sequential(8, 3), [0, 1, 2, 0, 1, 2, 0, 1])
        self.assertEqual(sequential(5, 3, start=2), [2, 0, 1, 2, 0])

    def test_sequential_invalid_start(self):
        for start in (-1, 3):
            with self.subTest(start=start), self.assertRaises(ValueError):
                sequential(0, 3, start=start)
        for start in (True, 1.5, "0", None):
            with self.subTest(start=start), self.assertRaises(TypeError):
                sequential(0, 3, start=start)

    def test_hotspot_probability_endpoints(self):
        self.assertTrue(all(key < 2 for key in hotspot(100, 10, hot_probability=1)))
        self.assertTrue(all(key >= 2 for key in hotspot(100, 10, hot_probability=0)))

    def test_hotspot_small_key_spaces_and_rounding(self):
        self.assertEqual(hotspot(10, 1), [0] * 10)
        self.assertEqual(hotspot(10, 2, hot_probability=1), [0] * 10)
        self.assertTrue(all(key < 3 for key in hotspot(
            100, 7, hot_fraction=0.5, hot_probability=1)))

    def test_hotspot_expected_concentration(self):
        # Broad tolerance on a fixed seed; verifies the meaning of 80/20.
        values = hotspot(20000, 100)
        fraction = sum(key < 20 for key in values) / len(values)
        self.assertTrue(0.78 < fraction < 0.82)

    def test_hotspot_invalid_parameters(self):
        cases = {"hot_fraction": (0, 1, -0.1, 1.1, float("nan"), float("inf")),
                 "hot_probability": (-0.1, 1.1, float("nan"), float("inf"))}
        for name, values in cases.items():
            for value in values:
                with self.subTest(name=name, value=value), self.assertRaises(ValueError):
                    hotspot(0, 1, **{name: value})
        for name in cases:
            for value in (True, "0.2", None):
                with self.subTest(name=name, value=value), self.assertRaises(TypeError):
                    hotspot(0, 10, **{name: value})

    def test_zipf_alpha_one_expected_rank_probabilities(self):
        counts = Counter(zipf(20000, 4, alpha=1.0))
        total_weight = sum(1 / rank for rank in range(1, 5))
        for key in range(4):
            self.assertAlmostEqual(counts[key] / 20000, 1 / (key + 1) / total_weight,
                                   delta=0.02)

    def test_zipf_alpha_configuration(self):
        flat = Counter(zipf(10000, 10, alpha=0.1))
        skewed = Counter(zipf(10000, 10, alpha=2.0))
        self.assertGreater(skewed[0], flat[0])

    def test_zipf_invalid_alpha(self):
        for alpha in (0, -1, float("nan"), float("inf"), -float("inf")):
            with self.subTest(alpha=alpha), self.assertRaises(ValueError):
                zipf(0, 1, alpha=alpha)
        for alpha in (True, "1.0", None):
            with self.subTest(alpha=alpha), self.assertRaises(TypeError):
                zipf(0, 1, alpha=alpha)


if __name__ == "__main__":
    unittest.main()
