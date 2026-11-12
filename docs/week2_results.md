# Week 2 Performance Evaluation — PENDING

计划阶段：2026/11/16–11/22。实际检查与运行发生在 2026/11/09（Asia/Shanghai），
运行记录使用真实 UTC 时间，没有将计划周日期写成实际执行日期。

## 当前结论

Week 2 可独立执行的框架、配置、输入准备、验证和交接已完成。
三个算法文件均未交付，**真实性能实验尚未执行，测量行数为 0，48 个完整配置组合全部 PENDING**。
没有使用 FakeCache、MockCache、官方 C 程序或临时 Python 替代算法填充正式结果。

| 算法 | 当前状态 | 阻塞 |
| --- | --- | --- |
| FIFO | PENDING | `src/algorithms/fifo.py` 未提供，等待 Member 3 |
| LRU | PENDING | `src/algorithms/lru.py` 未提供，等待 Member 3 |
| S3FIFO | PENDING | `src/algorithms/s3fifo.py` 未提供，等待 Member 1 |

## 已实际执行的检查

环境：Windows、Python 3.10.11，标准库依赖。默认 `python` 是 3.9.13，实际命令明确使用 `py -3.10`。
Week 1 基线 56/56 通过；新增检查后发现 86 项测试，其中 **83 通过、3 跳过、0 失败、0 错误**。
跳过的是 FIFO、LRU、S3FIFO 的真实成员实现验收，不是把缺失实现算作通过。
原 Workloads、实验运行器、原 13 项测试和 Week 1 FakeCache CSV 均保留。

```powershell
py -3.10 -B -m unittest discover -s tests -v
py -3.10 -B -m src.week2 --phase smoke --run-id week2_smoke_001 --require-all
py -3.10 -B -m src.week2 --phase full --run-id week2_full_001
py -3.10 -B -m src.week2 --validate-run data/results/week2/week2_smoke_001
py -3.10 -B -m src.week2 --validate-run data/results/week2/week2_full_001
```

Smoke 严格模式退出 **2**，正确报告算法缺失；其 24 个计划组合全部 PENDING。
Full 命令退出 0，表示独立工作与记录成功，但 `validation.json` 的 status 和 performance_evaluation 均为 PENDING。
Full 内部也先做 Smoke 检查，没有把 Smoke 缓存或结果带入正式规模。
两次独立 `--validate-run` 均通过 CSV 结构、文件摘要和输入重新生成检查；性能测量仍为 PENDING。

## 实际配置与输入结果

正式配置未缩减：100,000 requests、10,000 keys、seed=42、capacity=100/500/1000/2000、
S3FIFO small_ratio=0.10、无预热。四种输入每种生成两次并比较完整序列，之后再次独立重新生成核对 hash。
Smoke 使用 1,000 requests、100 keys、capacity=10/20，只用于小规模预检，不代替完整配置。

| Full workload | 实际请求数 | 声明键空间 | 观察到的不同 ID 数 | Trace SHA-256 |
| --- | ---: | ---: | ---: | --- |
| Uniform | 100000 | 10000 | 10000 | `c82af7c05fbe31bf5549fba2d89406563a34286980578857144c4fab1aebaada` |
| Hotspot 80/20 | 100000 | 10000 | 9344 | `958d4044d372aebf0f79202cd0712eed142d67def7f9d291c17fc5d46daa516c` |
| Sequential | 100000 | 10000 | 10000 | `e14270a75c5f3b8c17006cb320aca575b9556cc14e7f239fc00c6107af79b4b8` |
| Zipf alpha=1.0 | 100000 | 10000 | 8611 | `dc62441a8e91cd6020c450847b891fc3cd6e673886cc53d338a44bdc8a181350` |

这些是**实际输入统计**，不是缓存命中率。声明键空间始终为 10,000，不能用观察到的不同 ID 数替换。
Sequential 在 Week 2 的 seed=42 是配置标签；其生成过程确定性、不使用 seed，manifest 已明确记录。
输入保存在内存中，落盘的是参数、前 10 个 ID、不同 ID 数和摘要；没有下载真实 trace。

## 输出记录

完整记录目录：`data/results/week2/week2_full_001/`，Smoke：`data/results/week2/week2_smoke_001/`。

