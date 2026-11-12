# Week 2 算法接入与 Member 3 数据交接

## 当前交付边界

检查时 `src/algorithms/` 仅有 `__init__.py`。没有编写、下载或替代 Member 1/3 的正式算法。
`src/algorithm_registry.py` 只发现以下三个项目内模块，不会搜索或使用测试替身：

| 名称 | 模块与类 | 负责人 | 当前状态 |
| --- | --- | --- | --- |
| FIFO | `src.algorithms.fifo.FIFO` | Member 3 | PENDING：文件缺失 |
| LRU | `src.algorithms.lru.LRU` | Member 3 | PENDING：文件缺失 |
| S3FIFO | `src.algorithms.s3fifo.S3FIFO` | Member 1 | PENDING：文件缺失 |

注册状态包括：缺失 `PENDING`、导入异常 `ERROR`、尚未充分验证 `UNVALIDATED`、
行为不符 `INVALID`、验收检查通过 `READY`。只有 READY 的算法可进入正式结果。
同名类必须定义在对应成员模块中，不能直接重导出 FakeCache 等测试类冒充实现。
自动检查不是完整算法正确性的证明；Member 1/3 仍需提交算法专项测试与实现说明。

## 适配现有实现

默认按统一签名直接构造；接口不同则在 `src/algorithm_adapters.py` 的 `BUILDERS` 中
登记兼容构造函数，签名为 `(implementation_class, capacity, small_ratio) -> cache`。
无需改写成员算法。非 S3FIFO 的构造函数忽略 small_ratio。

如果成员方法名不同或 bool 语义为 True=Miss，可显式使用
`AccessAdapter(backend, capacity=capacity, method="成员方法名", true_means_hit=False)`。
S3FIFO 适配器另传 `small_ratio`。只有明确约定后才反转 bool，不从对象存在、计数器或 truthy 值猜测命中。
适配后的对象通过 `.backend` 保留原实现，供只读状态检查使用。

工厂的容量在每个实验组合内部绑定；每次重复运行重新构造算法，不复用状态。
算法参数（例如 small_ratio）必须与真实构造参数相符。

## 验收检查

共有检查包含 bool 返回类型、冷缓存、重复访问、独立实例、容量 2/10/100/500/1000/2000、
非法容量处理。FIFO/LRU 检查已知序列：capacity=2、请求 `[0,1,0,2,0]`，
FIFO 预期 `[False,False,True,False,False]`，LRU 最后一项预期 True；另检查 capacity=1 与循环扫描。
这些预期是测试断言，没有实现第二份 FIFO/LRU 算法。

S3FIFO 需要只读 `debug_state()`，或者在 `SNAPSHOTS["S3FIFO"]` 中提供 `(cache) -> dict` 的检查钩子。
钩子可在适配层读取成员已有字段，不能改变队列、频率或准入规则。状态格式：

```python
{
    "small": [...],          # Small 中的对象 ID
    "main": [...],           # Main 中的对象 ID
    "ghost": [...],          # Ghost 中的 ID，不是 resident 数据
    "frequencies": {id: freq, ...},  # 正好覆盖 Small + Main
    "small_capacity": 10,    # 目标大小，以 capacity=100 为例
    "main_capacity": 90,
}
```

若没有可核验状态，算法保留 UNVALIDATED，不会仅凭 bool 返回值被认证为 READY。
检查包括：空队列、resident 总量不超 capacity、Ghost 与 resident ID 不交叠、Ghost 上限、
目标容量取整、计数器 0–3、冷准入 freq=0、命中不立即晋升、freq>1 时驱逐晋升并清零、
freq=1 时快速降级到 Ghost、Ghost 访问为 Miss 并进入 Main、后续 Main 命中及压力序列的状态不变量。
尚未有成员实现，因此上述三个真实算法验收测试目前**跳过**，不能声称已经通过。
Main 的完整再插入顺序、并发与所有极端情况仍需 Member 1 的专项测试和代码审查，自动门禁不替代这些工作。

## 论文与官方源码的核对记录

