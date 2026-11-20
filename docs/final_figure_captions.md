# Figure Captions for the Replication Report

This document provides a consistent English caption set for the Week 2
baseline evaluation and Week 3 parameter-sensitivity and ablation
experiments.

## Week 2 --- Baseline algorithm comparison

**Figure 1. Hit ratio comparison across cache algorithms.**\
Hit ratios of FIFO, LRU, and S3-FIFO across the evaluated synthetic
workloads and cache capacities. The results summarize the measured
baseline configurations in the Week 2 full run.

**Figure 2. Miss ratio comparison across cache algorithms.**\
Miss ratios of FIFO, LRU, and S3-FIFO across the evaluated synthetic
workloads and cache capacities. Lower values indicate fewer cache
misses.

**Figure 3. Hit ratio versus cache capacity under the aggregate workload
view.**\
Hit ratio as cache capacity increases, with results aggregated across
the evaluated workload set. This view highlights the overall capacity
trend while retaining the workload mix used in the experiment.

**Figure 4. Hit ratio versus cache capacity for the Hotspot workload.**\
Hit ratio of each algorithm at the tested capacities under the Hotspot
workload, in which requests are concentrated on a subset of the key
space.

**Figure 5. Hit ratio versus cache capacity for the Sequential
workload.**\
Hit ratio of each algorithm at the tested capacities under the
Sequential workload. The scan repeatedly traverses the key space,
producing little or no temporal reuse within the tested cache sizes.

**Figure 6. Hit ratio versus cache capacity for the Uniform workload.**\
Hit ratio of each algorithm at the tested capacities under uniformly
distributed requests over the configured key space.

**Figure 7. Hit ratio versus cache capacity for the Zipf workload.**\
Hit ratio of each algorithm at the tested capacities under the Zipf
workload, which assigns higher request probability to more popular keys.

**Figure 8. Miss ratio versus cache capacity under the aggregate
workload view.**\
Miss ratio as cache capacity increases, with results aggregated across
the evaluated workload set. Lower values indicate better hit/miss
performance.

**Figure 9. Miss ratio versus cache capacity for the Hotspot
workload.**\
Miss ratio of each algorithm at the tested capacities under the Hotspot
workload. The workload concentrates requests on a fixed hot subset of
keys.

**Figure 10. Miss ratio versus cache capacity for the Sequential
workload.**\
Miss ratio of each algorithm at the tested capacities under the
Sequential workload. The y-axis is bounded to the valid miss-ratio
interval from 0 to 1.

**Figure 11. Miss ratio versus cache capacity for the Uniform
workload.**\
Miss ratio of each algorithm at the tested capacities under uniformly
distributed requests over the configured key space.

**Figure 12. Miss ratio versus cache capacity for the Zipf workload.**\
Miss ratio of each algorithm at the tested capacities under the Zipf
workload, which models skewed popularity and a long tail of less
frequently requested keys.

**Week 2 data note.**\
These figures are based on the Week 2 synthetic-workload run
`week2_full_20261115_pr4_20a28b2` (48 measured records). Each
workload--capacity--algorithm configuration was measured with one seed
(seed 42). Therefore, the reported standard deviation of zero reflects
the single-seed setup and must not be interpreted as evidence of zero
variation across independent seeds. These experiments do not constitute
evaluation on production traces or validation against the official
reference implementation.

## Week 3 --- Parameter sensitivity

**Figure 13. Miss ratio versus Small Queue target ratio.**\
Miss ratio for S3-FIFO at Small Queue target ratios of 5%, 10%, and 20%,
shown across the evaluated workloads and cache capacities. Changing the
target ratio also changes the corresponding Main Queue target and
Ghost-history limit.

**Figure 14. Hit ratio versus Small Queue target ratio.**\
Hit ratio for S3-FIFO at Small Queue target ratios of 5%, 10%, and 20%,
across the evaluated workloads and cache capacities. The Small Queue
target is a policy target rather than a guarantee of instantaneous queue
occupancy.

**Figure 15. Miss ratio versus cache capacity.**\
Miss ratio across cache capacities for the parameter configurations
evaluated in Week 3. The comparison shows how capacity and Small Queue
target settings jointly affect workload-specific cache performance.

**Figure 16. Parameter sensitivity across workloads and capacities.**\
Summary of the sensitivity of miss ratio to the Small Queue target ratio
across the evaluated workloads and cache capacities. The results show
that the preferred target ratio depends on workload and capacity rather
than following one universal setting.

## Week 3 --- Ablation study

**Figure 17. Ablation without Ghost history.**\
Miss-ratio impact of disabling Ghost history while retaining the other
S3-FIFO mechanisms. The effect varies by workload and capacity; in
particular, the Hotspot result at capacity 2,000 is an exception to the
general degradation observed in several other conditions.

**Figure 18. Ablation without Small-to-Main promotion.**\
Miss-ratio impact of removing frequency-based promotion from the Small
Queue to the Main Queue. Ghost-based admission and the remaining
queue-management behavior are retained.

**Figure 19. Ablation without Main Queue frequency protection.**\
Miss-ratio impact of removing frequency protection from Main Queue
eviction. This ablation produces substantial degradation for Zipf and
for Hotspot at larger capacities in the reported experiments.

**Figure 20. Ablation comparison across workloads.**\
Comparison of the three ablation variants across the evaluated
workloads. The results indicate that the contribution of each mechanism
depends on workload characteristics and cache capacity.

**Week 3 data and interpretation note.**\
The Week 3 full run is `full_20261119T065312Z_d0838de2ebbd`. The
parameter study contains 144 measured configurations. The ablation CSV
contains 192 records: 144 newly measured ablation configurations plus 48
baseline records reused from the parameter study after matching
configuration, trace digest, and outcomes. The stochastic workloads use
three seed labels (42, 43, and 44); the Sequential workload uses one
distinct deterministic trace, so its zero standard deviation does not
represent three independent traces. The reported ablations are research
variants of the repository's Python implementation and should not be
interpreted as isolated fixed-occupancy interventions or as a
reproduction of native multithreaded throughput.

## Figure file locations

### Week 2

-   Figures 1--12: `figures/week2_full_20261115/`
-   Supporting summary:
    `figures/week2_full_20261115/summary_results.csv`
-   Run data: `data/results/week2/week2_full_20261115_pr4_20a28b2/`

### Week 3

-   Figures 13--20:
    `data/results/week3/full_20261119T065312Z_d0838de2ebbd/figures/`
-   Parameter results:
    `data/results/week3/full_20261119T065312Z_d0838de2ebbd/parameter_results.csv`
-   Ablation results:
    `data/results/week3/full_20261119T065312Z_d0838de2ebbd/ablation_results.csv`
-   Detailed experiment report: `docs/week3_member2_report.md`
