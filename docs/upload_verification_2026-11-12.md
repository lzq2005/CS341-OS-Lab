# Week 1 / Week 2 upload verification

Verified on 2026-11-12 (Asia/Shanghai), using existing Python 3.10.11 (`py -3.10`).

- Week 1: framework and tests completed.
- Week 2: framework, configuration and input validation completed; performance evaluation PENDING.
- Missing member implementations: FIFO, LRU (Member 3), S3FIFO (Member 1). No member algorithms were added or modified.
- Unittest: 86 discovered, 83 passed, 3 skipped, 0 failures, 0 errors. Skips are the missing member implementation acceptance checks.
- All seven Week 1/2 modules import successfully.
- Both historical Week 2 runs pass artifact checksums, CSV structure and regenerated trace checks. Performance CSVs contain headers only: zero measured rows, not zero hit ratios.
- The existing four-row FakeCache CSV is byte-for-byte identical to a fresh CLI demo generated in a temporary directory. It is test data only, relocated to `tests/examples/week1_fakecache_demo.csv`.
- The only source change during upload preparation is the CLI demo default output path in `src/experiment.py`, now under `tests/examples/`. Historical run source hashes remain unmodified and refer to the original snapshot; its experiment.py hash consequently differs from the current file. No measurement logic changed.
- No new Week 2 experiments were run. Existing pending-run evidence is retained without presenting it as completed performance data.
- README/example paths and .gitignore were updated for test data, environments, traces, secrets and temporary files.

Commands executed:

```powershell
py -3.10 -B -m unittest discover -s tests -v
py -3.10 -B -m src.week2 --validate-run data/results/week2/week2_smoke_001
py -3.10 -B -m src.week2 --validate-run data/results/week2/week2_full_001
# Import checks and demo reproduction were also executed programmatically.
```

Validation summaries:

```json
{
  "week2_smoke_001": {
    "csv_integrity": "PASS",
    "measurement_rows": 0,
    "performance_evaluation": "PENDING",
    "source_changes": [
      "src/experiment.py"
    ]
  },
  "week2_full_001": {
    "csv_integrity": "PASS",
    "measurement_rows": 0,
    "performance_evaluation": "PENDING",
    "source_changes": [
      "src/experiment.py"
    ]
  }
}
```

Actual unittest output:

