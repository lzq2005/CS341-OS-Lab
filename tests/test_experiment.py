"""Framework behavior verified using test doubles, not eviction algorithms."""

import csv
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from src.experiment import (
    CSV_COLUMNS, compare_algorithms, run_experiment, save_results_csv,
)
from tests.fake_cache import FakeCache


class AllHitFakeCache(FakeCache):
    def access(self, key):
        self.requests.append(key)
        return True


class AllMissFakeCache(FakeCache):
    def access(self, key):
        self.requests.append(key)
        return False


class RatioFakeCache(FakeCache):
    def __init__(self, capacity=100, small_ratio=0.10):
        super().__init__(capacity)
        self.small_ratio = small_ratio


class ExperimentTests(unittest.TestCase):
    def run_fake(self, requests=(0, 1, 1, 0, 2), **kwargs):
        options = dict(workload="test", num_keys=3, is_test_data=True)
        options.update(kwargs)
        return run_experiment(FakeCache, requests, **options)

    def test_hit_miss_statistics(self):
        result = self.run_fake()
        self.assertEqual((result.hits, result.misses, result.num_requests), (2, 3, 5))
        self.assertEqual(result.hits + result.misses, result.num_requests)
        self.assertEqual(result.hit_ratio, 0.4)
        self.assertEqual(result.miss_ratio, 0.6)

    def test_all_hits_and_all_misses(self):
        for factory, expected in ((AllHitFakeCache, (1.0, 0.0)),
                                  (AllMissFakeCache, (0.0, 1.0))):
            with self.subTest(factory=factory.__name__):
                result = run_experiment(factory, [0, 1], workload="test", is_test_data=True)
                self.assertEqual((result.hit_ratio, result.miss_ratio), expected)

    def test_empty_requests(self):
        result = self.run_fake([])
        self.assertEqual((result.num_requests, result.hits, result.misses), (0, 0, 0))
        self.assertEqual((result.hit_ratio, result.miss_ratio), (0.0, 0.0))

    def test_metadata_and_json_parameters(self):
        result = self.run_fake(seed=7, algorithm="fake-label",
                               workload_params={"alpha": 1.0})
        self.assertEqual(result.workload, "test")
        self.assertEqual(result.algorithm, "fake-label")
        self.assertEqual(result.seed, 7)
        self.assertEqual(result.capacity, 100)
        self.assertEqual(result.num_keys, 3)
        self.assertTrue(result.is_test_data)
        self.assertEqual(json.loads(result.workload_params), {"alpha": 1.0})

    def test_instance_template_reconstructed_without_warm_state(self):
        prototype = FakeCache(capacity=3)
        prototype.access(0)
        first = run_experiment(prototype, [0], workload="test", capacity=3, is_test_data=True)
        second = run_experiment(prototype, [0], workload="test", capacity=3, is_test_data=True)
        self.assertEqual(first.misses, 1)
        self.assertEqual(first, second)
        self.assertEqual(prototype.requests, [0])

    def test_instance_configuration_preserved(self):
        prototype = RatioFakeCache(capacity=3, small_ratio=0.20)
        result = run_experiment(prototype, [], workload="test", capacity=3, is_test_data=True)
        self.assertEqual(json.loads(result.algorithm_params), {"small_ratio": 0.20})

    def test_instance_explicit_constructor_parameters(self):
        result = run_experiment(
            RatioFakeCache(), [], workload="test", algorithm_params={"small_ratio": 0.05},
            is_test_data=True,
        )
        self.assertEqual(json.loads(result.algorithm_params), {"small_ratio": 0.05})

    def test_factory_called_once_per_run_and_instances_isolated(self):
        created = []

        def factory():
            cache = FakeCache(capacity=3)
            created.append(cache)
            return cache

        results = [run_experiment(factory, [0, 1, 0], workload="test", capacity=3,
                                  is_test_data=True) for _ in range(2)]
        self.assertEqual(len(created), 2)
        self.assertIsNot(created[0], created[1])
        self.assertEqual(created[0].requests, [0, 1, 0])
        self.assertEqual(created[1].requests, [0, 1, 0])
        self.assertEqual(results[0], results[1])

    def test_fair_comparison_consumes_generator_once(self):
        created = []

        def factory(cls):
            cache = cls()
            created.append(cache)
            return cache

        requests = [2, 0, 1, 0, 2]
        results = compare_algorithms(
            {"fake-a": lambda: factory(AllHitFakeCache),
             "fake-b": lambda: factory(AllMissFakeCache)},
            (key for key in requests), workload="test", num_keys=3, is_test_data=True,
        )
        self.assertEqual([cache.requests for cache in created], [requests, requests])
        self.assertEqual(results[0].trace_sha256, results[1].trace_sha256)
        self.assertEqual([result.num_requests for result in results], [5, 5])
        self.assertEqual([result.hits for result in results], [5, 0])
        self.assertEqual(requests, [2, 0, 1, 0, 2])

    def test_compare_rejects_reused_factory_instance_before_access(self):
        singleton = FakeCache()
        with self.assertRaises(ValueError):
            compare_algorithms({"a": lambda: singleton, "b": lambda: singleton},
                               [0], workload="test", is_test_data=True)
        self.assertEqual(singleton.requests, [])

    def test_compare_empty_requests(self):
        results = compare_algorithms({"a": FakeCache, "b": AllHitFakeCache}, [],
                                     workload="test", is_test_data=True)
        self.assertTrue(all(result.num_requests == result.hits == result.misses == 0
                            for result in results))

    def test_compare_requires_algorithms(self):
        with self.assertRaises(ValueError):
            compare_algorithms({}, [], workload="test")

    def test_compare_configuration_metadata(self):
        results = compare_algorithms(
            {"ratio-fake": RatioFakeCache()}, [], workload="test",
            algorithm_params={"ratio-fake": {"small_ratio": 0.2}}, is_test_data=True,
        )
        self.assertEqual(json.loads(results[0].algorithm_params), {"small_ratio": 0.2})

    def test_truthy_non_bool_response_rejected(self):
        class InvalidFake(FakeCache):
            def access(self, key):
                return 1

        with self.assertRaises(TypeError):
            run_experiment(InvalidFake, [0], workload="test", is_test_data=True)

    def test_factory_must_return_cache(self):
        for factory in (lambda: None, lambda: object(), lambda: FakeCache):
            with self.subTest(factory=factory), self.assertRaises(TypeError):
                run_experiment(factory, [], workload="test")
        with self.assertRaises(TypeError):
            run_experiment(object(), [], workload="test")

    def test_capacity_metadata_mismatch_rejected(self):
        with self.assertRaises(ValueError):
            run_experiment(lambda: FakeCache(3), [], workload="test", capacity=4)

    def test_parameter_metadata_mismatch_rejected(self):
        with self.assertRaises(ValueError):
            run_experiment(RatioFakeCache, [], workload="test",
                           algorithm_params={"small_ratio": 0.2})
        with self.assertRaises(ValueError):
            self.run_fake(algorithm_params={"capacity": 100})

    def test_invalid_request_ids(self):
        for requests, exception in (([True], TypeError), ([1.0], TypeError),
                                    (["0"], TypeError), ([-1], ValueError), ([3], ValueError)):
            with self.subTest(requests=requests), self.assertRaises(exception):
                self.run_fake(requests)

    def test_invalid_metadata(self):
        for changes, exception in (({"capacity": 0}, ValueError),
                                   ({"capacity": True}, TypeError),
                                   ({"num_keys": 0}, ValueError),
                                   ({"seed": "42"}, TypeError),
                                   ({"workload": ""}, ValueError),
                                   ({"is_test_data": "True"}, TypeError)):
            with self.subTest(changes=changes), self.assertRaises(exception):
                self.run_fake([], **changes)

    def test_checksum_depends_on_order(self):
        self.assertNotEqual(self.run_fake([0, 1]).trace_sha256,
                            self.run_fake([1, 0]).trace_sha256)

    def test_csv_schema_metadata_and_test_marker(self):
        result = self.run_fake(workload_params={"note": "a,b", "alpha": 1.0})
        with tempfile.TemporaryDirectory() as directory:
            path = save_results_csv([result], Path(directory) / "nested" / "test.csv")
            with path.open(newline="", encoding="utf-8") as handle:
                reader = csv.DictReader(handle)
                self.assertEqual(reader.fieldnames, list(CSV_COLUMNS))
                rows = list(reader)
            self.assertEqual(len(rows), 1)
            self.assertEqual(rows[0]["algorithm"], "FakeCache")
            self.assertEqual(rows[0]["hits"], "2")
            self.assertEqual(rows[0]["is_test_data"], "True")
            self.assertEqual(json.loads(rows[0]["workload_params"])["note"], "a,b")

    def test_csv_default_results_directory(self):
        with tempfile.TemporaryDirectory() as directory:
            with patch("src.experiment.RESULTS_DIR", Path(directory)):
                path = save_results_csv([self.run_fake()])
            self.assertEqual(path, Path(directory) / "experiments.csv")
            self.assertTrue(path.is_file())

    def test_csv_multiple_rows_and_empty_workload(self):
        with tempfile.TemporaryDirectory() as directory:
            path = save_results_csv([self.run_fake(), self.run_fake([])],
                                    Path(directory) / "test.csv")
            with path.open(newline="", encoding="utf-8") as handle:
                rows = list(csv.DictReader(handle))
            self.assertEqual([row["num_requests"] for row in rows], ["5", "0"])
            self.assertEqual(rows[1]["hit_ratio"], "0.0")

    def test_csv_never_overwrites_existing_files(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "existing.csv"
            path.write_text("keep me", encoding="utf-8")
            with self.assertRaises(FileExistsError):
                save_results_csv([self.run_fake()], path)
            self.assertEqual(path.read_text(encoding="utf-8"), "keep me")

    def test_csv_rejects_empty_or_invalid_results(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "test.csv"
            with self.assertRaises(ValueError):
                save_results_csv([], path)
            with self.assertRaises(TypeError):
                save_results_csv([{}], path)
            self.assertFalse(path.exists())


if __name__ == "__main__":
    unittest.main()
