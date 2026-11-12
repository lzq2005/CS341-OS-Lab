# Week 1 实验协议

适用日期：2026/11/09–11/15。此阶段验证合成 workload 与通用计数、结果落盘框架。
不执行真实算法性能比较、Small Queue 参数实验或绘图。

## Workload 定义

所有生成器返回 `list[int]`，ID 在 `[0, num_keys)`。`num_requests` 为非负整数，
`num_keys` 为正整数。布尔值、字符串、浮点计数等非法类型抛出 `TypeError`；
负请求数量、非正对象数量等非法值抛出 `ValueError`。即使请求数为 0 也验证参数。

| 名称 | 调用 | 定义 |
| --- | --- | --- |
| Uniform Random | `generate_uniform_requests(num_requests, num_keys, seed=42)` | 每次独立均匀采样一个 ID |
| Hotspot | `generate_hotspot_requests(num_requests, num_keys, seed=42, hot_fraction=0.20, hot_probability=0.80)` | 每次以 0.80 概率选热集合，再在选中的热/冷集合内均匀采样 |
| Sequential Scan | `generate_sequential_requests(num_requests, num_keys, start=0)` | `(start + i) % num_keys`，循环顺序扫描，无随机参数 |
| Zipf | `generate_zipf_requests(num_requests, num_keys, seed=42, alpha=1.0)` | 有限键空间，`P(k)=(k+1)^(-alpha) / sum(r^(-alpha), r=1..num_keys)` |

Hotspot 将前 `floor(num_keys * hot_fraction)` 个 ID 设为热集合，数量限制到
`[1, num_keys-1]`；`num_keys=1` 时全部返回 0。`hot_fraction` 必须在 `(0,1)`，
`hot_probability` 必须在 `[0,1]`，均需有限实数且不能是 bool。
默认 80/20 表示期望分布，短 trace 不保证精确比例。热集合在整个 trace 中保持不变。

Sequential 的 `start` 必须为 `[0,num_keys)` 中的整数，不接受 bool。
当请求数大于对象数时重复扫描同一键空间；需要单次不重复扫描时令请求数不超过对象数。

Zipf 的 `alpha` 必须为有限正实数，不接受 bool。支持 `alpha=1.0`，不使用要求
`alpha>1` 的无界采样器，也不将超范围样本截断到末尾 ID。实现使用标准库加权抽样，
额外权重存储为 O(num_keys)；所有生成器本周均将 trace 保存在内存中。

## 随机种子与复现

- 随机生成器默认 `seed=42`，使用独立 `random.Random(seed)`，不改变全局随机状态。
- 相同参数、种子和相同 Python 环境产生相同序列。正式使用时记录 Python 版本、代码版本和参数。
- 显式整数种子（包括 0 和负数）可用；`seed=None` 仍可用，但不承诺重现。
- Sequential 与随机种子无关，在 CSV 中记录 `seed=None`（空单元格）。
- 换种子后的序列不同不代表统计独立性的证明；正式实验的重复次数和种子集合留待后续确定。

## Capacity 与计量范围

capacity 以对象数计量，全部对象视为等大小。S3-FIFO 的 Small + Main 共同消耗数据容量，
Ghost ID 不占数据容量；边界取整与最小容量见 [算法接口](algorithm_interface.md)。
本周框架只统计对象请求，不统计字节命中率、吞吐率、并发或延迟。

## 实验入口与公平比较

`run_experiment(cache_or_factory, requests, *, workload, algorithm=None, seed=42,
capacity=100, num_keys=None, workload_params=None, algorithm_params=None,
is_test_data=False)` 返回不可变的 `ExperimentResult`，不自动写文件。

`compare_algorithms(algorithms, requests, *, workload, seed=42, capacity=100,
num_keys=None, workload_params=None, algorithm_params=None, is_test_data=False)`
接收“算法标签 → 实例模板或无参数工厂”的映射；其 `algorithm_params` 为“算法标签 → 参数字典”。
它返回按输入映射顺序排列的结果列表。

