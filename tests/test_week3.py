"""Mechanism, protocol and artifact checks for the Week 3 studies."""

import csv
import json
import random
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from src import week3
from src.algorithms.s3fifo import S3FIFO
from src.algorithms.s3fifo_ablation import (
    WithoutGhost, WithoutMainFrequencyProtection, WithoutPromotion,
)
from src.experiment import run_experiment
from src.week2 import generate_trace, validate_config, load_config


class AblationTests(unittest.TestCase):
    def replay(self, cache, keys):
        return [cache.access(key) for key in keys]

    def test_original_retains_all_three_mechanisms(self):
        ghost = S3FIFO(4)
        self.replay(ghost, (0, 1, 2, 3, 4))
        self.assertEqual(ghost.debug_state()["ghost"], [0])
        self.assertFalse(ghost.access(0))
        self.assertEqual(ghost.debug_state()["main"], [0])

        promotion = S3FIFO(4)
        self.replay(promotion, (0, 0, 0, 1, 2, 3, 4))
        self.assertEqual(promotion.debug_state()["main"], [0])
        self.assertEqual(promotion.debug_state()["frequencies"][0], 0)

        protection = S3FIFO(4, .50)
        self.replay(protection, (0, 1, 2, 3, 4, 0, 1, 2, 0, 5))
        self.assertEqual(protection.debug_state()["main"], [2, 0])

    def test_without_ghost_has_no_history_and_uses_small_admission(self):
        cache = WithoutGhost(4)
        self.replay(cache, (0, 1, 2, 3, 4))
        self.assertEqual(cache.debug_state()["ghost"], [])
        self.assertFalse(cache.access(0))
        self.assertEqual(cache.debug_state()["main"], [])
        self.assertIn(0, cache.debug_state()["small"])
        self.assertTrue(cache.access(0))

    def test_without_ghost_retains_promotion_and_main_reinsertion(self):
        cache = WithoutGhost(4, .50)
        self.replay(cache, (0, 0, 0, 1, 1, 1, 2, 3, 4))
        self.assertEqual(cache.debug_state()["main"], [0, 1])
        self.assertEqual(cache.debug_state()["frequencies"][0], 0)
        self.replay(cache, (0, 3, 3, 5))
        self.assertIn(0, cache.debug_state()["main"])
        self.assertNotIn(1, cache.debug_state()["main"])
        self.assertEqual(cache.debug_state()["frequencies"][0], 0)

    def test_without_promotion_preserves_ghost_admission_and_protection(self):
        cache = WithoutPromotion(4, .50)
        self.replay(cache, (0, 0, 0, 1, 2, 3, 4))
        self.assertEqual(cache.debug_state()["ghost"], [0])
        self.assertEqual(cache.debug_state()["main"], [])
        self.assertFalse(cache.access(0))
        self.assertEqual(cache.debug_state()["main"], [0])
        self.replay(cache, (1, 2, 0, 5))
        self.assertEqual(cache.debug_state()["main"], [2, 0])
        self.assertNotIn(1, cache.debug_state()["ghost"])

    def test_without_main_protection_evicts_hot_fifo_head(self):
        cache = WithoutMainFrequencyProtection(4, .50)
        self.replay(cache, (0, 1, 2, 3, 4))
        self.assertFalse(cache.access(0))  # Ghost admission.
        self.replay(cache, (1, 2, 0, 0, 0, 0))
        state = cache.debug_state()
        self.assertEqual(state["main"], [0, 1, 2])
        self.assertEqual(state["frequencies"][0], 3)
        self.assertFalse(cache.access(5))
        self.assertEqual(cache.debug_state()["main"], [1, 2])
        self.assertNotIn(0, cache.debug_state()["ghost"])

    def test_without_main_protection_retains_small_promotion(self):
        cache = WithoutMainFrequencyProtection(4)
        self.replay(cache, (0, 0, 0, 1, 2, 3, 4))
        state = cache.debug_state()
        self.assertEqual(state["main"], [0])
        self.assertEqual(state["frequencies"][0], 0)
        self.assertEqual(state["ghost"], [1])

    def test_resident_hit_semantics_and_queue_invariants_after_every_request(self):
        rng = random.Random(44)
        trace = [rng.randrange(30) for _ in range(1000)]
        for cls in (S3FIFO, *week3.VARIANTS.values()):
            for capacity in (2, 4, 10, 20):
                for ratio in (.05, .10, .20):
                    with self.subTest(cache=cls.__name__, capacity=capacity, ratio=ratio):
                        cache = cls(capacity, ratio)
                        untouched = cls(capacity, ratio)
                        hits = 0
                        resident = set()
                        for key in trace:
                            hits += key in resident
                            self.assertIs(cache.access(key), key in resident)
                            state = cache.debug_state()
                            small, main, ghost = map(set, (state["small"], state["main"], state["ghost"]))
                            resident = small | main
                            self.assertFalse(small & main or ghost & resident)
                            self.assertLessEqual(len(resident), capacity)
                            self.assertLessEqual(len(ghost), state["main_capacity"])
                            if cls is WithoutGhost:
                                self.assertFalse(ghost)
                            self.assertEqual(set(state["frequencies"]), resident)
                            self.assertTrue(all(0 <= count <= 3 for count in state["frequencies"].values()))
                        self.assertEqual((cache.hits, cache.misses), (hits, len(trace) - hits))
                        self.assertEqual((untouched.hits, untouched.misses), (0, 0))
                        self.assertEqual(untouched.debug_state()["frequencies"], {})
                        self.assertEqual(untouched.debug_state()["ghost"], [])

    def test_invalid_capacity_ratio_and_keys(self):
        for cls in (S3FIFO, *week3.VARIANTS.values()):
            for capacity, ratio, error in (
                (0, .10, ValueError), (1, .10, ValueError), (True, .10, TypeError),
                (3.5, .10, TypeError), (10, False, TypeError), (10, "0.10", TypeError),
                (10, 0, ValueError), (10, 1, ValueError), (10, float("nan"), ValueError),
            ):
                with self.subTest(cache=cls.__name__, capacity=capacity, ratio=ratio):
                    with self.assertRaises(error):
                        cls(capacity, ratio)
            cache = cls(4)
            for key, error in ((-1, ValueError), (True, TypeError), ("1", TypeError), (1.0, TypeError)):
                with self.subTest(cache=cls.__name__, key=key), self.assertRaises(error):
                    cache.access(key)
            self.assertEqual(cache.hits + cache.misses, 0)