```text
test_all_hits_and_all_misses (test_experiment.ExperimentTests) ... ok
test_capacity_metadata_mismatch_rejected (test_experiment.ExperimentTests) ... ok
test_checksum_depends_on_order (test_experiment.ExperimentTests) ... ok
test_compare_configuration_metadata (test_experiment.ExperimentTests) ... ok
test_compare_empty_requests (test_experiment.ExperimentTests) ... ok
test_compare_rejects_reused_factory_instance_before_access (test_experiment.ExperimentTests) ... ok
test_compare_requires_algorithms (test_experiment.ExperimentTests) ... ok
test_csv_default_results_directory (test_experiment.ExperimentTests) ... ok
test_csv_multiple_rows_and_empty_workload (test_experiment.ExperimentTests) ... ok
test_csv_never_overwrites_existing_files (test_experiment.ExperimentTests) ... ok
test_csv_rejects_empty_or_invalid_results (test_experiment.ExperimentTests) ... ok
test_csv_schema_metadata_and_test_marker (test_experiment.ExperimentTests) ... ok
test_empty_requests (test_experiment.ExperimentTests) ... ok
test_factory_called_once_per_run_and_instances_isolated (test_experiment.ExperimentTests) ... ok
test_factory_must_return_cache (test_experiment.ExperimentTests) ... ok
test_fair_comparison_consumes_generator_once (test_experiment.ExperimentTests) ... ok
test_hit_miss_statistics (test_experiment.ExperimentTests) ... ok
test_instance_configuration_preserved (test_experiment.ExperimentTests) ... ok
test_instance_explicit_constructor_parameters (test_experiment.ExperimentTests) ... ok
test_instance_template_reconstructed_without_warm_state (test_experiment.ExperimentTests) ... ok
test_invalid_metadata (test_experiment.ExperimentTests) ... ok
test_invalid_request_ids (test_experiment.ExperimentTests) ... ok
test_metadata_and_json_parameters (test_experiment.ExperimentTests) ... ok
test_parameter_metadata_mismatch_rejected (test_experiment.ExperimentTests) ... ok
test_truthy_non_bool_response_rejected (test_experiment.ExperimentTests) ... ok
test_adapter_rejects_non_bool_results (test_week2.AlgorithmRegistryTests) ... ok
test_bad_algorithm_fails_acceptance_checks (test_week2.AlgorithmRegistryTests) ... ok
test_capacity_factory_binding (test_week2.AlgorithmRegistryTests) ... ok
test_explicit_method_and_miss_semantics_adapter (test_week2.AlgorithmRegistryTests) ... ok
test_imported_test_alias_rejected (test_week2.AlgorithmRegistryTests) ... ok
test_missing_algorithms_pending_and_factory_errors (test_week2.AlgorithmRegistryTests) ... ok
test_present_module_import_failure_recorded (test_week2.AlgorithmRegistryTests) ... ok
test_unvalidated_algorithm_cannot_supply_formal_factory (test_week2.AlgorithmRegistryTests) ... ok
test_member_fifo_known_sequences (test_week2.MemberImplementationTests) ... skipped 'FIFO PENDING: member implementation file not provided'
test_member_lru_known_sequences (test_week2.MemberImplementationTests) ... skipped 'LRU PENDING: member implementation file not provided'
test_member_s3fifo_ghost_promotion_and_capacity (test_week2.MemberImplementationTests) ... skipped 'S3FIFO PENDING: member implementation file not provided'
test_default_configuration (test_week2.Week2ConfigAndTraceTests) ... ok
test_digest_order_matters (test_week2.Week2ConfigAndTraceTests) ... ok
test_four_traces_reproduce_and_have_valid_ids (test_week2.Week2ConfigAndTraceTests) ... ok
test_invalid_configurations (test_week2.Week2ConfigAndTraceTests) ... ok
test_reduction_invalid_ratios (test_week2.Week2ConfigAndTraceTests) ... ok
test_reduction_positive_negative_and_zero (test_week2.Week2ConfigAndTraceTests) ... ok
test_sequential_does_not_use_seed (test_week2.Week2ConfigAndTraceTests) ... ok
test_unknown_workload_rejected (test_week2.Week2ConfigAndTraceTests) ... ok
test_arithmetic_metadata_duplicates_and_missing_rows_rejected (test_week2.Week2PipelineTests) ... ok
test_each_repetition_and_case_gets_new_cache (test_week2.Week2PipelineTests) ... ok
test_existing_run_is_not_overwritten (test_week2.Week2PipelineTests) ... ok
test_pending_run_has_headers_no_fake_metrics_and_full_plan (test_week2.Week2PipelineTests) ... ok
test_pipeline_csv_completeness_repetition_and_capacity (test_week2.Week2PipelineTests) ... ok
test_run_id_path_traversal_rejected (test_week2.Week2PipelineTests) ... ok
test_runtime_failure_is_recorded_not_a_success (test_week2.Week2PipelineTests) ... ok
test_same_trace_across_all_algorithms_and_capacities (test_week2.Week2PipelineTests) ... ok
test_saved_artifact_corruption_detected (test_week2.Week2PipelineTests) ... ok
test_smoke_only_uses_smoke_configuration (test_week2.Week2PipelineTests) ... ok
test_two_runs_produce_equal_metrics (test_week2.Week2PipelineTests) ... ok
test_all_invalid_count_types (test_workload_generators.WorkloadGeneratorTests) ... ok
test_all_invalid_count_values (test_workload_generators.WorkloadGeneratorTests) ... ok
test_all_lengths_and_id_ranges (test_workload_generators.WorkloadGeneratorTests) ... ok
test_hotspot_expected_concentration (test_workload_generators.WorkloadGeneratorTests) ... ok
test_hotspot_invalid_parameters (test_workload_generators.WorkloadGeneratorTests) ... ok
test_hotspot_probability_endpoints (test_workload_generators.WorkloadGeneratorTests) ... ok
test_hotspot_small_key_spaces_and_rounding (test_workload_generators.WorkloadGeneratorTests) ... ok
test_random_defaults_equal_explicit_seed_42 (test_workload_generators.WorkloadGeneratorTests) ... ok
test_random_distinct_seeds (test_workload_generators.WorkloadGeneratorTests) ... ok
test_random_explicit_seed_reproducibility (test_workload_generators.WorkloadGeneratorTests) ... ok
test_random_global_state_unchanged (test_workload_generators.WorkloadGeneratorTests) ... ok
test_random_invalid_seed_types (test_workload_generators.WorkloadGeneratorTests) ... ok
test_random_none_seed_supported (test_workload_generators.WorkloadGeneratorTests) ... ok
test_sequential_invalid_start (test_workload_generators.WorkloadGeneratorTests) ... ok
test_sequential_wrap_and_start (test_workload_generators.WorkloadGeneratorTests) ... ok
test_zipf_alpha_configuration (test_workload_generators.WorkloadGeneratorTests) ... ok
test_zipf_alpha_one_expected_rank_probabilities (test_workload_generators.WorkloadGeneratorTests) ... ok
test_zipf_invalid_alpha (test_workload_generators.WorkloadGeneratorTests) ... ok
test_different_seeds_produce_different_sequences (test_workloads.UniformRequestsTests) ... ok
test_empty_workload_still_validates_parameters (test_workloads.UniformRequestsTests) ... ok
test_global_random_state_is_preserved (test_workloads.UniformRequestsTests) ... ok
test_integer_seeds (test_workloads.UniformRequestsTests) ... ok
test_invalid_count_types (test_workloads.UniformRequestsTests) ... ok
test_invalid_seed_types (test_workloads.UniformRequestsTests) ... ok
test_keys_are_in_range (test_workloads.UniformRequestsTests) ... ok
test_length (test_workloads.UniformRequestsTests) ... ok
test_negative_request_count (test_workloads.UniformRequestsTests) ... ok
test_nonpositive_key_count (test_workloads.UniformRequestsTests) ... ok
test_same_seed_reproduces_sequence (test_workloads.UniformRequestsTests) ... ok
test_seed_is_optional (test_workloads.UniformRequestsTests) ... ok
test_single_key (test_workloads.UniformRequestsTests) ... ok

----------------------------------------------------------------------
Ran 86 tests in 0.696s

OK (skipped=3)

```

## Pre-upload review

Explicit project paths were staged. Secret-pattern scanning found no credential matches; no file exceeds 1 MB. Generated evidence bytes match the Git index. `.gitattributes` disables text conversion for result and example artifacts so their checksums survive checkout. The complete inventory is in `upload_file_manifest_2026-11-12.txt`. An initial local commit normalized line endings; the following fix restores original evidence bytes before any push.

## Target repository integration

Target: https://github.com/lzq2005/CS341-OS-Lab . Branch: `member2-week1-week2`. The remote initialization commit `e77b1b837a6b32861d37f23da6344232ae1b1275` is preserved as an ancestor. Its README directory descriptions, ignore rules and all placeholder files are retained. Remote main is not updated. A fresh temporary clone passed all 86 discovered unittests (83 passed, 3 skipped), both Week 2 artifact validations and byte-for-byte result checks. No member algorithm implementation is present or modified.