1. workload 只生成一次。比较入口将列表、迭代器或生成器物化为同一个不可变 tuple，逐算法重放。
2. 每次实验都创建空缓存，缓存对象、队列、Ghost 和计数不得跨实验复用。
3. 同一比较使用同样的 capacity、对象集合、请求顺序、请求数量以及 workload 参数。
4. 框架逐次调用一次 `cache.access(key)`；算法不能修改源 trace。
5. 当前运行器只接收非负整数 ID，拒绝 bool；如提供 num_keys，会核对 ID 范围。
   num_keys 未提供时记录空单元格，不将“观测到的不同 ID 数”误当声明的键空间大小。
6. seed 与 workload 名称由调用方传入。运行器不重新生成 trace，不能从序列反推出原始 seed；调用方须准确记录。
7. `trace_sha256` 为 UTF-8 编码的紧凑 JSON 数组（分隔符为 `,` 与 `:`）的 SHA-256，
   用于核对同一请求顺序。相同 hash 是 trace 一致性的检查，不是算法正确性的证明。
8. Week 1 无预热阶段，所有请求均纳入分母；后续更改预热策略需统一协议。

## 指标与空序列

- `hits`：返回 `True` 的次数。
- `misses`：返回 `False` 的次数。
- `num_requests`：实际输入序列长度，不能用用户声明值代替。
- `hits + misses == num_requests`：每次运行都会检查。
- 非空序列：`hit_ratio=hits/num_requests`，`miss_ratio=misses/num_requests`。
- 空序列：两个计数为 0，两个比例按本项目约定记为 `0.0`，表示无观测值。
  空序列的两个比例之和为 0，不能按正常负载进行比较。
- `access()` 返回非 bool 值立即抛出 `TypeError`，不将 truthy 值静默转成命中。

## CSV 格式与保存

`save_results_csv(results, path=None)` 使用固定列顺序，以 UTF-8、标准 CSV 引号规则写出。
默认路径为相对项目根目录的 `data/results/experiments.csv`，不依赖运行时工作目录。
也可指定输出文件。父目录自动创建，已有文件抛出 `FileExistsError`，不覆盖、不追加。
空结果列表抛出 `ValueError`；一条“空 trace 的实验结果”可以正常保存。

```text
workload,algorithm,seed,capacity,num_keys,num_requests,hits,misses,hit_ratio,miss_ratio,workload_params,algorithm_params,trace_sha256,is_test_data
```

`workload_params` 和 `algorithm_params` 为排序后的紧凑 JSON 对象，经 CSV 正确转义。
例如 alpha、hot_fraction、hot_probability、start、small_ratio 应写入对应字段。
None（如 Sequential 的 seed）写为空单元格，比例范围为 0–1，不是百分数。
`is_test_data` 写为 `True` 或 `False`。

示例位于 `tests/examples/week1_fakecache_demo.csv`，4 行均为 `algorithm=FakeCache`、
`is_test_data=True`。FakeCache 每次交替返回 Miss/Hit，与 ID、capacity、workload 分布无关。
8 次访问得到 4 hits、4 misses、两个比例 0.5，仅验证计数与 CSV 写入，**不是任何算法的性能结果**。

## 合成 Trace 与真实 Trace

本周合成 trace 是根据显式规则生成的对象 ID 列表，适用于检查实验管线和可控访问模式。
真实 trace 来自实际系统，可能含时间戳、对象大小、读写语义、缺失值和不同 ID 编码。
[官方 README 的 Trace 说明](https://github.com/Thesys-lab/sosp23-s3fifo/blob/main/README.md#traces)
列出了其二进制记录字段；本项目没有下载或解析这些数据，也没有重现论文的实验结果。

后续接入真实 trace 前需约定来源与许可、记录格式、ID 映射、访问顺序、预处理、容量单位及预热策略，
并保留可核对的原始数据与处理记录。不得将本周合成输入或 FakeCache 输出当作真实 trace 评测结论。
