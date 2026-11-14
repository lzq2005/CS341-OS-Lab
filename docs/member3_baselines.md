# Member 3：FIFO / LRU 基线与可视化

## 交付文件
| 文件 | 说明 |
| --- | --- |
| `src/algorithms/fifo.py` | `FIFO(capacity=100)`，命中不调整顺序，淘汰最早进入的对象 |
| `src/algorithms/lru.py` | `LRU(capacity=100)`，命中移到最近使用端，淘汰最久未使用的对象 |
| `tests/test_fifo.py` | FIFO 正确性测试（19 项） |
| `tests/test_lru.py` | LRU 正确性测试（19 项） |
| `src/plot_results.py` | 读取实验 CSV，输出图表和 `summary_results.csv`（Week 2 分支提交） |

## 接口（遵循 `docs/algorithm_interface.md`）
- `access(key) -> bool`：命中 `True`，未命中 `False`。
- key 必须是非负 `int`（bool 不接受）：类型错 `TypeError`，负数 `ValueError`；非法输入不计入统计。
- `capacity` 必须是 `int` 且 ≥ 1：类型错（含 bool）`TypeError`，过小 `ValueError`；`capacity=1` 有效。
- 公开 `capacity`、`hits`、`misses`、`miss_ratio`（属性，与 S3FIFO 一致）和 `debug_state()`。
- 每个实例从空缓存开始，实例之间不共享任何状态。

## 测试覆盖
冷启动 Miss、重复访问 Hit、容量满后的 Eviction、capacity=1 及其他容量、非法容量与非法 key、
实例隔离、`hits + misses` 与请求数一致、驻留对象数不超过 capacity，
以及与朴素列表模型对比的随机访问序列（5 组容量/种子，每组 5000 次访问）。
区分两种算法的专项序列（capacity=2，请求 `0 1 0 2 0`）：
- FIFO：`False False True False False`
- LRU：`False False True False True`

## 运行
```bash
python -B -m unittest discover -s tests -v     # 在仓库根目录，运行全部测试
python src/plot_results.py                     # 默认读 data/results/week2/week2_full_001
python src/plot_results.py --run-dir <结果目录> --out figures [--phase <phase>]
python src/plot_results.py --demo              # 生成数据预览，输出到 figures/demo_preview（不是实验结果）
```
依赖：`matplotlib`。

## 画图脚本
- 读取 `cache_size_results.csv` 和 `performance_results.csv`，默认忽略 `is_test_data=True` 的行。
- 如果一个目录里出现多个 `phase`（如 smoke 和 full），脚本拒绝绘图，需用 `--phase` 指定，避免混用。
- 同一配置的多个 seed 取平均，阴影为标准差；主图中 S3FIFO 使用 `small_ratio=0.10`。
- 输出：Hit Ratio / Miss Ratio vs Cache Size（每个 workload 一张，另有汇总图）、
  各 workload 下三种算法的柱状对比图、S3FIFO small ratio 对比图（数据中至少有两个比例时生成）、
  `summary_results.csv`。所有图都有英文标题、坐标轴名称和图例。
