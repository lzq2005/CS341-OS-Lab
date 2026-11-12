# 统一算法接口（Week 1）

这份文档定义三位成员交付 Python 模块时的接口。Week 1 只建立约定，不包含算法实现。
项目参考：[官方仓库](https://github.com/Thesys-lab/sosp23-s3fifo)、
[论文](https://jasony.me/publication/sosp23-s3fifo.pdf)。下述参数验证与极小容量取整是本项目的工程约定。

## 模块与构造函数

| 成员 | 后续模块 | 构造函数 |
| --- | --- | --- |
| Member 1 | `src/algorithms/s3fifo.py` | `S3FIFO(capacity=100, small_ratio=0.10)` |
| Member 3 | `src/algorithms/fifo.py` | `FIFO(capacity=100)` |
| Member 3 | `src/algorithms/lru.py` | `LRU(capacity=100)` |

每个构造函数必须产生空缓存。不同实例之间不得共享 resident objects、队列、Ghost 或频率计数。
建议公开只读配置属性 `capacity`；S3FIFO 必须公开 `small_ratio`，供框架记录实际配置和重建实例。
配置属性不应在 `access()` 中变化。框架不要求 `reset()`、内部队列访问或内部命中计数接口。

## access(key) -> bool

- `True`：访问前对象的数据已驻留在缓存中，属于 Cache Hit。
- `False`：访问前对象的数据不在缓存中，属于 Cache Miss；按该算法规则处理准入与替换。
- 每次请求只能调用一次 `access()`；返回值必须是 Python `bool`，不能返回 `1`、`0`、`None` 或元组。
- 对象 ID 为非负 Python 整数，不接受 `bool`；类型非法抛出 `TypeError`，负 ID 抛出 `ValueError`。
- Ghost 中只有 ID、没有对象数据，因此仅命中 Ghost 仍然是 Cache Miss。
- 算法不负责 workload 生成、打印、CSV 写入或图表绘制。

## capacity 与参数边界

`capacity` 单位为**缓存对象数量**，每个对象视为等大小。它不是字节、MB 或 Ghost ID 数量。
实际驻留的数据对象总数在每次 `access()` 返回后必须不超过 `capacity`。

| 参数 | 合法值 | 非法处理 |
| --- | --- | --- |
| `capacity` | Python 整数，FIFO/LRU 至少 1，S3FIFO 至少 2 | 非整数及 bool：`TypeError`；低于最小值：`ValueError` |
| `small_ratio` | 有限实数，`0 < small_ratio < 1` | 非数字及 bool：`TypeError`；NaN、无穷、越界：`ValueError` |

`small_ratio` 默认 `0.10`，接口必须能接收 `0.05`、`0.20`。Week 1 不进行参数性能实验。

极小容量的项目约定：

1. FIFO/LRU 的 `capacity=1` 有效，最多保留一个对象。
2. S3FIFO 为了保留非空 Small/Main 两个数据队列，`capacity=1` 明确拒绝，抛出 `ValueError`，不隐式切换算法。
3. S3FIFO 在 `capacity>=2` 时使用
   `small_capacity = max(1, min(capacity - 1, floor(capacity * small_ratio)))`，
   `main_capacity = capacity - small_capacity`。
   例如 `capacity=2`、默认比例时为 `1+1`；`capacity=100` 时为 `10+90`。
   取整后实际比例与请求比例可能不同，后续分析必须说明。
4. Ghost Queue 只记录已驱逐对象 ID 与必要元数据，不保存对象数据，不占用上述实际数据容量。
   Member 1 需在交付说明中记录 Ghost 的有限长度上限及维护规则，并对照论文验证；本周不实现其内部行为。

## 实验生命周期

首选传递无参数工厂（在闭包中绑定构造参数）：

```python
# 接入成员实现后才使用，本周这些模块尚不存在。
factory = lambda: S3FIFO(capacity=100, small_ratio=0.10)
```

工厂每次必须返回一个全新空缓存，不能返回单例或预热实例。
框架每次运行调用一次工厂；比较入口会拒绝不同工厂返回同一对象。
通用框架无法检查任意实现的隐藏状态，工厂必须遵守此约定。

`run_experiment()` 也接收算法实例作为配置模板：它调用
`type(template)(capacity=capacity, **algorithm_params)` 创建空实例，绝不访问模板本身。
模板公开的 `small_ratio` 默认会被保留，可由 `algorithm_params` 显式覆盖。
实验的显式 `capacity` 决定新实例容量。其他构造参数通过 `algorithm_params` 提供。
不能用该签名重建的类应使用工厂。

工厂的 `algorithm_params` 用于记录配置，不能替代工厂内部的构造参数。
如缓存公开对应属性，框架会检查它与声明的参数、容量一致，拒绝不一致的元数据。
没有公开的配置属性无法自动核对，调用方须确保准确。

## Member 1/3 接入前检查

- 按上述模块路径、类名、构造函数与返回类型交付，不改实验计数逻辑。
- 独立完成算法正确性测试：冷启动、重复访问、驱逐、容量上限、极小容量和实例隔离。
- Member 1 另行对照论文验证 Ghost、晋升与计数器行为；本周 FakeCache 测试不验证这些逻辑。
- 为每种算法建立全新实例工厂，将同一个已生成 trace 交给 `compare_algorithms()`。
- 接入后先运行全部现有测试，再增加算法专项测试；之后才安排 Week 2 的正式实验。

## Week 2 核对补充

上述 small_capacity/main_capacity 定义目标分区大小，不能据此在冷启动时强行将 Small 长度限制为目标值。
论文伪代码允许 Small 在总缓存未满时使用空闲空间；检查实际数据容量时应核对 Small + Main 总量。
Week 2 的成员实现发现、兼容适配和只读状态验收要求见 [接入文档](week2_integration.md)。
当前三个算法仍为 PENDING，尚无真实算法行为验收成功记录。
