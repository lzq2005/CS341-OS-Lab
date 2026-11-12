# Week 2 运行记录索引

真实性能实验状态：**PENDING**，FIFO/LRU/S3FIFO 成员实现文件尚未提供。

- [week2_smoke_001](week2_smoke_001/validation.json)：24 个计划组合，0 条真实测量；严格模式退出 2。
- [week2_full_001](week2_full_001/validation.json)：48 个计划组合，0 条真实测量；完整规模输入检查完成。

各目录中的 `performance_results.csv` 和 `cache_size_results.csv` 目前只有统一表头。
这不是零命中率或零缺失率数据，不能用作性能图表或算法排名。
输入生成与 SHA-256 复现检查结果见各目录的 `trace_manifest.json`，
逐组合缺失状态见 `experiment_plan.csv`，成员接入情况见 `algorithm_status.json`。

运行标识不可复用；同名目录已存在时运行器会报错，保护已有记录。
算法交付后，使用新 run_id 重跑，详见 [接入说明](../../../docs/week2_integration.md)。
