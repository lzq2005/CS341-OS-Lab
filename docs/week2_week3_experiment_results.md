# Week 2 and Week 3 Experimental Results and Figures

## 1. Scope and Evidence

This chapter consolidates the Week 2 algorithm-comparison results and
the Week 3 parameter and ablation studies. It is intended to accompany
the project replication report and the consolidated figure-caption file.

The experiments evaluate the repository's Python cache-simulation
implementations on synthetic workloads. They do not, by themselves,
reproduce the paper's production-trace evaluation or its native
multithreaded throughput benchmarks.

### 1.1 Week 2 algorithm comparison

The accepted Week 2 full run is stored at:

`data/results/week2/week2_full_20261115_pr4_20a28b2/`

Its `performance_results.csv` contains 48 measured rows: 16 each for
FIFO, LRU, and S3-FIFO. The four workloads are Uniform, Hotspot,
Sequential, and Zipf; each is evaluated at capacities 100, 500, 1,000,
and 2,000. S3-FIFO uses `small_ratio = 0.10`.

The run used 100,000 requests per workload/capacity condition, a key
space of 10,000, and seed 42. The records are marked
`is_test_data=False`; the run validation reported 48 measurement rows,
zero pending measurements, completed performance evaluation, and
trace-reproducibility validation passing.

This is a single-seed experiment. Consequently, a reported standard
deviation of zero reflects the single observation available for each
condition; it does not demonstrate an absence of variation across random
seeds.

### 1.2 Week 3 parameter and ablation studies

The accepted Week 3 full run is stored at:

`data/results/week3/full_20261119T065312Z_d0838de2ebbd/`

The parameter study contains 144 configurations: four workloads, four
capacities, three Small Queue target ratios (5%, 10%, and 20%), and
three seed labels (42, 43, and 44). Each trace contains 100,000 requests
over a key space of 10,000 IDs. Uniform, Hotspot, and Zipf have three
distinct traces per condition. Sequential is a deterministic ascending
scan and has one distinct trace; changing the seed label does not create
a new Sequential trace.

The ablation table contains 192 records, but these are not 192 new
independent measurements. It comprises 144 new ablation measurements and
48 baseline records reused from the parameter sweep. The report and CSV
identify the measurement source. Reuse was checked against
configuration, trace digest, and outcome.

## 2. Week 2: Algorithm Performance Comparison

Week 2 compares FIFO, LRU, and S3-FIFO under the same synthetic workload
and capacity conditions. The full CSV is the source of record; the
`summary_results.csv` in `figures/week2_full_20261115/` is a plotting
summary, not an additional experiment.

The observed pattern depends on workload:

-   **Hotspot and Zipf:** S3-FIFO has a lower miss ratio than FIFO and
    LRU at all four tested capacities in the recorded run.
-   **Uniform:** S3-FIFO has a slight advantage at the first three
    capacities, while at capacity 2,000 its miss ratio is slightly
    higher than the other baselines.
-   **Sequential:** all three algorithms have a miss ratio of 1.0 in
    this workload. The repeated scan cycles through 10,000 keys, so a
    key is revisited only after a cycle much larger than the tested
    cache capacities.

These are observations from the specified synthetic traces and the
single seed used in Week 2. They should not be generalized to all
workloads or interpreted as a statistical comparison across seeds.

### 2.1 Week 2 figure captions and artifact paths

**Figure 1. Algorithm comparison by hit ratio.** Hit-ratio comparison of
FIFO, LRU, and S3-FIFO at a fixed cache capacity of 1,000 across the
evaluated synthetic workloads. The chart compares algorithms at this
specific capacity rather than aggregating across all capacities.\
`figures/week2_full_20261115/algorithm_comparison_hit_ratio.png`

**Figure 2. Algorithm comparison by miss ratio.** Miss-ratio comparison
of FIFO, LRU, and S3-FIFO at a fixed cache capacity of 1,000 across the
evaluated synthetic workloads. The chart compares algorithms at this
specific capacity rather than aggregating across all capacities.\
`figures/week2_full_20261115/algorithm_comparison_miss_ratio.png`

**Figure 3. Hit ratio versus cache capacity across four workloads.**
Four separate panels show hit ratio versus cache capacity for Uniform,
Hotspot, Sequential, and Zipf workloads. Each panel represents one
workload rather than an aggregate statistic across workloads.\
`figures/week2_full_20261115/hit_ratio_vs_size_all.png`