| 文件 | 当前内容 |
| --- | --- |
| `performance_results.csv` | 19 列统一表头，0 条测量 |
| `cache_size_results.csv` | 相同 schema，0 条测量 |
| `experiment_config.json` | 实际配置、运行标识、阶段、时间、两次重复验证策略 |
| `environment_info.txt` | Python 版本、解释器路径、操作系统、计量范围 |
| `experiment_plan.csv` | Full 48 个组合全部 PENDING，含负责人缺失原因 |
| `algorithm_status.json` | 三个缺失算法的状态，无验收成功记录 |
| `trace_manifest.json` | Smoke + Full 共 8 个输入摘要及复现检查 |
| `smoke_results.csv` / `smoke_plan.csv` | 0 条测量、24 个待运行组合 |
| `validation.json` | CSV 完整性 PASS，测量 0、真实性能 PENDING |
| `source_hashes.json` | 运行时 src 与 configs 的 SHA-256 |
| `artifact_hashes.json` | 各记录文件摘要，后续校验使用 |

每次运行使用独立目录，已有 run_id 不覆盖；目录无 validation 或存在 failure.json 时不可视为成功记录。
正式数据验证检查计数守恒、非空比例和为 1、合法范围、比例算式、预期行完整性、重复行、容量参数、
输入摘要和普通 Miss Ratio Reduction。当前正式表为空，所以**没有实际算法指标可供验证或比较**；
这些验证逻辑另通过明确标记的测试替身在临时目录测试。

## 六个性能问题的状态

| 问题 | 当前回答 |
| --- | --- |
| 哪个算法 Hit Ratio 最高？ | Pending：没有正式测量，无法排名。 |
| S3-FIFO 在哪些 workload 更有优势？ | Pending：不能从 workload 名称推断实际优势。 |
| Cache Capacity 增大后如何变化？ | Pending：容量配置和传递已验证，没有命中率趋势数据。 |
| 为什么 Hotspot 和 Sequential 可能不同？ | 从输入定义看，前者按概率集中访问固定热集合，后者循环扫描整个键空间；这是机制解释，尚不是实验结论。 |
| S3-FIFO 是否不如 FIFO/LRU？ | Pending：没有对比数据，不能认定其始终更好。 |
| 是否符合 Quick Demotion？ | Pending：需先核对真实 S3-FIFO 的 Ghost、Small 驱逐与计数器行为，再结合实际测量分析。 |

普通 Reduction 在 FIFO_MR>0 时使用 `(FIFO_MR-S3FIFO_MR)/FIFO_MR`。
未得到 FIFO/S3FIFO 结果，因此没有 Reduction 数值。
[论文 Fig. 6](https://jasony.me/publication/sosp23-s3fifo.pdf) 对负向改进采用另一分母，本项目没有制作该图或混用其指标。

## 四类工作必须分开

| 范围 | 当前状态 |
| --- | --- |
| Python Algorithm Implementation | 等待三个成员实现；未代写 |
| Synthetic Workload Evaluation | 输入与框架完成，真实算法测量 PENDING |
| Official Trace Replication | 未执行，本周不要求 |
| Native Multithreaded Throughput Evaluation | 未执行，本周不要求 |

没有记录模拟耗时，也没有用 Python 单线程执行速度推断原论文的多线程吞吐量优势。
正式绘图数据协议与接入说明见 [Week 2 交接文档](week2_integration.md)。

## 阻塞解除与 Week 3 前置条件

1. Member 3 提供 FIFO/LRU，Member 1 提供 S3FIFO；保持职责边界，不用本地替代实现填数据。
2. 如接口不同，补兼容 builder；S3FIFO 补只读状态映射，核对 Ghost、Small/Main 目标、频率与晋升。
3. 真实算法专项测试通过，三个动态验收测试不再跳过，注册状态为 READY。
4. 使用新 run_id 重跑 Smoke、Full（建议 `--require-all`），验证预期 48 条正式结果与重现性。
5. 根据真实 CSV 更新本文件中的六个问题，与 Member 3 完成数据交接。
6. 在以上条件满足前，不开展 Week 3 的 5%/10%/20% Small Queue 参数研究；本周仅固定 10%。
