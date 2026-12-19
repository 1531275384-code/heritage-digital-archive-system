# 阶段 6 实验记录

本目录由被测提交 `030eed0b3cfeed4d45b314b019c806f7acc32e72` 的实验程序生成。固定种子为 2026，数据均为课程模拟档案。数据库和媒体实验在独立临时目录运行。报告详述实验方法、统计口径和结果。[实验报告](../../../docs/experiment_report.md) · [系统测试报告](../../../docs/test_report.md) · [图表](../../../docs/report_assets/stage6/README.md)

## 数据文件

| 文件 | 内容 |
| --- | --- |
| `retrieval_quality.json` | 三级相关性标注、验证集四组权重、最终测试排名、全部计时及汇总 |
| `retrieval_summary.csv`、`retrieval_by_query.csv`、`retrieval_timing.csv` | 按方法和查询分别汇总的指标，以及逐轮耗时 |
| `graph_correctness.json`、`provenance_cases.json`、`quality_cases.json` | 受控样本的断言、期望、真实输出、路径、证据和批次诊断，各有同名断言 CSV |
| `capacity-{small,medium,large}-{1,2,3}.json` | 九轮独立运行的环境、业务行数、指纹、SQL 参数与计划、原始观测值、文件大小和资源指标 |
| `capacity_summary.csv` | 将九轮结果展开为每个规模、轮次、工作负载的长表 |
| `system_tests.json`、`system_tests.csv` | unittest 全量发现的通过状态及逐用例耗时 |
| `browser.json` | Playwright 浏览器真实业务流程的环境、版本与断言输出 |

## 复现命令

先按仓库 README 完成 Windows 环境配置并激活虚拟环境。各实验写入新目录。容量轮次顺序运行可减少互相争用 CPU。命令从仓库根目录执行。

```powershell
$target = 'benchmarks/results/local-stage6'
foreach ($round in 1..3) {
    foreach ($scale in @('small','medium','large')) {
        python -m benchmarks.stage6_capacity --size $scale --round $round --samples 30 --output "$target/capacity-$scale-$round.json"
        if ($LASTEXITCODE -ne 0) { throw "Capacity experiment failed: $scale round $round" }
    }
}
python -m benchmarks.stage6_search --output $target --rounds 3
python -m benchmarks.stage6_cases --output $target
python -m benchmarks.stage6_system --output $target
```

已有可用的 Microsoft Edge 时，将 `HERITAGE_TEST_BROWSER` 指向其执行文件。Node 所用环境需要可解析 Playwright。设置好后执行 `node scripts/verify_web_workflows.cjs`。最后一行是可归档的场景输出。可用 Playwright 自带 Chromium 来复验相同业务，浏览器条件应记录在结果中。

图表脚本使用额外的 Pillow 和支持中文的字体。使用 Microsoft YaHei 重建本轮图表的命令如下。

```powershell
python -m pip install Pillow
python -m benchmarks.stage6_charts --results $target --assets 'docs/report_assets/local-stage6' --font 'C:/Windows/Fonts/msyh.ttc'
```

计时采用墙钟单调计时器。P95 为升序样本第 ⌈0.95n⌉ 项，吞吐量为样本量除以批次墙钟秒。Windows 进程峰值使用工作集，Python 操作的分配峰值另计。完整批次、不同轮次和逐条样本均可在对应 JSON 中查到。复验会记录执行当时的本地 Git SHA 与软件版本。