语义基准为[论文 Algorithm 1 / §4.1](https://jasony.me/publication/sosp23-s3fifo.pdf)：
Ghost 不驻留数据，Small 驱逐时依据 freq>1 晋升，计数器上限为 3，Main 再插入时递减。
Small/Main 的 10%/90% 是目标，冷启动 Small 可以借用空闲容量，不宜强行逐次断言 Small 长度不超过 10%。
检查总 resident 数量和目标容量，不能将 Ghost ID 加到数据容量中。

已阅读[官方快照 S3FIFO.c](https://github.com/Thesys-lab/sosp23-s3fifo/blob/main/libCacheSim/libCacheSim/cache/eviction/S3FIFO.c)。
它在命中路径直接累加频率，在 Main 再插入时使用 `MIN(freq, 3) - 1`；
插入路径的 `obj->S3FIFO.freq == 0` 是比较表达式，疑似笔误，不应机械抄写。
未编译该 C 快照，未将其当作本项目已接入算法。Member 1 应明确以论文语义为基准并记录与快照的差异。

## 运行命令与退出语义

从项目根目录执行：

```powershell
py -3.10 -B -m unittest discover -s tests -v
py -3.10 -B -m src.week2 --phase smoke --run-id my_smoke_run --require-all
py -3.10 -B -m src.week2 --phase full --run-id my_full_run --require-all
py -3.10 -B -m src.week2 --validate-run data/results/week2/my_full_run
```

默认配置为 `configs/week2.json`，可用 `--config` 指定经过验证的配置。
Full 自动先执行 Smoke，Smoke 的缓存不会带入 Full。运行标识可以省略，默认生成 UTC 时间与随机后缀。
显式 run_id 必须是安全目录名，同名目录已存在即拒绝，不覆盖或悄悄追加。

默认命令退出 0 只表示可执行工作和记录已完成，是否有真实测量必须看 `validation.json`。
`--require-all` 在任一算法不是 READY 时退出 2，仍保留诊断记录；导入或运行错误不会伪装成成功性能结果。
运行时异常写入 `failure.json` 并抛出；未生成最终 validation 的目录视为未完成。

## Member 3 的统一 CSV

每次运行保存在 `data/results/week2/<run_id>/`。`performance_results.csv` 与
`cache_size_results.csv` 使用相同 19 列，后者只是按 workload/algorithm/数值 capacity 排序的同一份测量，
不是额外实验或平均值，禁止将二者拼接后重复计数。

```text
run_id,phase,workload,algorithm,seed,num_requests,num_keys,capacity,small_ratio,hits,misses,hit_ratio,miss_ratio,miss_ratio_reduction_vs_fifo,trace_sha256,workload_params,algorithm_params,is_test_data,reproducibility_verified
```

- 四种 workload：`uniform`、`hotspot`、`sequential`、`zipf`。
- algorithm：`FIFO`、`LRU`、`S3FIFO`。S3FIFO 的 small_ratio 固定 0.10，其余为空。
- seed 是实验配置标签，均为 42；Sequential 不使用随机数，以 `workload_params.uses_seed=false` 明确标记。
  这与 Week 1 演示中 Sequential 的空 seed 不同，读取不同阶段时不要混用。
- 所有比例均为 0–1，若图表展示百分数需乘 100 并标注 `%`。
- reduction 只填写 S3FIFO 行，并且存在同 workload/capacity 的 FIFO 且 FIFO_MR>0。
  缺失 baseline、FIFO_MR=0 或其他算法行均为空，不补成 0。
- ordinary reduction = `(FIFO_MR-S3FIFO_MR)/FIFO_MR`，可能小于 -1。
  **不是论文 Fig. 6 指标**。论文对退步的归一化分母使用算法自己的 MR，见[论文 §5.1](https://jasony.me/publication/sosp23-s3fifo.pdf)。
  本周不制作同口径图，不实现或声称使用该完整绘图指标。
- `reproducibility_verified=True` 表示两次全新实例的完整计数结果相同；CSV 只保留一次结果，不把重复检查当独立样本。
- `is_test_data=False` 才是正式测量候选，同时需算法 READY、CSV 验证通过。测试替身只在临时目录中以 True 验证管线。
- Header-only CSV 表示没有测量，不能画为零命中率；PENDING 信息在 `experiment_plan.csv` 中，没有假造的 hits/misses。

## 后续绘图需求（由 Member 3 实现）

1. Hit Ratio vs Cache Size：每个 workload 单独面板，x 为对象容量，y 为 hit_ratio，各算法一条线。
2. Miss Ratio vs Cache Size：同一分组使用 miss_ratio，不混入 Week 1 FakeCache 或 Smoke。
3. Different Algorithms under Different Workloads：固定 capacity 比较各算法，明确 workload、种子、请求数和样本范围。

正式绘图前运行 `--validate-run`；筛选 phase=full、is_test_data=False，确认每组 trace_sha256 相同。
没有实际行、缺少算法或 baseline 时在图注说明，不插值补造。图表只解释 Python 合成 workload，
不能用于声称完成 Official Trace Replication 或 Native Multithreaded Throughput Evaluation。