**Figure 4. Hit ratio versus cache capacity for Hotspot.** Hit-ratio
response to increasing cache capacity under the Hotspot workload.\
`figures/week2_full_20261115/hit_ratio_vs_size_hotspot.png`

**Figure 5. Hit ratio versus cache capacity for Sequential.** Hit-ratio
response to cache capacity under the repeated sequential-scan workload.\
`figures/week2_full_20261115/hit_ratio_vs_size_sequential.png`

**Figure 6. Hit ratio versus cache capacity for Uniform.** Hit-ratio
response to increasing cache capacity under uniformly distributed
requests.\
`figures/week2_full_20261115/hit_ratio_vs_size_uniform.png`

**Figure 7. Hit ratio versus cache capacity for Zipf.** Hit-ratio
response to increasing cache capacity under the Zipf workload with
exponent 1.0.\
`figures/week2_full_20261115/hit_ratio_vs_size_zipf.png`

**Figure 8. Miss ratio versus cache capacity across four workloads.**
Four separate panels show miss ratio versus cache capacity for Uniform,
Hotspot, Sequential, and Zipf workloads. Each panel represents one
workload rather than an aggregate statistic across workloads.\
`figures/week2_full_20261115/miss_ratio_vs_size_all.png`

**Figure 9. Miss ratio versus cache capacity for Hotspot.** Miss-ratio
response to increasing cache capacity under the Hotspot workload.\
`figures/week2_full_20261115/miss_ratio_vs_size_hotspot.png`

**Figure 10. Miss ratio versus cache capacity for Sequential.**
Miss-ratio response under the repeated sequential-scan workload; the
vertical axis is bounded to the valid ratio range from 0 to 1.\
`figures/week2_full_20261115/miss_ratio_vs_size_sequential.png`

**Figure 11. Miss ratio versus cache capacity for Uniform.** Miss-ratio
response to increasing cache capacity under uniformly distributed
requests.\
`figures/week2_full_20261115/miss_ratio_vs_size_uniform.png`

**Figure 12. Miss ratio versus cache capacity for Zipf.** Miss-ratio
response to increasing cache capacity under the Zipf workload with
exponent 1.0.\
`figures/week2_full_20261115/miss_ratio_vs_size_zipf.png`

## 3. Week 3: Small Queue Parameter Study

The parameter sweep evaluates the accepted Python `S3FIFO`
implementation with Small Queue target ratios of 5%, 10%, and 20%. For
capacity `C` and ratio `r`, the Small target is:

`max(1, min(C - 1, int(C * r)))`

The Main target is the remainder and also determines the Ghost-history
limit. Therefore, changing the ratio changes the Small target, Main
target, and Ghost-history length together. These are eviction targets;
Small and Main share the hard resident limit `C`, and instantaneous
queue occupancy may differ from the targets.

The 144 configurations were measured twice on fresh cache instances,
retaining one observation per configuration. The three stochastic seed
labels provide a descriptive estimate of variation; deterministic
verification replays do not increase the statistical sample size.

### 3.1 Parameter-study findings

-   **Hotspot and Zipf:** the 5% Small target has the lowest mean miss
    ratio at every tested capacity in this sweep.
-   **Hotspot at capacity 2,000:** the miss ratios are 30.781% for 5%,
    32.470% for 10%, and 35.442% for 20%. The 5% setting is 1.689
    percentage points below the 10% setting.
-   **Zipf at capacity 100:** the 5% setting reduces misses by 0.392
    percentage points relative to 10%; the 20% setting increases misses
    by 0.830 percentage points relative to 10%.
-   **Uniform:** the best ratio depends on capacity. The 20% setting
    performs best at capacities 100 and 2,000, while 5% performs best at
    500 and 1,000. The best-to-worst spread is small, at no more than
    0.046 percentage points.
-   **Sequential:** all settings have a 100% miss ratio at every tested
    capacity. The complete tie is consistent with the scan's 10,000-key
    cycle exceeding the tested cache residency and Ghost-history ranges.

The Hotspot workload directs 80% of requests to the first 20% of keys
(2,000 keys). At capacity 2,000, a 5% Small target leaves a Main target
of 1,900 slots, compared with 1,600 slots for a 20% Small target. Zipf
concentrates reuse on popular ranks while retaining a long tail. These
workload characteristics are consistent with the observed advantage of a
smaller Small target on the skewed workloads; the sweep measures the
combined effect of the queue targets and Ghost-history limit.

### 3.2 Week 3 parameter-study figures

