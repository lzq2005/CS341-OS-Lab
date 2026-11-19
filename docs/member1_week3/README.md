# Member 1 · Week 3 交付

整理日期为 2026 年 11 月 19 日，依据小组 `main` 中已合并的 PR #7，版本 `e4d25e8`。

## 交付文件

| 文件 | 用途 |
| --- | --- |
| [最终英文技术说明](<最终技术说明 - S3-FIFO Implementation and C Validation.md>) | 供组长合入最终 Replication Report，正文约 836 个英文词，包含算法实现、正确性依据、六组官方 C 版对照、实现差异与复验入口。合稿时按全组 3,000 词限制取舍。 |
| [中文技术说明](<中文技术说明 - S3-FIFO 实现与验证.md>) | 理解和核对英文说明，附三算法结果与 Member 2 参数、消融结果的机制解释。 |
| [英文汇报稿](<英文汇报稿 - Implementation and Validation.md>) | 可用于英文 Presentation 的页面要点和口头讲稿，主体约 3–4 分钟，另有可选机制讨论段落。实际时长以排练为准。 |
| [代码答辩准备](<代码答辩准备 - S3-FIFO 讲稿与问答.md>) | 用中文理解代码、队列示例和常见提问，便于从 C/C++ 过渡到 Python。 |
| [队列演示](demo_s3fifo.py) | 导入小组实际的 S3FIFO 类，打印两段请求的完整队列状态，并核对最终命中数和 Main 顺序。 |

## 复核依据

六组 C/Python 对照数据已逐项核对已合并的 `comparison.csv`。代码讲解对应正式 `s3fifo.py`，示例程序加载真实算法。Main 频率保护消融的 9.360 个百分点来自 Member 2 的三种子均值。Week 2 三算法对比使用单种子，与 Week 3 三种子结果分别标明。正式英文图注和全组图表编排由 Member 3 统一整合。

本次为已有实现与验证结果的技术交付。官方模拟器的原始脚本、输入准备、六组 CSV 和日志已随 PR #3 进入 `main`，可通过下列入口复验。 [原始复验材料](https://github.com/lzq2005/CS341-OS-Lab/tree/e4d25e89054be5db8ea9e913b49f3ddbe14f8f4e/experiments/member1-week2-libcachesim) · [Member 2 参数和消融报告](https://github.com/lzq2005/CS341-OS-Lab/blob/e4d25e89054be5db8ea9e913b49f3ddbe14f8f4e/docs/week3_member2_report.md)

## 运行队列演示

本地材料保持与 `CS341-OS-Lab` 位于同一级时，可在本文件夹运行：

```powershell
python -B demo_s3fifo.py
```

文件夹布局不同时，用 `--repo` 显式指定小组仓库。GitHub 中本材料位于 `docs/member1_week3/`，从仓库根目录运行：

```bash
python -B docs/member1_week3/demo_s3fifo.py --repo .
```

两段演示分别应显示 `hits=3, misses=6` 和 `hits=1, misses=9`，最后输出 `Both queue demonstrations passed.`。
