# Week 2 · Member 1 S3-FIFO 验证记录

2026 年 11 月 13 日在 `member1-week1-s3fifo` 分支的 `f0db942` 上完成 Python 验证。小组框架将 S3-FIFO 标为 `READY`。当次全仓测试通过 97 项，FIFO 和 LRU 的实现验收各跳过 1 项。11 月 14 日在 Ubuntu 编译并运行作者的 C 模拟器，完成同一段 Twitter 样例的六组对照。

## 对照论文和作者源码

论文 §4.1 与 Algorithm 1 用来核对三条核心规则。Small 或 Main 中的数据命中时，计数加一、最多为 3，队列顺序不动。Small 淘汰时，计数至少为 2 的对象晋升到 Main 并清零，其余对象只把 ID 留在 Ghost。Main 淘汰时，有计数的对象减一后移到队尾，继续寻找计数为 0 的对象。Python 版通过 `access`、`_evict_small` 和 `_evict_main` 实现这三条规则。 [论文 §4.1 与 Algorithm 1](https://jasony.me/publication/sosp23-s3fifo.pdf#page=6) · [本次核对的小组实现](https://github.com/lzq2005/CS341-OS-Lab/blob/f0db942e85f04e9f1e32a861a001ffb0027ed63f/src/algorithms/s3fifo.py)

| 核对项 | 小组 Python 实现 | 作者 C 快照 |
| --- | --- | --- |
| 容量 | 按对象数计。Small 目标至少 1，Main 至少 1。Ghost 上限为 Main 目标。 | 按字节分配 Small、Main 和 Ghost，默认比例为 10%、90%、90%。普通 Small 插入会检查对象字节数。 |
| Ghost 命中 | 腾空间前先记下 Ghost 命中并删除该 ID，腾出空间后插入 Main。这次返回 miss。 | `S3FIFO_find` 先移除 Ghost 条目并记录标志，随后 `S3FIFO_insert` 根据标志选队列。 |
| 晋升与计数 | 新插入及 Small 晋升的对象都从 0 开始。数据命中时封顶 3。 | Small 晋升阈值默认也是 2。命中路径直接累加，Main 重新入队时用 `MIN(freq, 3) - 1`。插入函数末尾的 `freq == 0` 是比较表达式，仅凭该行不能确认计数初始化。 |
| 从哪边腾空间 | 缓存满时，Small 达到目标就先淘汰 Small。Small 晋升使 Main 超过目标时也会淘汰 Main。 | Main 字节数超目标或 Small 为空时从 Main 淘汰，其余从 Small 淘汰。 |

对照的是课程目录作者 ZIP 的快照 `6bc49d9`。论文伪代码的插入步骤先腾空间，再查 Ghost。小组代码采用作者 C 快照的检查顺序。以容量 4、Small 比例 50%、访问 `0 1 2 3 4 5 0` 为例，最后一次访问前 Ghost 为 `[0, 1]`。若先淘汰，ID `2` 会挤掉 Ghost 中的 `0`。实跑中先记下 `0` 的 Ghost 命中，最后一次请求返回 miss，同时 `0` 进入 Main，Ghost 变成 `[1, 2]`。因此逐请求比较时要记录 Ghost 顺序与容量口径。 [作者 C 快照](https://github.com/Thesys-lab/sosp23-s3fifo/blob/6bc49d9630572721b41cd08adfa982775f3cb1de/libCacheSim/libCacheSim/cache/eviction/S3FIFO.c)

## 逐请求核对

下表队列均为从最旧到最新，`0(2)` 表示对象 0 的计数为 2。

容量 4、Small 比例 25%。序列 `0 0 0 1 2 3 4 1 1`，共 3 次命中、6 次未命中。

| 步骤 | 请求 | 返回 | Small | Main | Ghost | 核对点 |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | 0 | miss | 0(0) | 空 | 空 | 冷请求进入 Small |
| 2 | 0 | hit | 0(1) | 空 | 空 | Small 命中加一 |
| 3 | 0 | hit | 0(2) | 空 | 空 | 计数达到 2，等淘汰时再晋升 |
| 4 | 1 | miss | 0(2), 1(0) | 空 | 空 | Small 可以先占用空闲空间 |
| 5 | 2 | miss | 0(2), 1(0), 2(0) | 空 | 空 | 新对象入队 |
| 6 | 3 | miss | 0(2), 1(0), 2(0), 3(0) | 空 | 空 | 缓存达到总容量 |
| 7 | 4 | miss | 2(0), 3(0), 4(0) | 0(0) | 1 | 0 晋升清零，1 被逐出以腾出位置 |
| 8 | 1 | miss | 3(0), 4(0) | 0(0), 1(0) | 2 | Ghost 中只有 1 的 ID，这次重新装入 |
| 9 | 1 | hit | 3(0), 4(0) | 0(0), 1(1) | 2 | 现在 1 的数据在 Main |

容量 4、Small 比例 50%。序列 `0 1 2 3 4 0 1 2 0 5`，共 1 次命中、9 次未命中。第 9 步后 Small 为 `[4(0)]`，Main 为 `[0(1), 1(0), 2(0)]`，Ghost 为 `[3]`。第 10 步请求 5 时，Small 低于目标 2，先查 Main。0 的计数由 1 减为 0 并移到队尾，接着淘汰 1。最终 Small 为 `[4(0), 5(0)]`，Main 为 `[2(0), 0(0)]`，Ghost 仍为 `[3]`。

在包含 `src/algorithms/s3fifo.py` 的小组仓库根目录用 PowerShell 重跑两段序列及 Ghost 边界例子。本机的仓库位于「复现论文」下的 `CS341-OS-Lab` 文件夹。

```powershell
@'
from src.algorithms.s3fifo import S3FIFO

cases = (
    (0.25, (0, 0, 0, 1, 2, 3, 4, 1, 1)),
    (0.50, (0, 1, 2, 3, 4, 0, 1, 2, 0, 5)),
    (0.50, (0, 1, 2, 3, 4, 5, 0)),
)
for ratio, keys in cases:
    cache = S3FIFO(capacity=4, small_ratio=ratio)
    print("small_ratio =", ratio)
    for step, key in enumerate(keys, 1):
        hit = cache.access(key)
        print(step, key, "hit" if hit else "miss", cache.debug_state())
    print("hits:", cache.hits, "misses:", cache.misses)
'@ | python -B -
```

## Twitter 样例冒烟验证

使用作者 ZIP 中的 `libCacheSim/data/twitter_cluster52.csv`。跳过表头，按原顺序取前 10,000 条请求，只读取第二列对象 ID，共 3,439 个不同对象。每组从空缓存开始，每个对象占一个槽位，全部请求均计入统计。

| 容量（对象数） | Small 比例 | Hits | Misses | Miss ratio |
| ---: | ---: | ---: | ---: | ---: |
| 100 | 5% | 4596 | 5404 | 54.04% |
| 100 | 10% | 4756 | 5244 | 52.44% |
| 100 | 20% | 4866 | 5134 | 51.34% |
| 500 | 5% | 5890 | 4110 | 41.10% |
| 500 | 10% | 5927 | 4073 | 40.73% |
| 500 | 20% | 5957 | 4043 | 40.43% |

在仓库根目录重跑。脚本从仓库上一级读取作者 ZIP，按十进制 ID 加换行计算输入哈希，便于核对是否用了同一段轨迹。

```powershell
@'
import csv
import hashlib
import io
from itertools import islice
from pathlib import Path
from zipfile import ZipFile

from src.algorithms.s3fifo import S3FIFO

archive = next(Path.cwd().parent.glob("sosp23-s3fifo-main*.zip"))
entry = "sosp23-s3fifo-main/libCacheSim/data/twitter_cluster52.csv"
with ZipFile(archive) as source, source.open(entry) as raw:
    stream = io.TextIOWrapper(raw, encoding="utf-8")
    assert next(stream).strip() == "# time, object, size, next_access_vtime"
    keys = [int(row[1]) for row in islice(csv.reader(stream), 10000)]
assert len(keys) == 10000
print("unique IDs:", len(set(keys)))
digest = hashlib.sha256("".join(f"{key}\n" for key in keys).encode()).hexdigest()
assert digest == "0b714cd0088b2225b0c857a1c7024380b72f453a987990c4fdfc5fdb318e3b06"

for capacity in (100, 500):
    for ratio in (0.05, 0.10, 0.20):
        cache = S3FIFO(capacity, ratio)
        for key in keys:
            cache.access(key)
        assert cache.hits + cache.misses == len(keys)
        print(capacity, ratio, cache.hits, cache.misses, f"{cache.miss_ratio:.2%}")
'@ | python -B -
```

## 作者 libCacheSim 与 Python 对照

在 Ubuntu 虚拟机用 GCC 15.2.0 编译作者快照 `6bc49d9` 的 `cachesim`。使用相同的 10,000 个按时间顺序排列的对象 ID，容量按对象数计，零预热。输入转为 `oracleGeneral` 二进制格式，保留原时间戳，每条请求的对象大小设为 1。每个 Small 比例同时传入容量 100 和 500，走模拟器的多缓存入口，确保第一批时间戳为 0 的请求也计入结果。C 版只改 `fifo-size-ratio`，Ghost 比例和晋升阈值沿用作者默认值。

| 容量（对象数） | Small 比例 | Python 未命中率 | 作者 C 版未命中率 | C − Python（百分点） |
| ---: | ---: | ---: | ---: | ---: |
| 100 | 5% | 54.04% | 54.13% | +0.09 |
| 100 | 10% | 52.44% | 52.42% | −0.02 |
| 100 | 20% | 51.34% | 51.13% | −0.21 |
| 500 | 5% | 41.10% | 41.10% | 0.00 |
| 500 | 10% | 40.73% | 40.73% | 0.00 |
| 500 | 20% | 40.43% | 40.33% | −0.10 |

六组日志都显示处理了 10,000 条请求。两组汇总未命中率相同，其余四组的绝对差在 0.02 至 0.21 个百分点之间。这次只核对总未命中率，尚未逐请求比较 C 版和 Python 版的命中结果，也没有单独测定各项实现差异对结果的影响。FIFO、LRU、S3-FIFO 的小组正式对比另行运行。

在准备好输入的 Ubuntu 目录下执行 `bash run.sh` 可重跑。脚本输出 `configure.log`、`build.log`、三个 `cachesim-*.log` 和 `comparison.csv`。C 版对照的核心命令如下。 [复验脚本、准备步骤和原始日志](../experiments/member1-week2-libcachesim/README.md) · [作者复现指南](https://github.com/Thesys-lab/sosp23-s3fifo/blob/6bc49d9630572721b41cd08adfa982775f3cb1de/doc/AE.md)

```bash
for ratio in 0.05 0.10 0.20; do
  ./cachesim twitter52-first10000.oracleGeneral.bin oracleGeneral S3FIFO 100,500 \
    --ignore-obj-size 1 --warmup-sec 0 --num-thread 1 \
    --eviction-params "fifo-size-ratio=$ratio"
done
```
