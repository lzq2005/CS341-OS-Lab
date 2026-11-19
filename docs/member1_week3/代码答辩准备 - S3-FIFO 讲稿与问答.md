# Member 1 代码答辩准备

## 前三页内容与讲稿

### 第 1 页 · 三条队列做什么

**页面内容**：Small 筛选新对象，Main 保留有复用价值的对象，Ghost 记住 Small 刚淘汰的对象 ID。

**讲稿**：我负责复现 S3-FIFO 的核心算法。新对象通常先进 Small。如果它在 Small 里被再次访问，代码只增加计数。等轮到它被淘汰时，如果已经命中至少两次，就把它移到 Main。否则释放数据，只把 ID 记在 Ghost 里。Main 淘汰时会给计数大于零的对象再留一次机会，计数减一后把它放到队尾。这些规则让有重复访问的对象更容易留下来。

### 第 2 页 · 用九次请求说明命中和淘汰

**页面内容**：容量 4，Small 比例 25%，访问序列 `0 → 0 → 0 → 1 → 2 → 3 → 4 → 1 → 1`。圈出第 7、8、9 步。

**讲稿**：对象 0 前面在 Small 里命中了两次。第 7 步访问 4 时缓存满了，0 被晋升到 Main 并把计数清零。晋升只是在两个队列之间搬动数据，所以还要淘汰对象 1，Ghost 记下它的 ID。第 8 步再次访问 1 时，Ghost 告诉我们它最近被淘汰过，代码把它直接装入 Main。请求开始时缓存里没有它的数据，所以这次仍算未命中。直到第 9 步，它才真正命中。

队列均按最早进入到最晚进入的顺序列出。

| 步骤 | 请求 | 返回 | Small | Main | Ghost |
| ---: | ---: | --- | --- | --- | --- |
| 6 | 3 | 未命中 | 0, 1, 2, 3 | 空 | 空 |
| 7 | 4 | 未命中 | 2, 3, 4 | 0 | 1 |
| 8 | 1 | 未命中 | 3, 4 | 0, 1 | 2 |
| 9 | 1 | 命中 | 3, 4 | 0, 1 | 2 |

### 第 3 页 · 我们验证了什么

**页面内容**：同一段 10,000 条 Twitter 请求，作者 C 版和 Python 版对照六组，未命中率最大差 0.21 个百分点。下方选用 Member 3 已合并的正式负载容量曲线，重点标注 Hotspot 与 Uniform。

**讲稿**：我们在 Ubuntu 跑了论文作者的 C 模拟器，用同一段 Twitter 访问序列与我们的 Python 版比较，六组未命中率最多差 0.21 个百分点。三种算法的正式对比用的是合成负载。容量为 2,000 时，Hotspot 下 S3-FIFO 的命中率约为 67.80%，FIFO 约为 51.30%，相差 16.50 个百分点。Uniform 下三种算法很接近，S3-FIFO 还略低于 LRU。这个实验说明我们测到的收益和访问模式有关。

