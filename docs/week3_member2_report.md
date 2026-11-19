# CS341 Operating Systems Laboratory — Member 2 Week 3

## 1. Objectives

This study evaluates how the Small Queue target affects the hit and miss ratios of the accepted Python S3-FIFO implementation. Three paired ablations probe the roles of Ghost admission, frequency-based promotion from Small to Main, and frequency protection in Main. The implementation follows the queue design and admission rules described by Yang et al. in §4.1 and Algorithm 1. [SOSP 2023 paper](https://doi.org/10.1145/3600006.3613147)

## 2. Experimental Setup

The simulator processes a sequence of requests in one Python process. Each cached object occupies one slot. Every measurement starts with empty queues and includes all requests from the first access onward. The full experiment used 100,000 requests per trace, a key space of 10,000 IDs, capacities of 100, 500, 1,000 and 2,000 objects, and seed labels 42, 43 and 44. The configuration and runtime versions are recorded in the [full run manifest](../data/results/week3/full_20261119T065312Z_d0838de2ebbd/run_manifest.json).

| Workload | Request generation | Distinct traces per condition |
| --- | --- | ---: |
| Uniform | Independent uniform draws over all 10,000 IDs | 3 |
| Hotspot | 80% of requests target the first 20% of IDs. Draws are uniform within each partition. | 3 |
| Sequential | Repeated ascending scans over 10,000 IDs, starting at zero | 1 |
| Zipf | Rank-weighted draws with exponent 1.0 | 3 |

The workload generators are reused directly from Week 2. Each workload and seed produces one immutable trace shared by every policy, ratio and capacity in that condition. The trace SHA-256 is computed over the compact UTF-8 JSON encoding of the ordered request IDs. The [trace manifest](../data/results/week3/full_20261119T065312Z_d0838de2ebbd/trace_manifest.json) records the generator settings, digest and number of observed unique IDs.

A request is a hit when its object is already resident in Small or Main. A Ghost match reloads an object and counts as a miss. Hit and miss ratios divide the corresponding counts by the number of requests. Tables and figures report the arithmetic mean and sample SD over the three seed labels. Sequential ignores the seed and has one distinct input. Its zero SD records identical results across repeated labels.

## 3. Parameter Study Methodology

The parameter sweep instantiated the unmodified `S3FIFO` class at Small target ratios of 5%, 10% and 20%. For cache capacity `C` and ratio `r`, the Small target is `max(1, min(C - 1, int(C * r)))`. The Main target is the remainder and also sets the Ghost history limit. The three ratios therefore change the probationary target, the Main target and the length of the Ghost history together. The targets guide eviction. Small and Main share the hard resident limit `C`, and their instantaneous occupancies can differ from the targets.

The full sweep measured all 144 configurations twice on fresh cache instances and retained one observation per configuration. The seed-42, 10% measurements matched all 16 workload–capacity configurations in both official Week 2 tables by request count, key space, hit and miss counts, both ratios, algorithm and workload parameters, and trace SHA-256. [Raw measurements](../data/results/week3/full_20261119T065312Z_d0838de2ebbd/parameter_results.csv), [summary](../data/results/week3/full_20261119T065312Z_d0838de2ebbd/parameter_summary.csv), [validation](../data/results/week3/full_20261119T065312Z_d0838de2ebbd/parameter_validation.json), [Week 2 evidence](../data/results/week2/week2_full_20261115_pr4_20a28b2/)

## 4. Parameter Study Results

Miss ratio is shown as mean ± sample SD in percent. Bold indicates the lowest observed mean in a row with a unique minimum.

| Workload | Capacity | Small 5% | Small 10% | Small 20% | Lowest mean |
| --- | ---: | ---: | ---: | ---: | ---: |
| Uniform | 100 | 98.979 ± 0.019 | 98.988 ± 0.022 | **98.976 ± 0.015** | 20% |
| Uniform | 500 | **95.034 ± 0.038** | 95.051 ± 0.011 | 95.070 ± 0.059 | 5% |
| Uniform | 1,000 | **90.029 ± 0.028** | 90.042 ± 0.039 | 90.035 ± 0.061 | 5% |
| Uniform | 2,000 | 80.265 ± 0.200 | 80.257 ± 0.192 | **80.219 ± 0.207** | 20% |
| Hotspot | 100 | **96.041 ± 0.058** | 96.086 ± 0.054 | 96.165 ± 0.045 | 5% |
| Hotspot | 500 | **80.629 ± 0.109** | 80.922 ± 0.126 | 81.394 ± 0.115 | 5% |
| Hotspot | 1,000 | **62.402 ± 0.328** | 63.042 ± 0.280 | 64.220 ± 0.201 | 5% |
| Hotspot | 2,000 | **30.781 ± 0.355** | 32.470 ± 0.344 | 35.442 ± 0.354 | 5% |
| Sequential | 100 | 100.000 ± 0.000 | 100.000 ± 0.000 | 100.000 ± 0.000 | Tie |
| Sequential | 500 | 100.000 ± 0.000 | 100.000 ± 0.000 | 100.000 ± 0.000 | Tie |
| Sequential | 1,000 | 100.000 ± 0.000 | 100.000 ± 0.000 | 100.000 ± 0.000 | Tie |
| Sequential | 2,000 | 100.000 ± 0.000 | 100.000 ± 0.000 | 100.000 ± 0.000 | Tie |
| Zipf | 100 | **49.228 ± 0.225** | 49.620 ± 0.215 | 50.451 ± 0.238 | 5% |
| Zipf | 500 | **33.723 ± 0.131** | 34.011 ± 0.156 | 34.697 ± 0.143 | 5% |
| Zipf | 1,000 | **27.276 ± 0.219** | 27.497 ± 0.184 | 27.998 ± 0.141 | 5% |
| Zipf | 2,000 | **20.896 ± 0.163** | 21.045 ± 0.184 | 21.360 ± 0.162 | 5% |

The 5% target had the lowest mean miss ratio at every Hotspot and Zipf capacity. At Hotspot capacity 2,000, increasing the target from 10% to 20% increased the mean miss ratio from 32.470% to 35.442%, or **2.972 percentage points**. Reducing it from 10% to 5% lowered the miss ratio to 30.781%, a 1.689-point improvement and a 5.203% mean paired relative reduction. At Zipf capacity 100, 5% reduced misses by 0.392 points relative to 10% and 20% increased them by 0.830 points.

Capacity changed the observed winner for Uniform. The 20% target had the lowest mean at capacities 100 and 2,000, while 5% led at 500 and 1,000. The largest best-to-worst spread for Uniform was 0.046 points. The 10% target shared the minimum only on Sequential, where every configuration missed on every request. Each key reappears after a full 10,000-key cycle, beyond both its Small residency and Ghost history under these capacities.

The three stochastic generators explain why the same partition can behave differently. Uniform gives equal probability to every key, limiting the advantage of keeping any particular object resident. Hotspot places most requests in a 2,000-key set. At capacity 2,000, a 5% target leaves 1,900 target slots in Main and a 20% target leaves 1,600. The larger main target can retain more of the hot set, consistent with the widening Hotspot spread. Zipf concentrates reuse on a smaller set of popular ranks and has a long tail of infrequent keys. Faster turnover of that tail and a larger Main target are consistent with the 5% advantage, whose best-to-worst spread decreased from 1.223 points at capacity 100 to 0.464 at capacity 2,000. The sweep measures the aggregate response to the configured partition and history length.

[Figure 1. Miss ratio vs. Small Queue ratio](../data/results/week3/full_20261119T065312Z_d0838de2ebbd/figures/parameter_miss_ratio_vs_small_ratio.png) · [Figure 2. Hit ratio vs. Small Queue ratio](../data/results/week3/full_20261119T065312Z_d0838de2ebbd/figures/parameter_hit_ratio_vs_small_ratio.png) · [Figure 3. Miss ratio vs. capacity](../data/results/week3/full_20261119T065312Z_d0838de2ebbd/figures/parameter_miss_ratio_vs_capacity.png)

![Figure 4. Workload sensitivity, measured by the best-to-worst miss ratio spread.](../data/results/week3/full_20261119T065312Z_d0838de2ebbd/figures/parameter_sensitivity.png)

## 5. Ablation Study Methodology

All policies used the 10% Small target. The baseline directly instantiated the accepted `S3FIFO`. Each study variant subclasses it and replaces one eviction method. All variants inherit the same access method, input checks, FIFO ordering on admission, resident hit definition, capped counters, and hard total resident limit. With Small target `S`, the Main target is `C - S` and Ghost stores at most `C - S` identifiers wherever it is enabled. When Ghost is disabled its effective size is zero.

| Policy | Change from original S3-FIFO | Rules retained |
| --- | --- | --- |
| Without Ghost | Small discards objects that do not qualify for promotion without retaining their IDs. Every nonresident access uses Small admission. | Small promotion at two resident hits, frequency reset on promotion, and Main decrement and reinsertion |
| Without Small-to-Main Promotion | The oldest Small object moves to Ghost on Small eviction regardless of its hit count. | Ghost hit still counts as a miss and admits directly to Main. Main decrement and reinsertion remain active. |
| Without Main Frequency Protection | Main evicts its oldest object regardless of frequency. | Small accesses still update counters and can trigger promotion at two hits. Ghost history and Ghost-to-Main admission remain active. |

These are research variants of the repository's Python implementation. They differ from the paper's S3-FIFO specification by omitting the indicated rule while inheriting the repository's queue management. The [Member 1 implementation notes](member1_s3fifo.md) describe additional differences between this Python baseline and the authors' byte-capacity implementation.

The variants share the specified cache capacity and targets, but a changed admission path can change actual Small and Main occupancy and the frequency distribution of residents. In particular, Without Ghost removes both history and direct Ghost-to-Main admission. Without Promotion increases the set of evicted Small objects eligible for Ghost admission. The experiment measures the resulting policy changes within this queue design. It cannot isolate the effect of a mechanism at fixed occupancy or estimate interactions from simultaneous removals.

The full ablation table has 192 records. It contains 144 new measurements with a fresh-cache verification replay for each and 48 baseline records reused from the parameter sweep. Reuse was checked by requiring an exact match on configuration, trace digest and outcome, and is identified in `measurement_source`. [Raw measurements](../data/results/week3/full_20261119T065312Z_d0838de2ebbd/ablation_results.csv), [summary](../data/results/week3/full_20261119T065312Z_d0838de2ebbd/ablation_summary.csv), [validation](../data/results/week3/full_20261119T065312Z_d0838de2ebbd/ablation_validation.json)

## 6. Ablation Study Results

For a matched seed, let `b` denote the baseline miss ratio and `v` the comparison miss ratio. The signed absolute-scale difference is `100 × (v - b)` percentage points. The unsigned magnitude is `100 × |v - b|`. Relative miss ratio reduction is `100 × (b - v) / b` percent when `b > 0`. The summaries average paired values and report their sample SDs. In the CSV, relative reductions are stored as fractions. The parameter summary uses the 10% configuration as its baseline.

The original column reports mean miss ratio ± sample SD in percent. Each ablation column reports mean paired difference ± sample SD in percentage points, followed by the mean relative reduction in parentheses. Positive differences and negative reductions indicate more misses after ablation.

| Workload | Capacity | Original (%) | Without Ghost | Without Small-to-Main Promotion | Without Main Frequency Protection |
| --- | ---: | ---: | ---: | ---: | ---: |
| Uniform | 100 | 98.988 ± 0.022 | +0.041 ± 0.051 (-0.041%) | 0.000 ± 0.000 (0.000%) | +0.002 ± 0.020 (-0.002%) |
| Uniform | 500 | 95.051 ± 0.011 | -0.016 ± 0.023 (+0.017%) | +0.001 ± 0.006 (-0.001%) | -0.029 ± 0.025 (+0.031%) |
| Uniform | 1,000 | 90.042 ± 0.039 | +0.078 ± 0.032 (-0.087%) | -0.015 ± 0.013 (+0.017%) | -0.030 ± 0.028 (+0.033%) |
| Uniform | 2,000 | 80.257 ± 0.192 | +0.059 ± 0.193 (-0.074%) | -0.004 ± 0.025 (+0.005%) | -0.049 ± 0.057 (+0.061%) |
| Hotspot | 100 | 96.086 ± 0.054 | +0.581 ± 0.105 (-0.604%) | -0.003 ± 0.006 (+0.003%) | +0.054 ± 0.072 (-0.056%) |
| Hotspot | 500 | 80.922 ± 0.126 | +1.291 ± 0.157 (-1.595%) | 0.000 ± 0.001 (0.000%) | +0.315 ± 0.089 (-0.389%) |
| Hotspot | 1,000 | 63.042 ± 0.280 | +0.898 ± 0.147 (-1.425%) | +0.073 ± 0.034 (-0.115%) | +1.087 ± 0.038 (-1.725%) |
| Hotspot | 2,000 | 32.470 ± 0.344 | -1.600 ± 0.125 (+4.926%) | +0.542 ± 0.054 (-1.669%) | +9.360 ± 0.107 (-28.828%) |
| Sequential | 100 | 100.000 ± 0.000 | 0.000 ± 0.000 (0.000%) | 0.000 ± 0.000 (0.000%) | 0.000 ± 0.000 (0.000%) |
| Sequential | 500 | 100.000 ± 0.000 | 0.000 ± 0.000 (0.000%) | 0.000 ± 0.000 (0.000%) | 0.000 ± 0.000 (0.000%) |
| Sequential | 1,000 | 100.000 ± 0.000 | 0.000 ± 0.000 (0.000%) | 0.000 ± 0.000 (0.000%) | 0.000 ± 0.000 (0.000%) |
| Sequential | 2,000 | 100.000 ± 0.000 | 0.000 ± 0.000 (0.000%) | 0.000 ± 0.000 (0.000%) | 0.000 ± 0.000 (0.000%) |
| Zipf | 100 | 49.620 ± 0.215 | +2.032 ± 0.524 (-4.099%) | +0.021 ± 0.010 (-0.043%) | +4.651 ± 0.044 (-9.373%) |
| Zipf | 500 | 34.011 ± 0.156 | +2.172 ± 0.175 (-6.387%) | +0.092 ± 0.010 (-0.272%) | +4.537 ± 0.040 (-13.340%) |
| Zipf | 1,000 | 27.497 ± 0.184 | +1.810 ± 0.156 (-6.584%) | +0.228 ± 0.016 (-0.828%) | +4.143 ± 0.097 (-15.066%) |
| Zipf | 2,000 | 21.045 ± 0.184 | +1.040 ± 0.042 (-4.940%) | +0.484 ± 0.006 (-2.300%) | +3.478 ± 0.062 (-16.527%) |

**Without Ghost.** Removing Ghost raised the mean miss ratio by 1.040–2.172 points across Zipf capacities and by 0.581–1.291 points for Hotspot at capacities 100–1,000. At Hotspot capacity 2,000, it improved the mean from 32.470% to 30.870% and reduced misses for all three seeds. A diagnostic replay of that cell, sampled after requests 1,000, 2,000, …, 100,000 on each seed, recorded mean Small occupancy of 286.3 objects in the original and 452.1 without Ghost. Mean hot-set residency increased from 1,683.8 to 1,724.1 objects. These snapshots show that the policies used their slots differently. They are descriptive samples from the same traces and do not establish whether the occupancy shift alone explains the miss ratio.

**Without Small-to-Main Promotion.** The effect was small at capacity 100 and reached +0.542 points for Hotspot and +0.484 for Zipf at capacity 2,000. The remaining Ghost admission path is one plausible reason that removing direct promotion had limited impact in these conditions.

**Without Main Frequency Protection.** This produced the largest miss ratio increase at every Zipf capacity, 3.478–4.651 points. It also produced the largest degradation overall at Hotspot capacity 2,000, from 32.470% to 41.830% or **+9.360 points**. Protecting reused residents in Main is consistent with these effects on workloads with concentrated reuse. At Hotspot capacities 100 and 500, Ghost removal produced the largest adverse change. Mean Uniform changes across all ablations stayed within 0.078 points in absolute magnitude, and Sequential showed no change.

[Figure 5. Original vs. Without Ghost](../data/results/week3/full_20261119T065312Z_d0838de2ebbd/figures/ablation_without_ghost.png) · [Figure 6. Original vs. Without Small-to-Main Promotion](../data/results/week3/full_20261119T065312Z_d0838de2ebbd/figures/ablation_without_promotion.png) · [Figure 7. Original vs. Without Main Frequency Protection](../data/results/week3/full_20261119T065312Z_d0838de2ebbd/figures/ablation_without_main_frequency_protection.png)

![Figure 8. Paired miss ratio change across workloads and capacities.](../data/results/week3/full_20261119T065312Z_d0838de2ebbd/figures/ablation_workload_comparison.png)

## 7. Key Findings

- The Small target mattered most for Hotspot at capacity 2,000. The three ratios spanned 4.661 percentage points there, compared with at most 0.046 points for Uniform.
- The direction of the Ghost ablation depended on capacity and workload. Hotspot at capacity 2,000 is the clearest exception to the benefit observed at smaller Hotspot capacities and across Zipf.
- Main frequency protection had the largest observed contribution for Zipf and for Hotspot at capacities 1,000 and 2,000. Direct Small-to-Main promotion had a smaller observed effect while Ghost admission was available.

## 8. Limitations

The three stochastic seeds provide a descriptive estimate of variability under these generators. Deterministic replays validate reproducibility and do not increase sample size. The study did not perform a significance test. The small Uniform rankings should be interpreted with their observed spread and paired differences.

This experiment measures hit and miss ratios in a single-process, equal-size Python cache simulation. The paper evaluated production traces from 14 datasets and ran separate multithreaded native throughput benchmarks. This study uses only synthetic traces and records no native throughput or speedup. The ablations are local research variants. [Yang et al., §§4–5](https://doi.org/10.1145/3600006.3613147)

## 9. Reproducibility Instructions

Run from the repository root using Python 3.10 or later. The recorded environment used Python 3.10.11 and Matplotlib 3.9.4. On Windows, activate a virtual environment using the supported version or use `py -3.10` in place of `python`.

```bash
python -m pip install -r requirements-week3.txt
python -B -m unittest discover -s tests -v
python -B -m src.week3 --phase smoke
python -B -m src.week3 --phase full
```

All 153 tests passed, including the 137 existing tests and 16 Week 3 tests. Smoke covered all ratios and variants with 1,000 requests, 100 keys, and capacities of 10 and 20. Smoke produced 72 parameter rows and 96 ablation rows, including 24 reused baseline observations. [Smoke run manifest](../data/results/week3/smoke_20261119T065311Z_5abc79ef04c7/run_manifest.json)

Each invocation creates a unique subdirectory of `data/results/week3/`. A successful `run_manifest.json` records the configuration, source and artifact SHA-256 digests, runtime environment, distinct measurements and verification replays. Source digests cover the checkout bytes used during execution, including platform-specific line endings. On failure, the runner saves a traceback to `failure.log` under that run ID. The accepted full run records 288 new configurations across both studies and 288 deterministic verification replays. When comparing repeated runs, exclude `run_id` from raw rows and compare the per-condition measurements, summary fields and trace hashes.

## 10. Conclusion

Within the evaluated grid, a 5% Small target minimized mean misses on both skewed generators. The capacity-dependent Uniform ranking and the complete tie on Sequential limit the scope of that result. Paired ablations showed the greatest degradation from removing Main frequency protection on Zipf and on the largest Hotspot cache. Ghost supported hit rate on most skewed conditions, with a reproducible reversal on Hotspot at capacity 2,000. The measured trade-offs depend on the workload, capacity and inherited queue rules.
