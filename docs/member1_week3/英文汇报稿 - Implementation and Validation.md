# Member 1 — Implementation and Validation

Estimated speaking time: 3–4 minutes. The optional mechanism discussion adds about one minute.

## Part 1 — Three queues and a resident hit

**On-screen content**

- Small filters newly admitted objects.
- Main retains objects with reuse.
- Ghost stores IDs of objects evicted from Small.
- A Ghost match counts as a cache miss.

**Speaker notes**

I implemented the S3-FIFO algorithm using three ordered queues. Small and Main contain the resident objects and their access counters. Ghost contains only IDs.

When an object is already in Small or Main, the request is a hit. We increase its counter, up to three, while keeping its FIFO position. On a miss, a Ghost match sends the object directly to Main. Other new objects enter Small.

When Small needs to release space, an object with at least two resident hits moves to Main. Its counter resets to zero. Other candidates are removed and leave their IDs in Ghost. Main gives recently accessed candidates another chance by decrementing their counters and reinserting them.

## Part 2 — A short example

**On-screen content**

Capacity = 4, Small ratio = 25%.

`0 → 0 → 0 → 1 → 2 → 3 → 4 → 1 → 1`

| Step | Request | Result | Small | Main | Ghost |
| ---: | ---: | --- | --- | --- | --- |
| 6 | 3 | Miss | 0, 1, 2, 3 | Empty | Empty |
| 7 | 4 | Miss | 2, 3, 4 | 0 | 1 |
| 8 | 1 | Miss | 3, 4 | 0, 1 | 2 |
| 9 | 1 | Hit | 3, 4 | 0, 1 | 2 |

Queue entries are ordered from oldest to newest. Counters are omitted in this table.

**Speaker notes**

This example illustrates the difference between a Ghost match and a resident hit. Object zero receives two hits while it is in Small. When request four triggers eviction, object zero moves to Main, and object one is removed to make room.

The next request for object one finds its ID in Ghost. We reload its data into Main, so this request still misses. The following request hits because the data is now resident. The full sequence produces three hits and six misses.

## Part 3 — Validation against the authors' implementation

**On-screen content**

- Authors' libCacheSim revision: `6bc49d9`.
- Same first 10,000 Twitter sample requests, empty caches, unit object sizes.
- Capacities 100 and 500, Small ratios 5%, 10% and 20%.
- Maximum absolute miss-ratio difference: 0.21 percentage points.

**Speaker notes**

We also compiled and ran the authors' C simulator in Ubuntu. We used the same ordered segment of ten thousand Twitter requests for both implementations and treated each object as one slot.

Across six configurations, two reported miss ratios agree. The largest absolute difference is zero point two one percentage points. This checks aggregate behavior on a concrete trace segment.

The implementations retain documented differences. They choose which queue to evict from using different conditions, and their counter updates differ. In our parameter sweep, the C Ghost ratio stays at ninety percent, while Python follows the Main target. We therefore report the observed agreement together with these configuration details.

The evidence package includes the input preparation script, the executed shell script, original logs, and the machine-readable comparison table.

## Optional Part 4 — Connecting implementation to ablation

**On-screen content**

Hotspot, capacity 2,000, mean over seeds 42, 43 and 44.

- Original miss ratio: 32.470%.
- Without Main frequency protection: 41.830%.
- Increase: 9.360 percentage points.

**Speaker notes**

Member 2's ablation gives another way to examine the queue rules. If Main always evicts its oldest object without counter-based protection, the mean miss ratio rises by about nine point three six percentage points in this Hotspot condition.

Removing Ghost improves the same condition, so each mechanism must be interpreted in its workload and capacity context. These ablation results use three seeds. Our earlier three-algorithm comparison used seed forty-two.

Use Member 3's final figure selection and English captions during deck assembly. Suggested mechanism figure: [Without Main Frequency Protection](https://github.com/lzq2005/CS341-OS-Lab/blob/e4d25e89054be5db8ea9e913b49f3ddbe14f8f4e/data/results/week3/full_20261119T065312Z_d0838de2ebbd/figures/ablation_without_main_frequency_protection.png).

## Short answers for questions

**Why does a Ghost match miss?** Ghost stores an identifier. The request needs to load the object's data.

**Why keep hit order unchanged?** Hits update the reuse counter. Eviction later uses that counter to decide promotion or reinsertion.

**Does aggregate agreement establish identical request behavior?** We compared the total miss ratios. Per-request agreement was not measured.

**What did the implementation comparison measure?** Miss ratio on one 10,000-request trace segment under six configurations.

**Where are the sources?** [Algorithm and tests](https://github.com/lzq2005/CS341-OS-Lab/tree/e4d25e89054be5db8ea9e913b49f3ddbe14f8f4e/src/algorithms) · [Reproduction evidence](https://github.com/lzq2005/CS341-OS-Lab/tree/e4d25e89054be5db8ea9e913b49f3ddbe14f8f4e/experiments/member1-week2-libcachesim) · [Member 2's ablation report](https://github.com/lzq2005/CS341-OS-Lab/blob/e4d25e89054be5db8ea9e913b49f3ddbe14f8f4e/docs/week3_member2_report.md).