**Figure 13. Miss ratio versus Small Queue target ratio.** Mean miss
ratio across the tested Small target ratios, workloads, and cache
capacities.\
`data/results/week3/full_20261119T065312Z_d0838de2ebbd/figures/parameter_miss_ratio_vs_small_ratio.png`

**Figure 14. Hit ratio versus Small Queue target ratio.** Mean hit ratio
across the tested Small target ratios, workloads, and cache capacities.\
`data/results/week3/full_20261119T065312Z_d0838de2ebbd/figures/parameter_hit_ratio_vs_small_ratio.png`

**Figure 15. Miss ratio versus cache capacity.** Miss-ratio comparison
across cache capacities for the tested Small Queue target ratios and
workloads.\
`data/results/week3/full_20261119T065312Z_d0838de2ebbd/figures/parameter_miss_ratio_vs_capacity.png`

**Figure 16. Workload sensitivity of the Small Queue parameter.**
Best-to-worst miss-ratio spread across the tested Small target ratios,
highlighting how parameter sensitivity differs by workload and
capacity.\
`data/results/week3/full_20261119T065312Z_d0838de2ebbd/figures/parameter_sensitivity.png`

## 4. Week 3: Ablation Study

All ablation policies use a 10% Small target. The baseline is the
accepted `S3FIFO` class. Each variant subclasses it and replaces one
eviction method; the variants retain the shared access method, input
validation, FIFO admission ordering, resident-hit definition, capped
counters, and hard total resident limit.

The three variants are:

-   **Without Ghost:** Small discards objects that do not qualify for
    promotion without retaining their IDs. Nonresident accesses use
    Small admission. Small promotion at two resident hits and Main
    decrement/reinsertion remain.
-   **Without Small-to-Main Promotion:** the oldest Small object moves
    to Ghost on eviction regardless of its hit count. Ghost hits still
    count as misses and admit directly to Main. Main
    decrement/reinsertion remain.
-   **Without Main Frequency Protection:** Main evicts its oldest object
    regardless of frequency. Small accesses still update counters and
    can trigger promotion at two hits; Ghost history and Ghost-to-Main
    admission remain.

These are local research variants of the repository's Python
implementation, not complete independent reimplementations of every
paper rule. Because a changed admission path can alter actual Small/Main
occupancy and resident-frequency distributions, the variants do not
isolate each mechanism at fixed occupancy and do not estimate
interactions among simultaneously removed mechanisms.

For a matched seed, let `b` be the baseline miss ratio and `v` the
ablation miss ratio. The signed difference is `100 * (v - b)` percentage
points. A positive value means the ablation has more misses. Relative
miss-ratio reduction is `100 * (b - v) / b` percent when `b > 0`; a
negative reduction likewise indicates more misses after ablation.

### 4.1 Ablation findings

-   **Without Ghost:** miss ratio increases by 1.040--2.172 percentage
    points across Zipf capacities. For Hotspot at capacities 100--1,000,
    the increase is 0.581--1.291 points. Hotspot at capacity 2,000 is an
    exception: miss ratio improves from 32.470% to 30.870% across all
    three seeds. Diagnostic mean Small occupancy is 286.3 in the
    baseline and 452.1 without Ghost; mean hot-set residency is 1,683.8
    and 1,724.1, respectively. These snapshots are descriptive and do
    not establish that occupancy change alone caused the result.
-   **Without Small-to-Main Promotion:** the effect is comparatively
    small at capacity 100 and reaches +0.542 points for Hotspot and
    +0.484 points for Zipf at capacity 2,000.
-   **Without Main Frequency Protection:** this produces the largest
    miss-ratio increase at every Zipf capacity, ranging from 3.478 to
    4.651 points. The largest overall degradation occurs for Hotspot at
    capacity 2,000: the baseline is 32.470%, while the ablation is
    41.830%, a +9.360-point change. At Hotspot capacities 100 and 500,
    removing Ghost produces the largest adverse change.
-   Mean Uniform changes across all ablations remain within 0.078
    percentage points in absolute magnitude; Sequential shows no change.

The results indicate workload- and capacity-dependent contributions.
Main frequency protection has the largest observed contribution for Zipf
and for Hotspot at capacities 1,000 and 2,000. Ghost admission is
beneficial in most tested skewed conditions but has a reproducible
reversal for Hotspot at capacity 2,000. Removing direct Small-to-Main
promotion has a smaller observed effect while Ghost admission remains
available.

### 4.2 Week 3 ablation figures

