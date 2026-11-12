"""Run from the project root: py -3.10 -m unittest discover -s tests -v."""

import random
import unittest

from src.workloads import generate_uniform_requests


class UniformRequestsTests(unittest.TestCase):
    def test_length(self):
        for count in (0, 1, 1000):
            with self.subTest(count=count):
                requests = generate_uniform_requests(count, 10, seed=42)
                self.assertIsInstance(requests, list)
                self.assertEqual(len(requests), count)

    def test_same_seed_reproduces_sequence(self):
        self.assertEqual(
            generate_uniform_requests(1000, 100, seed=42),
            generate_uniform_requests(1000, 100, seed=42),
        )

    def test_different_seeds_produce_different_sequences(self):
        self.assertNotEqual(
            generate_uniform_requests(1000, 100, seed=42),
            generate_uniform_requests(1000, 100, seed=43),
        )

    def test_keys_are_in_range(self):
        requests = generate_uniform_requests(1000, 7, seed=42)
        self.assertTrue(all(type(key) is int and 0 <= key < 7 for key in requests))

    def test_single_key(self):
        self.assertEqual(generate_uniform_requests(20, 1, seed=42), [0] * 20)

    def test_seed_is_optional(self):
        self.assertEqual(len(generate_uniform_requests(10, 3)), 10)
        self.assertEqual(len(generate_uniform_requests(10, 3, seed=None)), 10)

    def test_integer_seeds(self):
        for seed in (0, -1):
            with self.subTest(seed=seed):
                self.assertEqual(
                    generate_uniform_requests(20, 5, seed),
                    generate_uniform_requests(20, 5, seed),
                )

    def test_global_random_state_is_preserved(self):
        before = random.getstate()
        generate_uniform_requests(20, 5, seed=42)
        generate_uniform_requests(20, 5)
        self.assertEqual(random.getstate(), before)

    def test_negative_request_count(self):
        with self.assertRaises(ValueError):
            generate_uniform_requests(-1, 10)

    def test_nonpositive_key_count(self):
        for count in (0, -1):
            with self.subTest(count=count), self.assertRaises(ValueError):
                generate_uniform_requests(10, count)

    def test_invalid_count_types(self):
        for value in (1.5, "10", None, True, False):
            with self.subTest(parameter="num_requests", value=value):
                with self.assertRaises(TypeError):
                    generate_uniform_requests(value, 10)
            with self.subTest(parameter="num_keys", value=value):
                with self.assertRaises(TypeError):
                    generate_uniform_requests(10, value)

    def test_invalid_seed_types(self):
        for seed in (1.5, "42", True, False, [], {}):
            with self.subTest(seed=seed), self.assertRaises(TypeError):
                generate_uniform_requests(10, 5, seed)

    def test_empty_workload_still_validates_parameters(self):
        with self.assertRaises(ValueError):
            generate_uniform_requests(0, 0)
        with self.assertRaises(TypeError):
            generate_uniform_requests(0, 5, seed="42")


if __name__ == "__main__":
    unittest.main()
