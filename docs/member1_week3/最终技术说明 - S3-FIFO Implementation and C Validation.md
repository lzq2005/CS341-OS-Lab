# S3-FIFO Implementation and Validation Against the Authors' C Simulator

Member 1 · 19 November 2026

## Implementation

We implemented S3-FIFO in Python using three `OrderedDict` queues. Small and Main store resident object IDs with access counters. Ghost stores recently evicted Small IDs. The cache exposes `S3FIFO(capacity, small_ratio=0.10)` and `access(key) -> bool`. A hit requires the object to be resident before the request. A Ghost match reloads data into Main and counts as a miss. [Accepted implementation](https://github.com/lzq2005/CS341-OS-Lab/blob/e4d25e89054be5db8ea9e913b49f3ddbe14f8f4e/src/algorithms/s3fifo.py)

Capacity is measured in equal-sized objects. For capacity `C >= 2` and ratio `r`, the Small target is `max(1, min(C - 1, int(C * r)))`. The Main target and Ghost limit are both `C - small_target`. Small and Main share the resident limit, so Small can use free slots during cold start. The two targets guide eviction.

On a resident hit, the counter increases to at most three and the FIFO position stays unchanged. On a miss, the implementation records and removes any Ghost match before making space. The object then enters Main on a Ghost match or Small otherwise, with a zero counter. When Small is selected for eviction, an object with at least two resident hits moves to Main and its counter resets. Other candidates leave their IDs in Ghost. Main eviction decrements and reinserts candidates with positive counters until a zero-counter candidate is removed. These rules implement the reuse filter and frequency protection described in the paper. [Design and Algorithm 1](https://jasony.me/publication/sosp23-s3fifo.pdf#page=6)

## Correctness Evidence

The 13 S3-FIFO test methods cover saturated counters, FIFO ordering on hits, promotion, Ghost expiry and admission, Main reinsertion, invalid inputs, minimum capacity, detached state snapshots, and randomized capacity and queue-separation invariants. The framework also accepts the implementation as READY. When the three algorithms were integrated, all 137 repository tests passed. [S3-FIFO tests](https://github.com/lzq2005/CS341-OS-Lab/blob/e4d25e89054be5db8ea9e913b49f3ddbe14f8f4e/tests/test_s3fifo.py) · [Week 2 acceptance](https://github.com/lzq2005/CS341-OS-Lab/blob/e4d25e89054be5db8ea9e913b49f3ddbe14f8f4e/docs/acceptance/20261115_member3_week2/report.md)

For a hand-checkable example, capacity four and Small ratio 25% process `0,0,0,1,2,3,4,1,1`. Request 4 promotes object 0, resets its counter, and evicts object 1 to Ghost. The next request for 1 misses and loads it into Main. The final request hits. The complete sequence produces three hits and six misses. [Queue snapshots](https://github.com/lzq2005/CS341-OS-Lab/blob/e4d25e89054be5db8ea9e913b49f3ddbe14f8f4e/docs/member1_week2_validation.md)

## Authors' C Simulator Comparison

On 14 November, we compiled the authors' libCacheSim at revision `6bc49d9630572721b41cd08adfa982775f3cb1de` in Ubuntu. The logs record GCC/G++ 15.2.0 and GLib 2.88.0. The input contains the first 10,000 requests from the bundled `twitter_cluster52.csv`, preserving timestamps, object IDs and order. Object sizes are set to one. Capacities 100 and 500, combined with Small ratios 5%, 10% and 20%, produce six conditions. Both implementations start empty and count every request, with zero warmup. [Build and run evidence](https://github.com/lzq2005/CS341-OS-Lab/tree/e4d25e89054be5db8ea9e913b49f3ddbe14f8f4e/experiments/member1-week2-libcachesim/evidence)

| Capacity | Small ratio | Python miss ratio | C miss ratio | C minus Python (percentage points) |
| ---: | ---: | ---: | ---: | ---: |
| 100 | 5% | 54.04% | 54.13% | +0.09 |
| 100 | 10% | 52.44% | 52.42% | −0.02 |
| 100 | 20% | 51.34% | 51.13% | −0.21 |
| 500 | 5% | 41.10% | 41.10% | 0.00 |
| 500 | 10% | 40.73% | 40.73% | 0.00 |
| 500 | 20% | 40.43% | 40.33% | −0.10 |

Two conditions have the same reported aggregate miss ratio. The other four differ by 0.02–0.21 percentage points in absolute magnitude. These results support close aggregate behavior on this trace segment. Per-request agreement and the contribution of each implementation difference were not measured. [Machine-readable comparison](https://github.com/lzq2005/CS341-OS-Lab/blob/e4d25e89054be5db8ea9e913b49f3ddbe14f8f4e/experiments/member1-week2-libcachesim/evidence/comparison.csv)

## Implementation Differences and Interpretation

The Python cache caps counters on hits and chooses Small eviction when Small occupancy reaches its target. The C snapshot increments counters on hits, bounds the counter during Main reinsertion, and selects Main eviction when Main exceeds its target or Small is empty. These differences can change eviction timing. Both implementations record Ghost matches before eviction, whereas the paper's pseudocode checks Ghost after making space. [Authors' C implementation](https://github.com/Thesys-lab/sosp23-s3fifo/blob/6bc49d9630572721b41cd08adfa982775f3cb1de/libCacheSim/libCacheSim/cache/eviction/S3FIFO.c)

In the six-condition run, C uses its default Ghost ratio of 90% while Python sets Ghost length to the Main target. Thus the history limits agree at Small ratio 10% and differ at 5% and 20%. The comparison evaluates these documented configurations. The maximum observed difference applies to this input and configuration grid. It provides no throughput or multithreaded scaling measurement.

Member 2's Week 3 parameter study and paired ablations provide further evidence about the Python mechanisms. At Hotspot capacity 2,000, removing Main frequency protection increases mean miss ratio by 9.360 percentage points over three seeds. Ghost removal improves that condition, showing that admission and occupancy effects depend on the workload and capacity. These are complementary synthetic experiments reported by Member 2. [Parameter and ablation report](https://github.com/lzq2005/CS341-OS-Lab/blob/e4d25e89054be5db8ea9e913b49f3ddbe14f8f4e/docs/week3_member2_report.md)

## Reproduction and Handoff

The accepted reproduction directory contains `prepare_inputs.py`, the executed `run.sh`, `compare.py`, configuration/build logs, three simulator logs and `comparison.csv`. Preparation verifies the author revision, ordered-ID digest, binary input hash and regenerated Python baseline. The binary trace SHA-256 is `f55b9a1d6c3d7194c4364b0fc0725175fe63c1cdbde089306e46a113dcb82cc2`. The original Ubuntu Python minor version was not captured. Input preparation and Python baseline regeneration were checked with Windows Python 3.13.15. Follow the committed instructions to rerun or reconstruct the CSV from the original logs. [Reproduction instructions](https://github.com/lzq2005/CS341-OS-Lab/blob/e4d25e89054be5db8ea9e913b49f3ddbe14f8f4e/experiments/member1-week2-libcachesim/README.md)