class Week3ProtocolTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.config = week3.protocol("smoke")
        cls.args = {"phase": "smoke", "run_id": "unit-test"}
        cls.parameter, cls.ablation, cls.traces = week3.measure(cls.config, **cls.args)

    def test_repeatable_smoke_matrix_and_sequential_trace_count(self):
        self.assertEqual((len(self.parameter), len(self.ablation)), (72, 96))
        self.assertEqual(
            week3.validate_rows(self.parameter, self.ablation, self.traces, self.config, **self.args),
            {"uniform": 3, "hotspot": 3, "sequential": 1, "zipf": 3},
        )
        self.assertEqual(sum(row["measurement_source"] == week3.REUSED for row in self.ablation), 24)
        self.assertEqual(week3.measure(self.config, **self.args),
                         (self.parameter, self.ablation, self.traces))

    def test_validation_rejects_missing_duplicate_and_malformed_measurements(self):
        invalid = (
            self.parameter[:-1],
            [*self.parameter, self.parameter[0]],
            [dict(self.parameter[0], hits=-1), *self.parameter[1:]],
            [dict(self.parameter[0], trace_sha256="other"), *self.parameter[1:]],
            [dict(self.parameter[0], unexpected_field=True), *self.parameter[1:]],
        )
        for rows in invalid:
            with self.subTest(rows=len(rows)), self.assertRaises(ValueError):
                week3.validate_rows(rows, self.ablation, self.traces, self.config, **self.args)

    def test_validation_rejects_reused_baseline_with_different_outcome(self):
        index = next(i for i, row in enumerate(self.ablation) if row["measurement_source"] == week3.REUSED)
        row = self.ablation[index]
        count = row["num_requests"]
        hits = row["hits"] + 1
        altered = dict(row, hits=hits, misses=count - hits,
                       hit_ratio=hits / count, miss_ratio=(count - hits) / count)
        ablation = [*self.ablation[:index], altered, *self.ablation[index + 1:]]
        with self.assertRaisesRegex(ValueError, "invalid baseline reuse"):
            week3.validate_rows(self.parameter, ablation, self.traces, self.config, **self.args)

    def test_summary_defines_paired_reductions_and_sample_sd(self):
        rows = []
        for seed, baseline, variant in ((42, 10, 11), (43, 20, 18), (44, 0, 0)):
            for name, misses in ((week3.ORIGINAL, baseline), ("Without Ghost", variant)):
                rows.append(dict(workload="uniform", capacity=100, algorithm=name,
                                 small_ratio=.10, seed=seed, trace_sha256=str(seed),
                                 hits=100-misses, misses=misses, num_requests=100,
                                 hit_ratio=(100-misses)/100, miss_ratio=misses/100))
        _, summary = week3.summarize(rows, .10)
        self.assertEqual(summary["mean_miss_delta_pp"], -1/3)
        self.assertEqual(summary["mean_abs_miss_delta_pp"], 1)
        self.assertAlmostEqual(summary["sd_miss_delta_pp"], (7/3)**.5)
        self.assertAlmostEqual(summary["mean_relative_miss_ratio_reduction"], 0)
        self.assertEqual(summary["relative_reduction_n"], 2)

    def test_smoke_writes_complete_unique_and_paired_csvs(self):
        with tempfile.TemporaryDirectory() as folder:
            directory = week3.run("smoke", output_root=Path(folder))
            self.assertEqual(json.loads((directory / "run_manifest.json").read_text())["status"], "PASS")
            stored = {}
            for study, expected in (("parameter", 72), ("ablation", 96)):
                with (directory / f"{study}_results.csv").open(newline="", encoding="utf-8") as handle:
                    reader = csv.DictReader(handle)
                    self.assertEqual(tuple(reader.fieldnames), week3.MEASUREMENT_COLUMNS)
                    rows = list(reader)
                self.assertEqual(len(rows), expected)
                keys = {(r["workload"], r["capacity"], r["seed"], r["algorithm"], r["small_ratio"])
                        for r in rows}
                self.assertEqual(len(keys), expected)
                stored[study] = rows
            parameters = {(r["workload"], r["seed"]): r["trace_sha256"] for r in stored["parameter"]}
            self.assertTrue(all(r["trace_sha256"] == parameters[r["workload"], r["seed"]]
                                for rows in stored.values() for r in rows))

    def test_failed_run_keeps_log_without_an_accepted_manifest(self):
        with tempfile.TemporaryDirectory() as folder, patch.object(
            week3, "measure", side_effect=RuntimeError("controlled test failure")
        ):
            with self.assertRaisesRegex(RuntimeError, "controlled test failure"):
                week3.run("smoke", output_root=Path(folder))
            directory, = Path(folder).iterdir()
            self.assertIn("controlled test failure", (directory / "failure.log").read_text())
            self.assertFalse((directory / "run_manifest.json").exists())

    def test_week2_fixed_ratio_guard_is_intact(self):
        config = load_config()
        with self.assertRaisesRegex(ValueError, "fixes small_ratio"):
            validate_config(dict(config, small_ratio=.05))

    def test_week2_accepted_baseline_is_reproduced_at_all_capacities(self):
        config = week3.protocol("full")
        rows = []
        for workload in config["workloads"]:
            trace, params = generate_trace(workload, config["num_requests"], config["num_keys"], 42)
            for capacity in config["capacities"]:
                result = run_experiment(
                    lambda: S3FIFO(capacity, .10), trace, workload=workload, seed=42,
                    capacity=capacity, num_keys=config["num_keys"], workload_params=params,
                )
                rows.append(dict(vars(result), small_ratio=.10))
        self.assertEqual(week3.verify_week2(rows)["unique_configurations_matched"], 16)
        rows[0]["hits"] += 1
        with self.assertRaisesRegex(ValueError, "hits"):
            week3.verify_week2(rows)


if __name__ == "__main__":
    unittest.main()
