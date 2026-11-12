"""Week 2 framework tests; doubles are explicitly marked test data in temp dirs."""

import copy
import csv
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from src.algorithm_adapters import AccessAdapter
from src.algorithm_registry import (
    ALGORITHMS, AlgorithmUnavailableError, Registration, discover_algorithms,
)
from src.algorithm_validation import validate_registration
from src.week2 import (
    COLUMNS, generate_trace, load_config, miss_ratio_reduction, run_suite,
    trace_digest, validate_config, validate_rows, validate_run,
)
from tests.fake_cache import FakeCache


def tiny_config():
    config = copy.deepcopy(load_config())
    config.update(num_requests=20, num_keys=12, capacities=[2, 10])
    config["smoke"] = dict(num_requests=8, num_keys=5, capacities=[2, 3])
    return config


def test_registrations(ready=False):
    return {name: Registration(
        name, module, class_name, owner,
        status="READY" if ready else "PENDING",
        reason="TEST DOUBLE ONLY" if ready else "implementation file not provided",
        implementation=FakeCache if ready else None,
    ) for name, (module, class_name, owner) in ALGORITHMS.items() if name != "S3FIFO"}


class Week2ConfigAndTraceTests(unittest.TestCase):
    def test_default_configuration(self):
        config = load_config()
        self.assertEqual(config["num_requests"], 100000)
        self.assertEqual(config["num_keys"], 10000)
        self.assertEqual(config["capacities"], [100, 500, 1000, 2000])
        self.assertEqual(config["seed"], 42)
        self.assertEqual(config["small_ratio"], 0.10)

    def test_four_traces_reproduce_and_have_valid_ids(self):
        for name in load_config()["workloads"]:
            with self.subTest(name=name):
                first, params = generate_trace(name, 1000, 100, 42)
                second, repeated_params = generate_trace(name, 1000, 100, 42)
                self.assertEqual(first, second)
                self.assertEqual(params, repeated_params)
                self.assertEqual(len(first), 1000)
                self.assertTrue(all(0 <= key < 100 for key in first))
                self.assertEqual(trace_digest(first), trace_digest(second))

    def test_digest_order_matters(self):
        self.assertNotEqual(trace_digest((0, 1)), trace_digest((1, 0)))

    def test_sequential_does_not_use_seed(self):
        self.assertEqual(generate_trace("sequential", 20, 5, 42),
                         generate_trace("sequential", 20, 5, 7))

    def test_unknown_workload_rejected(self):
        with self.assertRaises(ValueError):
            generate_trace("unknown", 20, 5, 42)

    def test_invalid_configurations(self):
        changes = [dict(num_requests=0), dict(num_keys=0), dict(seed=None),
                   dict(seed=True), dict(capacities=[]), dict(capacities=[2, 2]),
                   dict(capacities=[1]), dict(capacities=[True]),
                   dict(workloads=["unknown"]), dict(workloads=[]),
                   dict(small_ratio=0.05), dict(small_ratio=0.20),
                   dict(warmup_requests=10), dict(scope="Official Trace Replication")]
        for change in changes:
            with self.subTest(change=change), self.assertRaises((TypeError, ValueError)):
                validate_config(dict(tiny_config(), **change))

    def test_reduction_positive_negative_and_zero(self):
        self.assertAlmostEqual(miss_ratio_reduction(0.5, 0.25), 0.5)
        self.assertAlmostEqual(miss_ratio_reduction(0.2, 0.8), -3.0)
        self.assertEqual(miss_ratio_reduction(0.5, 0.5), 0.0)
        self.assertIsNone(miss_ratio_reduction(0, 0))
        self.assertIsNone(miss_ratio_reduction(0, 1))

    def test_reduction_invalid_ratios(self):
        for value in (-1, 1.1, float("nan"), float("inf")):
            with self.subTest(value=value), self.assertRaises(ValueError):
                miss_ratio_reduction(0.5, value)
        for value in (True, "0.5", None):
            with self.subTest(value=value), self.assertRaises(TypeError):
                miss_ratio_reduction(value, 0.5)