**Figure 17. Baseline S3-FIFO versus the policy without Ghost.** Paired
miss-ratio comparison showing the workload- and capacity-dependent
effect of removing Ghost history and Ghost-to-Main admission.\
`data/results/week3/full_20261119T065312Z_d0838de2ebbd/figures/ablation_without_ghost.png`

**Figure 18. Baseline S3-FIFO versus the policy without Small-to-Main
promotion.** Paired miss-ratio comparison after disabling
frequency-based promotion from Small to Main.\
`data/results/week3/full_20261119T065312Z_d0838de2ebbd/figures/ablation_without_promotion.png`

**Figure 19. Baseline S3-FIFO versus the policy without Main frequency
protection.** Paired miss-ratio comparison after changing Main eviction
to oldest-first regardless of frequency.\
`data/results/week3/full_20261119T065312Z_d0838de2ebbd/figures/ablation_without_main_frequency_protection.png`

**Figure 20. Ablation effects across workloads and capacities.** The
figure reports Variant − Original miss-ratio differences for the three
ablation variants, measured in percentage points (pp). Positive values
indicate a higher miss ratio and therefore performance degradation;
negative values indicate an improvement.\

## 5. Limitations and Interpretation

The Week 2 algorithm comparison uses one seed (42). Its standard
deviation cannot estimate between-seed variability. Week 3 uses three
distinct traces for Uniform, Hotspot, and Zipf, but Sequential has one
deterministic trace; repeated labels or deterministic replays do not
create independent inputs. The Week 3 report provides descriptive means
and sample standard deviations and does not report significance tests.
Small differences, particularly for Uniform, should therefore be
interpreted cautiously.

All results are hit/miss-ratio measurements from a single-process Python
simulation in which each object occupies one slot. The workloads are
synthetic. The study does not include the paper's production traces from
14 datasets, nor does it measure native multithreaded throughput or
speedup. The ablation variants are controlled changes to the repository
implementation and inherit its queue-management behavior; they should
not be presented as isolated causal estimates independent of occupancy
and admission-path changes.

## 6. Reproducibility and Data Locations

### Week 2

-   Full measurements:
    `data/results/week2/week2_full_20261115_pr4_20a28b2/performance_results.csv`
-   Experiment configuration:
    `data/results/week2/week2_full_20261115_pr4_20a28b2/experiment_config.json`
-   Validation:
    `data/results/week2/week2_full_20261115_pr4_20a28b2/validation.json`
-   Plot summary: `figures/week2_full_20261115/summary_results.csv`
-   Plot-generation script: `src/plot_results.py`

### Week 3

-   Parameter measurements:
    `data/results/week3/full_20261119T065312Z_d0838de2ebbd/parameter_results.csv`
-   Parameter summary:
    `data/results/week3/full_20261119T065312Z_d0838de2ebbd/parameter_summary.csv`
-   Parameter validation:
    `data/results/week3/full_20261119T065312Z_d0838de2ebbd/parameter_validation.json`
-   Ablation measurements:
    `data/results/week3/full_20261119T065312Z_d0838de2ebbd/ablation_results.csv`
-   Ablation summary:
    `data/results/week3/full_20261119T065312Z_d0838de2ebbd/ablation_summary.csv`
-   Ablation validation:
    `data/results/week3/full_20261119T065312Z_d0838de2ebbd/ablation_validation.json`
-   Run manifest:
    `data/results/week3/full_20261119T065312Z_d0838de2ebbd/run_manifest.json`
-   Trace manifest:
    `data/results/week3/full_20261119T065312Z_d0838de2ebbd/trace_manifest.json`

The Week 3 report records 153 passing tests (137 existing tests and 16
Week 3 tests). The accepted full run records 288 new configurations
across the parameter and ablation studies and 288 deterministic
verification replays. Replays support reproducibility checks; they do
not increase the number of independent experimental conditions or random
traces.

## 7. Consolidated Takeaway

Across the tested synthetic workloads, S3-FIFO performs particularly
well relative to FIFO and LRU on Hotspot and Zipf in the Week 2
single-seed comparison. Week 3 shows that a smaller Small target is
favorable on the tested skewed workloads, while the preferred Uniform
setting changes with capacity and Sequential remains a complete miss
workload. The ablations suggest that Main frequency protection is
especially important for Zipf and large Hotspot caches, while the
contribution of Ghost depends on workload and capacity. These findings
characterize the tested Python simulation and should be interpreted
within its synthetic-workload, seed-count, and implementation
limitations.
