# CS341操作系统实验 — s3fifo-replication

CS341 S3-FIFO 论文复现课程项目。参考 SOSP 2023 论文
[FIFO Queues Are All You Need for Cache Eviction](https://jasony.me/publication/sosp23-s3fifo.pdf)
及[官方仓库](https://github.com/Thesys-lab/sosp23-s3fifo)。
Week 1 — Experimental Framework（2026/11/09–11/15）已完成；Week 2 框架与输入检查已执行，
真实性能评测因 FIFO/LRU/S3FIFO 文件缺失标为 PENDING，详见下方记录。

## 三人分工

| 成员 | 负责内容 |
| --- | --- |
| Member 1 | S3-FIFO 核心算法 `s3fifo.py` |
| Member 2（Li Zhiqing） | Workloads、实验设计、通用实验框架 |
| Member 3 | FIFO、LRU 及后续可视化 |

本周没有实现三个缓存算法，没有替换其他成员代码。`src/algorithms/` 仅提供包入口。

## 文件夹结构

```text
s3fifo-replication/
  src/
    __init__.py
    algorithms/
      __init__.py
    workloads.py
    experiment.py
  tests/
    __init__.py
    fake_cache.py
    examples/week1_fakecache_demo.csv  # 测试数据，非算法性能结果
    test_workloads.py             # 保留原有 13 项测试
    test_workload_generators.py   # 新增生成器测试
    test_experiment.py
  data/
    traces/.gitkeep
    results/
      .gitkeep
  figures/.gitkeep
  docs/
    algorithm_interface.md
    experiment_protocol.md
  README.md
  requirements.txt
  .gitignore
```

## Python 环境与 Windows PowerShell 命令

需要 Python 3.10+，Week 1 仅使用标准库，没有必需第三方依赖。
本机 `python` 指向 3.9.13，不满足要求；实际使用 `py -3.10`（3.10.11）。
以下命令从当前工作区进入项目目录；如果终端已在项目目录，跳过第一行。

```powershell
Set-Location -LiteralPath 'E:\MUST\2609\CS371 计算机网络实验 1\s3fifo-replication'
py --list-paths
py -3.10 --version
py -3.10 -B -m unittest discover -s tests -v
```

可选虚拟环境（无需安装 requirements）：

```powershell
py -3.10 -m venv .venv
.\.venv\Scripts\python.exe -B -m unittest discover -s tests -v
```

`-B` 禁止写入字节码缓存，不影响测试。`requirements.txt` 仅说明无需第三方包。

## 四种 Workload

```python
from src.workloads import (
    generate_uniform_requests,
    generate_hotspot_requests,
    generate_sequential_requests,
    generate_zipf_requests,
)

uniform = generate_uniform_requests(1000, 100)       # 默认 seed=42
hotspot = generate_hotspot_requests(1000, 100)       # 默认 80% 概率访问前 20% 对象
scan = generate_sequential_requests(1000, 100)       # 循环顺序扫描
zipf = generate_zipf_requests(1000, 100, alpha=1.0)   # 有限 Zipf 分布
```

随机生成器支持显式 seed，保持局部随机状态；同参数、同种子在同 Python 环境下可重现。
返回 ID 范围为 `[0, num_keys)`。参数与边界说明见 [实验协议](docs/experiment_protocol.md)。

## 框架使用与 FakeCache 演示

运行器支持实例配置模板或工厂，返回统一结果。比较入口复用同一请求序列，写 CSV 由独立函数完成。
以下示例仅使用测试替身：

```python
from src.experiment import compare_algorithms, save_results_csv
from src.workloads import generate_uniform_requests
from tests.fake_cache import FakeCache

requests = generate_uniform_requests(8, 10)
results = compare_algorithms(
    {"Fake-A": lambda: FakeCache(capacity=3),
     "Fake-B": lambda: FakeCache(capacity=3)},
    requests, workload="uniform", seed=42, capacity=3, num_keys=10,
    is_test_data=True,
)
save_results_csv(results, "tests/examples/fake_comparison_test.csv")
```

实际演示命令：

```powershell
py -3.10 -B -m src.experiment --demo
Get-Content -LiteralPath '.\tests\examples\week1_fakecache_demo.csv'
```

已执行演示并保留 CSV。它包含四种 workload 各一行，每行 8 次访问、4 hits、4 misses、
hit_ratio=0.5、miss_ratio=0.5，全部标记 `algorithm=FakeCache`、`is_test_data=True`。
FakeCache 只按调用次数交替返回 Miss/Hit，不实现准入或驱逐；这些比例不能用于论文复现结论。

为了保护已有结果，写入器拒绝覆盖文件。重复演示时指定一个新路径：

```powershell
py -3.10 -B -m src.experiment --demo --output '.\tests\examples\week1_fakecache_demo_rerun.csv'
```

## 自动化验证与 Week 1 状态

本机实际运行全部 56 项 unittest，通过 56、失败 0、错误 0、跳过 0。
其中原有 13 项测试文件保持原样，新增 18 项生成器测试和 25 项框架测试。
覆盖四种输出长度、ID 范围、种子复现、非法参数、分布基本语义、Hit/Miss 计数、
空输入、实例隔离、生成器输入公平复用、CSV 格式及禁止覆盖行为。

Week 1 已完成：目录结构、算法接口协议、四种 workload、通用运行器、统一 CSV、
测试专用演示、自动化测试与操作文档。

本周不包含：S3-FIFO/FIFO/LRU 实现、真实 trace 下载与解析、真实算法性能比较、
Small Queue 参数实验、绘图或论文结论。这些不是 Week 1 的未完成项。

## Week 1 时的 Week 2 接入准备

Member 1/3 按 [统一算法接口](docs/algorithm_interface.md) 提交对应类及正确性测试。
确认 capacity 对象计量、`access()` 的 bool 语义、冷启动、极小容量和配置属性，
再绑定独立工厂交给 `compare_algorithms()`。S3FIFO 的 Ghost 上限、晋升与计数器规则需由
Member 1 对照论文验证。正式实验另行确定 trace、种子集合、容量列表及预热策略，
且必须与 FakeCache 测试结果分开保存。

## Week 2 — Performance Evaluation

计划阶段 2026/11/16–11/22，实际执行记录为 2026/11/09。已检查现有代码并运行原 56 项测试，全部通过。
新建算法发现/注册、兼容适配、行为验收、Smoke/Full 矩阵运行、重复验证和结果校验机制，保留原 Week 1 文件与测试。

新增文件：

- `src/algorithm_adapters.py`：显式接口适配及只读状态钩子，不实现驱逐算法。
- `src/algorithm_registry.py`：仅发现成员模块，区分 PENDING/ERROR/UNVALIDATED/INVALID/READY。
- `src/algorithm_validation.py`：FIFO/LRU 已知序列及 S3FIFO Ghost/晋升/频率/容量验收。
- `src/week2.py`：生成一次 Trace 后在各算法/容量间重放，两次新实例检查结果可复现；保存统一 CSV 和运行记录。
- `configs/week2.json`：100000 requests、10000 keys、seed=42、capacity=100/500/1000/2000，small_ratio 固定 0.10。
- `tests/test_week2.py`：注册、缺失实现、适配、容量、公平性、隔离、重复、CSV、错误和禁止覆盖测试。
- `docs/week2_results.md`：实际状态、输入统计和 Pending 分析。
- `docs/week2_integration.md`：Member 1/3 接入、CSV 与后续绘图交接要求。

实际使用 Python 3.10.11，仍只依赖标准库，无新增第三方包。实际运行命令：

```powershell
py -3.10 -B -m unittest discover -s tests -v
py -3.10 -B -m src.week2 --phase smoke --run-id week2_smoke_001 --require-all
py -3.10 -B -m src.week2 --phase full --run-id week2_full_001
py -3.10 -B -m src.week2 --validate-run data/results/week2/week2_smoke_001
py -3.10 -B -m src.week2 --validate-run data/results/week2/week2_full_001
```

测试共 86 项：83 通过、3 跳过、失败/错误 0。跳过的是三个缺失成员算法的真实验收，不能视为通过。
Smoke 严格模式按预期退出 2；Full 独立工作退出 0，但结果状态仍为 PENDING。
两个输出目录的 CSV/文件摘要与 Trace 重新生成验证均通过；没有真实算法结果可比较。

| 算法 | 文件 | 接入状态 |
| --- | --- | --- |
| FIFO | `src/algorithms/fifo.py` | PENDING，等待 Member 3 |
| LRU | `src/algorithms/lru.py` | PENDING，等待 Member 3 |
| S3FIFO | `src/algorithms/s3fifo.py` | PENDING，等待 Member 1 |

四种完整规模 Trace 已实际生成并复现，没有缩减规模。Smoke 用 1000 requests、100 keys 和 capacity=10/20。
Full 的 48 个计划组合全部 PENDING，真实测量数为 0。结果目录为：

```text
data/results/week2/week2_smoke_001/
data/results/week2/week2_full_001/
  performance_results.csv       # 只有表头，没有虚构的指标行
  cache_size_results.csv        # 同 schema 的排序视图
  experiment_config.json
  environment_info.txt
  algorithm_status.json
  experiment_plan.csv          # Full 48 个 PENDING 组合
  trace_manifest.json
  smoke_results.csv
  smoke_plan.csv
  validation.json
  source_hashes.json
  artifact_hashes.json
```

输出以 run_id 隔离，不会覆盖旧目录；复跑时省略 `--run-id` 自动生成新标识，或手动提供新名称。
算法交付后先跑全部测试，再用新标识运行 Smoke/Full，建议保留 `--require-all` 防止将部分完成误认为完整结果。

已发现的问题：三个成员模块未交付；S3FIFO 的内部队列/频率尚不能核查；默认 python 是 3.9，必须使用 3.10+。
Small/Main 大小是目标而非冷启动时的独立硬上限；官方 C 快照与论文的频率处理细节需由 Member 1 明确核对。
详见 [分析记录](docs/week2_results.md) 和 [算法接入/Member 3 交接](docs/week2_integration.md)。
本周未运行真实 Trace、原生多线程吞吐量、最终绘图或 Week 3 Small Queue 5%/10%/20% 参数研究。

## 仓库初始化目录

仓库原有目录占位文件保持保留。当前 Member 2 配置位于 `configs/`，实验记录位于 `data/results/week2/`；`experiments/`、`benchmarks/`、`results/` 保留供后续团队工作使用。

### 初始化目录说明

- `src/`：算法与模拟器实现。
- `tests/`：正确性测试。
- `experiments/`：实验脚本与配置。
- `benchmarks/`：基准测试与工作负载说明。
- `results/`：实验结果。
- `docs/`：论文阅读笔记、设计与复现文档。