class AlgorithmRegistryTests(unittest.TestCase):
    def test_missing_algorithms_pending_and_factory_errors(self):
        with tempfile.TemporaryDirectory() as directory:
            with patch("src.algorithm_registry.PROJECT_ROOT", Path(directory)):
                entries = discover_algorithms()
            self.assertEqual(set(entries), {"FIFO", "LRU", "S3FIFO"})
            for entry in entries.values():
                self.assertEqual(entry.status, "PENDING")
                with self.assertRaises(AlgorithmUnavailableError):
                    entry.factory(100)
                with self.assertRaises(AlgorithmUnavailableError):
                    entry.create(100)

    def test_present_module_import_failure_recorded(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "src/algorithms/fifo.py"
            path.parent.mkdir(parents=True)
            path.write_text("# test discovery sentinel", encoding="utf-8")
            with patch("src.algorithm_registry.PROJECT_ROOT", Path(directory)):
                with patch("src.algorithm_registry.importlib.import_module", side_effect=ImportError("test missing dependency")):
                    entry = discover_algorithms()["FIFO"]
            self.assertEqual(entry.status, "ERROR")
            self.assertIn("ImportError", entry.reason)
            self.assertEqual(len(entry.source_sha256), 64)

    def test_imported_test_alias_rejected(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "src/algorithms/fifo.py"
            path.parent.mkdir(parents=True)
            path.write_text("# sentinel", encoding="utf-8")
            module = type("Module", (), {"FIFO": FakeCache})
            with patch("src.algorithm_registry.PROJECT_ROOT", Path(directory)):
                with patch("src.algorithm_registry.importlib.import_module", return_value=module):
                    entry = discover_algorithms()["FIFO"]
            self.assertEqual(entry.status, "ERROR")
            self.assertIn("test/import alias", entry.reason)

    def test_unvalidated_algorithm_cannot_supply_formal_factory(self):
        entry = Registration("FIFO", "unused", "FIFO", "Member 3", implementation=FakeCache)
        with self.assertRaises(AlgorithmUnavailableError):
            entry.factory(100)

    def test_bad_algorithm_fails_acceptance_checks(self):
        entry = Registration("FIFO", "unused", "FIFO", "Member 3", implementation=FakeCache)
        validate_registration(entry)
        self.assertEqual(entry.status, "INVALID")
        with self.assertRaises(AlgorithmUnavailableError):
            entry.factory(100)

    def test_capacity_factory_binding(self):
        entry = test_registrations(ready=True)["FIFO"]
        factories = [entry.factory(capacity) for capacity in (2, 10, 100)]
        self.assertEqual([factory().capacity for factory in factories], [2, 10, 100])
        self.assertIsNot(factories[0](), factories[0]())

    def test_explicit_method_and_miss_semantics_adapter(self):
        class Backend:
            def lookup(self, key):
                return key == 0  # In this test True means miss.

        adapted = AccessAdapter(Backend(), capacity=3, method="lookup", true_means_hit=False)
        self.assertFalse(adapted.access(0))
        self.assertTrue(adapted.access(1))
        self.assertEqual(adapted.capacity, 3)

    def test_adapter_rejects_non_bool_results(self):
        class Backend:
            def access(self, key):
                return 1

        with self.assertRaises(TypeError):
            AccessAdapter(Backend(), capacity=2).access(0)
        with self.assertRaises(TypeError):
            AccessAdapter(Backend(), capacity=2, method="missing")


class Week2PipelineTests(unittest.TestCase):
    def run_temp(self, directory, *, ready=False, run_id="unit_test", phase="full"):
        entries = test_registrations(ready=ready)
        with patch("src.week2.discover_algorithms", return_value=entries):
            # Doubles exercise orchestration only; do not certify algorithms.
            with patch("src.week2.validate_registration", side_effect=lambda entry: entry):
                return run_suite(tiny_config(), phase=phase, output_root=directory,
                                 run_id=run_id, test_mode=True)

    def read_rows(self, directory, name="performance_results.csv"):
        with (Path(directory) / name).open(encoding="utf-8", newline="") as handle:
            return list(csv.DictReader(handle))

    def test_pending_run_has_headers_no_fake_metrics_and_full_plan(self):
        with tempfile.TemporaryDirectory() as directory:
            path, summary = self.run_temp(directory)
            self.assertEqual(summary["status"], "PENDING")
            self.assertEqual(summary["measurement_rows"], 0)
            self.assertEqual(self.read_rows(path), [])
            plan = self.read_rows(path, "experiment_plan.csv")
            self.assertEqual(len(plan), 4 * 2 * 2)
            self.assertTrue(all(row["status"] == "PENDING" for row in plan))
            self.assertEqual(validate_run(path)["measurement_rows"], 0)

    def test_pipeline_csv_completeness_repetition_and_capacity(self):
        with tempfile.TemporaryDirectory() as directory:
            path, summary = self.run_temp(directory, ready=True)
            self.assertEqual(summary["measurement_rows"], 16)
            rows = self.read_rows(path)
            self.assertEqual(set(rows[0]), set(COLUMNS))
            self.assertEqual({row["capacity"] for row in rows}, {"2", "10"})
            self.assertTrue(all(row["is_test_data"] == "True" for row in rows))
            self.assertTrue(all(row["reproducibility_verified"] == "True" for row in rows))
            self.assertEqual(validate_run(path)["measurement_rows"], 16)

    def test_same_trace_across_all_algorithms_and_capacities(self):
        with tempfile.TemporaryDirectory() as directory:
            path, _ = self.run_temp(directory, ready=True)
            rows = self.read_rows(path)
            for workload in load_config()["workloads"]:
                self.assertEqual(len({row["trace_sha256"] for row in rows if row["workload"] == workload}), 1)

    def test_each_repetition_and_case_gets_new_cache(self):
        created = []

        def builder(implementation, capacity, small_ratio):
            cache = implementation(capacity=capacity)
            created.append(cache)
            return cache

        with tempfile.TemporaryDirectory() as directory:
            with patch.dict("src.algorithm_adapters.BUILDERS", {"FIFO": builder, "LRU": builder}):
                self.run_temp(directory, ready=True)
        # smoke + full; each 4 workloads * 2 capacities * 2 algorithms * 2 repetitions.
        self.assertEqual(len(created), 64)
        self.assertEqual(len({id(cache) for cache in created}), 64)
        self.assertEqual({len(cache.requests) for cache in created}, {8, 20})

    def test_two_runs_produce_equal_metrics(self):
        with tempfile.TemporaryDirectory() as directory:
            first, _ = self.run_temp(directory, ready=True, run_id="first")
            second, _ = self.run_temp(directory, ready=True, run_id="second")
            a, b = self.read_rows(first), self.read_rows(second)
            for row in a + b:
                del row["run_id"]
            self.assertEqual(a, b)

    def test_existing_run_is_not_overwritten(self):
        with tempfile.TemporaryDirectory() as directory:
            first, _ = self.run_temp(directory)
            before = (first / "experiment_config.json").read_bytes()
            with self.assertRaises(FileExistsError):
                self.run_temp(directory)
            self.assertEqual((first / "experiment_config.json").read_bytes(), before)

    def test_run_id_path_traversal_rejected(self):
        with tempfile.TemporaryDirectory() as directory:
            with self.assertRaises(ValueError):
                self.run_temp(directory, run_id="../escape")

    def test_smoke_only_uses_smoke_configuration(self):
        with tempfile.TemporaryDirectory() as directory:
            path, _ = self.run_temp(directory, ready=True, phase="smoke")
            rows = self.read_rows(path)
            self.assertTrue(all(row["phase"] == "smoke" and row["num_requests"] == "8" for row in rows))
            self.assertEqual(validate_run(path)["measurement_rows"], 16)

    def test_saved_artifact_corruption_detected(self):
        with tempfile.TemporaryDirectory() as directory:
            path, _ = self.run_temp(directory)
            (path / "performance_results.csv").write_text("damaged", encoding="utf-8")
            with self.assertRaises(ValueError):
                validate_run(path)

    def test_arithmetic_metadata_duplicates_and_missing_rows_rejected(self):
        with tempfile.TemporaryDirectory() as directory:
            path, _ = self.run_temp(directory, ready=True)
            rows = self.read_rows(path)
            plans = self.read_rows(path, "experiment_plan.csv")
            manifest = json.loads((path / "trace_manifest.json").read_text(encoding="utf-8"))
            changes = [dict(hits="-1"), dict(misses="0"), dict(hit_ratio="nan"),
                       dict(miss_ratio="2"), dict(hit_ratio="0.1"), dict(trace_sha256="wrong"),
                       dict(seed="43"), dict(is_test_data="False"),
                       dict(reproducibility_verified="False"), dict(workload_params="{}"),
                       dict(miss_ratio_reduction_vs_fifo="0.5")]
            # The first row is uniform: use a nonempty wrong parameter object.
            changes[9] = dict(workload_params='{"wrong":1}')
            for change in changes:
                damaged = copy.deepcopy(rows)
                damaged[0].update(change)
                with self.subTest(change=change), self.assertRaises(ValueError):
                    validate_rows(damaged, plans, manifest, run_id="unit_test", phase="full", test_mode=True)
            for damaged in (rows[:-1], rows + [rows[0]]):
                with self.assertRaises(ValueError):
                    validate_rows(damaged, plans, manifest, run_id="unit_test", phase="full", test_mode=True)

    def test_runtime_failure_is_recorded_not_a_success(self):
        with tempfile.TemporaryDirectory() as directory:
            with patch("src.week2.generate_trace", side_effect=RuntimeError("test failure")):
                with self.assertRaises(RuntimeError):
                    self.run_temp(directory)
            failure = json.loads((Path(directory) / "unit_test/failure.json").read_text(encoding="utf-8"))
            self.assertEqual(failure["status"], "ERROR")
            self.assertFalse((Path(directory) / "unit_test/validation.json").exists())


class MemberImplementationTests(unittest.TestCase):
    def check_member(self, name):
        entry = discover_algorithms()[name]
        if entry.status == "PENDING":
            self.skipTest(f"{name} PENDING: member implementation file not provided")
        validate_registration(entry)
        self.assertEqual(entry.status, "READY", entry.reason)

    def test_member_fifo_known_sequences(self):
        self.check_member("FIFO")

    def test_member_lru_known_sequences(self):
        self.check_member("LRU")

    def test_member_s3fifo_ghost_promotion_and_capacity(self):
        self.check_member("S3FIFO")


if __name__ == "__main__":
    unittest.main()