选图时使用 Hotspot 和 Uniform 的独立容量曲线。容量为 2,000 时，Hotspot 的未命中率为 S3-FIFO 32.197%、FIFO 48.699%。图纵轴的 0.32 表示 32%。横向算法柱图默认选择容量 1,000，合稿时应核对标题里的容量。 [Hotspot 容量曲线](https://github.com/lzq2005/CS341-OS-Lab/blob/main/figures/week2_full_20261115/miss_ratio_vs_size_hotspot.png) · [Uniform 容量曲线](https://github.com/lzq2005/CS341-OS-Lab/blob/main/figures/week2_full_20261115/miss_ratio_vs_size_uniform.png)

### 可选第 4 页 · Main 的计数保护有什么作用

这一页可供组长安排在消融分析部分。

**页面内容**：Hotspot、容量 2,000、三个种子取均值。原版未命中率 32.470%，去掉 Main 频率保护后为 41.830%，增加 9.360 个百分点。

**讲稿**：为了进一步理解队列机制，小组分别关闭了其中一项规则。这里去掉 Main 的频率保护后，每次直接淘汰 Main 中最早进入的对象，不再根据命中计数给它重新入队的机会。Hotspot 下，容量为 2,000 时，未命中率增加了约 9.36 个百分点。这说明在这组条件下，Main 的计数保护能帮助保留重复访问的对象。不过，去掉 Ghost 在同一条件下反而略有改善，因此要结合具体负载解释每条规则的作用。

这一页引用 Week 3 的三个种子均值，前一页引用 Week 2 的 seed=42 单次结果。图表可选 Main 频率保护的消融图。 [消融图](https://github.com/lzq2005/CS341-OS-Lab/blob/main/data/results/week3/full_20261119T065312Z_d0838de2ebbd/figures/ablation_without_main_frequency_protection.png) · [Member 2 方法与分析](https://github.com/lzq2005/CS341-OS-Lab/blob/main/docs/week3_member2_report.md)

## 老师打开代码时怎么答

| 老师可能问 | 可以这样答 |
| --- | --- |
| 为什么用 `OrderedDict`？ | 可以按 ID 查找对象，也能保留入队顺序。C++ 里可以用哈希表做查找，用链表记录顺序。 |
| 为什么用 `frequency is not None`？ | 找不到 ID 时 `get` 返回 `None`。计数为 0 也是合法的驻留对象。如果写 `if frequency`，会把计数为 0 的对象当成没找到。 |
| `min(frequency + 1, 3)` 做了什么？ | 命中就加一，到 3 以后保持 3，对应论文中两位计数的最大值。给已有键更新值不会改变 `OrderedDict` 里的位置。 |
| 为什么在淘汰前先记下 `ghost_hit`？ | 淘汰 Small 对象时可能往 Ghost 加入新 ID，并挤掉最早的记录。先记下这次请求是否命中 Ghost，即使随后队列变化，也能把这个对象放入 Main。这与作者 C 快照的检查顺序一致。 |
| `popitem(last=False)` 删的是谁？ | 删除并返回最早入队的对象。Small 用它选择晋升或淘汰的候选者。Main 用它取队首，计数大于 0 就减一并重新写入队尾。 |
| Main 队首的计数是 1，后面还有两个计数为 0 的对象，会淘汰谁？ | 如果 Main 队列是 `[0(1), 1(0), 2(0)]`，先把 0 减为 0 放到队尾，再淘汰 1，最后留下 `[2(0), 0(0)]`。 |
| 为什么 0.21 个百分点不能说两份代码每次都一样？ | 我们比较的是 10,000 次请求汇总后的未命中率。不同的请求也可能得到相同的总命中数，而且两版的队列和计数规则有实现差异。 |
| 这能证明论文的吞吐量提升吗？ | 不能。我们的实验比较命中率和未命中率，吞吐量还需要测单位时间内能处理多少请求。 |
| 5% 的 Small 是否一定最好？ | 在这轮 Hotspot 和 Zipf 的测试容量下，5% 的平均未命中率最低。Uniform 的最佳比例随容量变化，Sequential 下三个比例全部未命中。 |
| 为什么去掉 Ghost 反而可能变好？ | Ghost 决定部分未命中对象能否直接进入 Main。关闭它也会改变两个数据队列的实际占用和准入路径。某个负载下可能改善，需要结合该负载的具体结果解释。 |
| Week 2 图表的标准差为 0 能说明稳定吗？ | Week 2 只有 seed=42，一个样本计算出的零标准差无法说明跨种子波动。Week 3 的随机负载用了三个种子，Sequential 仍只有一条独立轨迹。 |

定位代码时，先打开 [访问和 Ghost 判断](https://github.com/lzq2005/CS341-OS-Lab/blob/main/src/algorithms/s3fifo.py#L55-L83)，再看 [Small / Main 淘汰](https://github.com/lzq2005/CS341-OS-Lab/blob/main/src/algorithms/s3fifo.py#L85-L103)。正式数据来自 [小组实验报告](https://github.com/lzq2005/CS341-OS-Lab/blob/main/docs/acceptance/20261115_member3_week2/report.md)。

## 上台前跑一遍

在小组仓库根目录打开 PowerShell，运行下面的命令。重点看结尾三次请求的 `hit`、`main` 和 `ghost`，再试着合上代码解释一遍。

```powershell
@'
from src.algorithms.s3fifo import S3FIFO

cache = S3FIFO(capacity=4, small_ratio=0.25)
for step, key in enumerate((0, 0, 0, 1, 2, 3, 4, 1, 1), 1):
    hit = cache.access(key)
    print(step, key, hit, cache.debug_state())
print("hits:", cache.hits, "misses:", cache.misses)
'@ | python -B -
```
