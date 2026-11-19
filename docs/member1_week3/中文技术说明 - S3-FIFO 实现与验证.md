# S3-FIFO 实现与验证

## 设计与实现

S3-FIFO 用一个较小的 FIFO 队列先筛选新对象，减少只被访问一次的对象长期占用缓存的机会。我们参考论文 §4.1 和 Algorithm 1，用 Python 实现了 Small、Main 和 Ghost 三个队列。实验按对象个数计算容量，每个驻留对象占一个槽位。Small 默认以总容量的 10% 为目标，Main 使用剩余的目标容量。两条数据队列共用总容量，冷启动时 Small 可以先使用空闲槽位。 [论文 §4.1 与 Algorithm 1](https://jasony.me/publication/sosp23-s3fifo.pdf#page=6)

三条队列都用 `OrderedDict` 保存对象 ID 和插入顺序。Small 和 Main 还保存访问计数，Ghost 只保存 Small 已逐出对象的 ID。访问已驻留的对象时，`access(key)` 返回 `True`，访问计数加一并封顶于 3，FIFO 顺序保持原样。普通未命中的对象从 Small 进入缓存。Small 需要淘汰时，最早进入的对象若已在队列中命中至少两次，就晋升到 Main 并清零计数。否则移除其数据，把 ID 写入 Ghost。之后若访问 Ghost 中的 ID，这次请求仍返回 `False`，并把对象装入 Main。Main 需要淘汰时，计数为 0 的队首对象被移除，有计数的对象减一后重新入队，继续检查下一个候选对象。 [项目实现](https://github.com/lzq2005/CS341-OS-Lab/blob/main/src/algorithms/s3fifo.py)

## 正确性测试与参考实现对照

专项测试覆盖了冷启动、计数封顶、Small 晋升、Ghost 命中、Main 重新入队和容量约束。以容量 4、Small 目标比例 25% 为例，输入 `0, 0, 0, 1, 2, 3, 4, 1, 1`。对象 0 在 Small 中命中两次后，等到请求 4 触发淘汰才晋升到 Main。该次淘汰也把对象 1 的 ID 留在 Ghost。之后第一次请求 1 时需要重新装入数据，返回未命中，下一次请求 1 才命中。全序列共 3 次命中、6 次未命中。Week 2 三个算法接入时，小组全仓 137 项测试均通过。 [逐步验证记录](https://github.com/lzq2005/CS341-OS-Lab/blob/main/docs/member1_week2_validation.md) · [整合验收](https://github.com/lzq2005/CS341-OS-Lab/blob/main/docs/acceptance/20261115_member3_week2/report.md)

我们在 Ubuntu 上编译了论文作者的 libCacheSim 快照 `6bc49d9`，截取 Twitter cluster52 样例的前 10,000 条请求，在 C 版和 Python 版中保持对象 ID、请求顺序和对象容量一致。两版都从空缓存开始，用容量 100、500 和 Small 比例 5%、10%、20% 共测试六组。两组汇总未命中率相同，其余四组的绝对差为 0.02 至 0.21 个百分点。例如容量为 100、Small 比例为 10% 时，Python 版未命中率为 52.44%，作者 C 版为 52.42%。 [对照 CSV](https://github.com/lzq2005/CS341-OS-Lab/blob/main/experiments/member1-week2-libcachesim/evidence/comparison.csv) · [复验脚本与原始日志](https://github.com/lzq2005/CS341-OS-Lab/tree/main/experiments/member1-week2-libcachesim)

结果表明两版在这段样例上的汇总指标接近。此次对照没有检查每一次请求的结果是否一致。两版在计数处理、淘汰队列的选择等细节上存在差异，参数扫描时作者 C 版的 Ghost 比例也保持在默认值，小组 Python 版则随 Main 的目标容量调整。这些差异的影响需要额外实验才能分别量化。 [源码对照](https://github.com/lzq2005/CS341-OS-Lab/blob/main/docs/member1_week2_validation.md)

## 正式实验中的表现

在小组三算法对比中，我们使用四种合成负载、四种缓存容量，共获得 48 组正式测量。每组包含 100,000 条请求和 10,000 个可能的对象 ID，在同一负载下三个算法使用相同的请求序列。S3-FIFO 的 Small 比例固定为 10%。下表列出容量为 2,000 个对象时的命中率。 [正式实验 CSV](https://github.com/lzq2005/CS341-OS-Lab/blob/main/data/results/week2/week2_full_20261115_pr4_20a28b2/performance_results.csv)

| 负载 | FIFO | LRU | S3-FIFO |
| --- | ---: | ---: | ---: |
| Uniform | 19.820% | 19.925% | 19.613% |
| Hotspot | 51.301% | 57.049% | 67.803% |
| Sequential | 0.000% | 0.000% | 0.000% |
| Zipf | 72.212% | 76.061% | 79.115% |

S3-FIFO 在 Hotspot 和 Zipf 的所有测试容量下命中率最高。以容量 2,000 的 Hotspot 为例，比 FIFO 高 16.502 个百分点。一种解释是，Small 提前逐出低复用对象，而 Main 给高复用对象更多留在缓存中的机会。Uniform 下三者接近，容量 2,000 时 S3-FIFO 比 LRU 低 0.312 个百分点。Sequential 循环扫描 10,000 个对象，复用间隔超过测试容量，三种算法在该配置下均为零命中。整体来看，S3-FIFO 的收益随访问模式变化。本轮正式实验只使用一个随机种子和 10% Small 配置，结论限于这些负载和容量下的命中率。 [实验配置与验收报告](https://github.com/lzq2005/CS341-OS-Lab/blob/main/docs/acceptance/20261115_member3_week2/report.md)

合稿可以使用 Member 3 已合并的 Hotspot、Zipf 和 Uniform 容量曲线，分别展示收益与适用范围。图中的比例采用 0–1 刻度，0.32 对应 32%。Week 2 仅含 seed=42，汇总表标准差为 0 表示只有一个种子样本。 [Hotspot 未命中率图](https://github.com/lzq2005/CS341-OS-Lab/blob/main/figures/week2_full_20261115/miss_ratio_vs_size_hotspot.png) · [Zipf 未命中率图](https://github.com/lzq2005/CS341-OS-Lab/blob/main/figures/week2_full_20261115/miss_ratio_vs_size_zipf.png) · [Uniform 未命中率图](https://github.com/lzq2005/CS341-OS-Lab/blob/main/figures/week2_full_20261115/miss_ratio_vs_size_uniform.png)

## 参数与消融结果对算法机制的补充

Member 2 的 Week 3 实验使用三个种子标签 42、43、44，扫描 Small 目标比例 5%、10%、20%，完成 144 组参数配置。Hotspot 和 Zipf 在每个测试容量下，5% 都取得最低的平均未命中率。以容量 2,000 的 Hotspot 为例，三个比例的平均未命中率依次为 30.781%、32.470%、35.442%。改变 Small 比例也会改变 Main 目标和 Ghost 长度，因此观察到的是整体配置的效果。 [参数结果及验证](https://github.com/lzq2005/CS341-OS-Lab/blob/main/docs/week3_member2_report.md)

消融实验分别关闭 Ghost、Small 到 Main 的晋升、Main 的频率保护，用同一条轨迹对照原版。在容量 2,000 的 Hotspot 上，关闭 Main 频率保护使平均未命中率从 32.470% 升至 41.830%，增加 9.360 个百分点，这支持了 Main 递减计数并重新入队规则在此负载下的作用。关闭晋升后的未命中率为 33.012%，而关闭 Ghost 后降至 30.870%。后者显示准入路径和实际队列占用变化可能带来收益，机制的效果随工作负载和容量变化。 [消融汇总 CSV](https://github.com/lzq2005/CS341-OS-Lab/blob/main/data/results/week3/full_20261119T065312Z_d0838de2ebbd/ablation_summary.csv)

这些多种子均值与上面的 Week 2 单种子结果分别报告。Sequential 的三个种子标签实际生成同一条确定性轨迹。参数与消融验证文件均记录 PASS，消融表的 192 行包括复用的 48 行原版基准，新增测量为 144 行。 [参数验证](https://github.com/lzq2005/CS341-OS-Lab/blob/main/data/results/week3/full_20261119T065312Z_d0838de2ebbd/parameter_validation.json) · [消融验证](https://github.com/lzq2005/CS341-OS-Lab/blob/main/data/results/week3/full_20261119T065312Z_d0838de2ebbd/ablation_validation.json)
