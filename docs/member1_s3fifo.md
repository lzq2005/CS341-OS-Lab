# CS341 S3-FIFO 算法实现与测试

## 运行与接入

在仓库根目录运行以下命令。项目使用 Python 3.10 或更新版本，仅依赖标准库。

```bash
python -B -m unittest -v tests.test_s3fifo
python -B -m unittest discover -s tests -v
```

实验框架自动发现 `src/algorithms/s3fifo.py` 中的 `S3FIFO` 类。`capacity` 是最多可缓存的对象数，每个对象占一个槽位，最小容量为 2。与 FIFO、LRU 对比时，使用相同的对象容量和访问序列，每次实验创建新的缓存实例。

```python
from src.algorithms.s3fifo import S3FIFO

cache = S3FIFO(capacity=100, small_ratio=0.10)
for key in [0, 1, 0]:
    print(cache.access(key))  # False, False, True

print(cache.hits, cache.misses, cache.miss_ratio)  # 1, 2, 0.666...
```

`access(key)` 接受非负整数对象 ID，只有对象已经在 Small 或 Main 时才返回 `True`。Ghost 命中会重新装入对象，因此计作一次 miss。`miss_ratio` 的取值范围是 0 到 1，尚无访问时返回 0。参数实验可以将 `small_ratio` 依次设为 `0.05`、`0.10` 和 `0.20`。验收框架可通过 `debug_state()` 查看队列顺序、频率及容量目标，返回值是缓存状态的副本。

## 队列规则

| 队列 | 行为 |
| --- | --- |
| Small | 普通 miss 进入队尾，计数从 0 开始。淘汰时检查最早进入的对象。计数至少为 2 时移入 Main 并清零，否则释放对象并把 ID 记入 Ghost。 |
| Main | 接收 Small 晋升的对象和 Ghost 命中的对象。淘汰时，计数为 0 的对象直接移除。计数大于 0 的对象减 1 后移到队尾，继续检查下一项。 |
| Ghost | 按 FIFO 保存从 Small 淘汰的对象 ID。再次访问该 ID 时删除历史记录，并将对象直接装入 Main。 |

命中 Small 或 Main 时，计数加 1，最大为 3，队列顺序保持原样。Small 和 Main 共享总容量。两者的目标大小分别为 `max(1, min(capacity - 1, int(capacity * small_ratio)))` 和剩余槽位数，Ghost 的上限为 Main 的目标大小。启动时可以先用 Small 填满缓存。总容量已满时，Small 达到其目标大小就优先从 Small 淘汰，否则从 Main 淘汰。处理 Small 晋升时，若 Main 超过目标大小，也会执行 Main 淘汰。

## 论文与官方代码对照

- Python 版依据论文 §4.1 和 Algorithm 1，使用饱和计数、Small 晋升时清零，并按 Small 的占用量选择优先淘汰的队列。
- 官方 `libCacheSim` 的 `S3FIFO.c` 以字节计容量，按 Main 是否超目标或 Small 是否为空选择淘汰队列。Python 版沿用了官方代码在淘汰前识别并移除 Ghost 命中记录的顺序。两版的逐请求结果可能因淘汰规则和容量单位而异。
- Python 版面向单线程、等大小对象的未命中率实验。论文图 8 的吞吐量对应 CacheLib 多线程基准，不能由此处的正确性测试推得。

测试覆盖计数封顶、命中时队列顺序、Small 晋升和淘汰、Ghost 命中及过期、Main 再插入及淘汰、容量下限、非法输入、验收快照隔离以及固定种子随机序列下的容量与计数约束。

参考资料

- Yang et al., *FIFO Queues Are All You Need for Cache Eviction*, SOSP 2023, §4.1, Algorithm 1. [论文 DOI](https://doi.org/10.1145/3600006.3613147)
- Thesys-lab, SOSP 2023 artifact. [官方 S3FIFO.c](https://github.com/Thesys-lab/sosp23-s3fifo/blob/main/libCacheSim/libCacheSim/cache/eviction/S3FIFO.c)
