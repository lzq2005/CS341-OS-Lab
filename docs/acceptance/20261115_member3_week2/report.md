# Member 3 Week 1 最终验收与 Member 2 Week 2 正式实验

执行日期：2026-11-15（Asia/Shanghai）。结论：Member 3 Week 1 验收通过，PR #4 已 Squash Merge；Week 2 正式 48 组全部完成，FIFO、LRU、S3FIFO 均为 READY。

## 代码验收与合并

- PR：<https://github.com/lzq2005/CS341-OS-Lab/pull/4>；验收 head：`12dd9acd8835614e815d516c5c1932f426f673a2`。
- 合并 main：`20a28b27db641af439d2d79e72403885a1c4f32f`。合并前 main：`b955ddaf8601b7d050ab55778793bceb40ac21d2`。
- 审查 FIFO 的 deque/set、命中不刷新顺序；LRU 的 OrderedDict、命中更新最近使用端。两者均使用常数时间数据结构处理访问，拒绝非法输入，实例隔离，统计与容量约束正确。
- 各 19 项专项测试覆盖冷启动、重复命中、淘汰、极小容量、非法输入、快照隔离及朴素参考模型随机对照；全仓库测试还覆盖 S3FIFO 和 Member 2 框架。
- PR head、最新 main 的本地试合并、实际合并后 main：各运行 137 项 unittest，全部通过，失败 0、错误 0、跳过 0。完整日志见本目录三个 `pr4-*-unittest.txt`。
- 最新 main 已通过此前上传包含 PR 的同内容文件，因此 Squash Merge 前后 Git tree 相同；main 中已有的 `src/plot_results.py` 得到保留。没有修改 Member 1 的 S3FIFO、Member 2 的框架或已有测试，没有 Force Push。

## 实验执行与结果验证

直接使用已有 `src/week2.py` 和原样 `configs/week2.json`，Python 3.10.11，标准库，无新增依赖。

配置：四种 workload；FIFO/LRU/S3FIFO；每组 100000 requests、10000 keys；capacity=100/500/1000/2000；seed=42；S3FIFO small_ratio=0.10；冷缓存、无预热。Hotspot 为 80% 概率访问前 20% key；Zipf alpha=1.0；Sequential 为 10000 key 循环扫描，不使用随机数。

先运行独立 Smoke：`week2_smoke_20261115_pr4_20a28b2`（24/24，COMPLETED），再运行 Full：`week2_full_20261115_pr4_20a28b2`（48/48，COMPLETED）。Full 自带的 24 组 Smoke 也通过，均使用全新缓存。每个组合框架重放两次验证计数复现，只保留一次结果。

```powershell
py -3.10 -B -m unittest discover -s tests -v
py -3.10 -B -m src.week2 --config configs/week2.json --phase smoke --run-id week2_smoke_20261115_pr4_20a28b2 --require-all
py -3.10 -B -m src.week2 --validate-run data/results/week2/week2_smoke_20261115_pr4_20a28b2
py -3.10 -B -m src.week2 --config configs/week2.json --phase full --run-id week2_full_20261115_pr4_20a28b2 --require-all
py -3.10 -B -m src.week2 --validate-run data/results/week2/week2_full_20261115_pr4_20a28b2
```

以上是已执行命令；重新实验必须换新 run-id，验证已有结果可直接复用最后的验证命令。

正式目录：`data/results/week2/week2_full_20261115_pr4_20a28b2/`，保留 performance_results.csv、cache_size_results.csv、algorithm_status.json、validation.json、experiment_config.json、trace_manifest.json，以及原框架生成的计划、Smoke、环境、源码和文件摘要。

验证结论（独立核对记录见 `independent_audit.json`）：

- 三算法均从正式成员模块发现并通过行为验收，源码摘要与运行记录一致。
- 正式矩阵恰好 48 个唯一组合，无缺失/重复；每组 Hits + Misses = 100000。
- 同 workload 的全部算法与容量使用同一 Trace SHA256；四条正式 Trace 均重新生成核对。
- 独立于 compare_algorithms 再直接调用成员类重放全部 48 组；CSV、直接计数及算法内部 hits/misses 完全一致，结束时驻留量不超容量。
- CSV 只有 FIFO/LRU/S3FIFO，全部 phase=full、is_test_data=False、reproducibility_verified=True，无 FakeCache 或虚构行。
- 独立 Smoke 与 Full 的 `--validate-run` 均通过。Full validation：status=COMPLETED，measurement_rows=48，pending_measurements=0，csv_integrity=PASS，trace_reproducibility=PASS。
- cache_size_results.csv 是相同测量的排序视图，不能和 performance_results.csv 拼接为 96 个样本。
- 旧 PENDING 和 Smoke 目录保持原样；所有新记录按 run-id 隔离。

## 主要结果

下表是命中率（%），均来自正式 CSV。

| Workload | Capacity | FIFO | LRU | S3FIFO |
| --- | ---: | ---: | ---: | ---: |
| Uniform | 100 | 0.958 | 0.959 | 1.022 |
| Uniform | 500 | 4.889 | 4.892 | 4.943 |
| Uniform | 1000 | 9.894 | 9.886 | 9.930 |
| Uniform | 2000 | 19.820 | 19.925 | 19.613 |
| Hotspot | 100 | 3.201 | 3.206 | 3.931 |
| Hotspot | 500 | 15.624 | 15.954 | 19.110 |
| Hotspot | 1000 | 29.687 | 31.028 | 36.998 |
| Hotspot | 2000 | 51.301 | 57.049 | 67.803 |
| Sequential | 100 | 0.000 | 0.000 | 0.000 |
| Sequential | 500 | 0.000 | 0.000 | 0.000 |
| Sequential | 1000 | 0.000 | 0.000 | 0.000 |
| Sequential | 2000 | 0.000 | 0.000 | 0.000 |
| Zipf | 100 | 34.158 | 38.875 | 50.568 |
| Zipf | 500 | 53.546 | 58.240 | 66.163 |
| Zipf | 1000 | 62.629 | 67.057 | 72.662 |
| Zipf | 2000 | 72.212 | 76.061 | 79.115 |

Uniform 三者接近；capacity=2000 时 S3FIFO 比 LRU 低 0.312 个百分点，不能声称 S3FIFO 全面领先。Hotspot 和 Zipf 的全部容量均为 S3FIFO > LRU > FIFO；capacity=2000 时 S3FIFO 分别比 FIFO 高 16.502 和 6.903 个百分点。Sequential 的扫描范围大于缓存且没有足够近的复用，三者全未命中符合配置预期。

## 局限与后续改进

未发现阻断问题或结果完整性异常。此次为单种子合成负载、对象计量、冷缓存实验；两次重复是确定性检查，不是独立统计样本。框架没有运行时间、吞吐量或内存开销指标，因此这里只能比较命中/未命中率，不能据此声称实现了论文的速度提升或真实 Trace 结论。

仓库 README 和旧 Week 2 文档仍保留早期 PENDING 历史，本报告及新 run-id 记录提供本次最新状态。后续可由团队补充当前状态入口、多种子统计和真实负载评测；本次未运行 Week 3 参数或消融实验。
