# 实验图表

图表以实际原始数据生成。源数据为九轮容量记录和独立的检索质量实验，图内时间统一以毫秒表示。[原始数据和复现说明](../../../benchmarks/results/stage6/README.md) · [绘图源代码](../../../benchmarks/stage6_charts.py)

| 图号 | 文件 | 图注 |
| --- | --- | --- |
| 图 8-1 | [检索质量](01-retrieval-quality.png) | 对 36 条测试查询按方法计算 P@5、Recall@10、MRR 和分级 NDCG@10 的宏平均 |
| 图 8-2 | [数据规模与检索延迟](02-query-scale.png) | 分别计算三轮热请求的 P95，再取各规模中位数 |
| 图 8-3 | [SQL 优化前后](03-index-comparison.png) | Large 相同数据上的索引对照与分页重写，按三轮 P95 中位数绘制 |
| 图 8-4 | [数据规模与峰值工作集](04-memory-scale.png) | 显示各规模进程峰值工作集的三轮中位数和最小至最大范围 |
| 图 8-5 | [并发响应](05-http-concurrency.png) | 4 线程 Waitress 处理混合读流量，比较 1、4、8 客户端三轮 P95 中位数 |

数据质量统计表和系统测试汇总表位于报告第八章和第九章。[综合报告](../../course_design_report.md)
