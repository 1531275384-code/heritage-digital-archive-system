"""Build the stage 6 charts and CSV summaries from experiment outputs (Pillow)."""
import argparse
import csv
from pathlib import Path
import json
from math import ceil, floor, log10
from statistics import median

from PIL import Image, ImageDraw, ImageFont

SIZES = ("small", "medium", "large")
METHODS = {"literal": "SQL 字面匹配", "single": "单字段 TF-IDF", "weighted": "多字段 TF-IDF"}
QUERIES = {"authorization_history": "授权日志",
           "project_region_category": "地区与类别",
           "work_join_filters": "多表 JOIN",
           "public_offset_page": "公开作品分页",
           "graph_project_neighborhood": "桥表邻接"}
COLORS = ("#197568", "#3664A5", "#A54A39")
FONT_SIZES = (18, 20, 23, 26, 34)
W, H = 1380, 630
X0, X1, Y0, Y1 = 115, 1320, 134, 500


def load(path):
    return json.loads(path.read_text(encoding="utf-8-sig"))


def capacity_groups(folder):
    groups = {size: [load(folder / f"capacity-{size}-{i}.json") for i in (1, 2, 3)] for size in SIZES}
    for size, runs in groups.items():
        if {run["dataset"]["size"] for run in runs} != {size}:
            raise ValueError(f"unexpected dataset size in {size}")
        if len({run["dataset"]["fingerprint"] for run in runs}) != 1:
            raise ValueError(f"non-reproducible dataset: {size}")
    return groups


def collect(groups, folder):
    records = []
    for size, runs in groups.items():
        for run in runs:
            def append(workload, data):
                records.append({"scale": size, "round": run["round"], "rows": run["dataset"]["core_rows"],
                                "workload": workload, **{key: data.get(key) for key in
                                ("requests", "mean_ms", "p95_ms", "throughput_per_second", "process_cpu_seconds",
                                 "cpu_percent_of_one_core", "peak_python_new_bytes")}})
            for workload in ("initialization", "generation", "index_build_store", "graph_build"):
                data = run[workload]
                append(workload, {"requests": 1, "mean_ms": data["ms"], "p95_ms": data["ms"],
                                  "process_cpu_seconds": data["cpu_seconds"]})
            for family, data in (("search", run["warm_search"]), ("graph", run["warm_graph"]),
                                 ("http", run["concurrency"]["clients"])):
                for label, values in data.items():
                    append(f"{family}.{label}", values)
            for query, data in run["sql"].items():
                for phase in ("before", "after"):
                    append(f"sql.{query}.{phase}", data[phase])
    with (folder / "capacity_summary.csv").open("w", encoding="utf-8-sig", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(records[0]))
        writer.writeheader()
        writer.writerows(records)


class Chart:
    def __init__(self, font, title, subtitle, ticks, limit=None):
        self.fonts = {size: ImageFont.truetype(str(font), size) for size in FONT_SIZES}
        self.image = Image.new("RGB", (W, H), "#FFFFFF")
        self.draw = ImageDraw.Draw(self.image)
        self.text((X0, 20), title, 34)
        self.text((X0, 68), subtitle, 20, "#43545F")
        self.ticks = ticks
        self.transform = (lambda value: log10(value)) if limit else (lambda value: value)
        self.lo, self.hi = map(self.transform, limit or (ticks[0], ticks[-1]))
        for tick in ticks:
            y = self.y(tick)
            self.draw.line((X0, y, X1, y), fill="#DCE5E8", width=1)
            self.text((X0-15, y), f"{tick:g}", 18, "#43545F", anchor="rm")
        self.draw.line((X0, Y1, X1, Y1), fill="#6C8089", width=2)

    def y(self, value):
        return round(Y1 - (Y1 - Y0) * (self.transform(value) - self.lo) / (self.hi - self.lo))

    def text(self, xy, label, size=20, fill="#172F3A", anchor=None):
        self.draw.text(xy, label, fill=fill, font=self.fonts[size], anchor=anchor)

    def columns(self, labels):
        width = (X1-X0)/len(labels)
        centers = [X0 + width*(i+.5) for i in range(len(labels))]
        for x, label in zip(centers, labels):
            self.text((x, Y1+20), label, 20, anchor="mt")
        return centers

    def legend(self, entries):
        step = (X1-X0)/len(entries)
        for i, (label, color) in enumerate(entries):
            x = X0 + step*i + 14
            self.draw.rectangle((x, 567, x+23, 584), fill=color)
            self.text((x+34, 576), label, 20, anchor="lm")

    def bars(self, labels, rows, legend, fmt):
        centers = self.columns(labels)
        width = min(94, (X1-X0)/len(labels)/(len(rows)+2))
        for i, (values, (_, color)) in enumerate(zip(rows, legend)):
            for center, value in zip(centers, values):
                x = center + (i-(len(rows)-1)/2)*width
                top = self.y(value)
                self.draw.rectangle((x-width*.4, top, x+width*.4, Y1), fill=color)
                self.text((x, top-7), format(value, fmt), 18, anchor="mb")
        self.legend(legend)

    def series(self, labels, rows, legend, *, ranges=None):
        centers = self.columns(labels)
        for values, (_, color) in zip(rows, legend):
            points = [(x,self.y(value)) for x,value in zip(centers,values)]
            self.draw.line(points, fill=color, width=4)
            for x,y in points:
                self.draw.ellipse((x-6,y-6,x+6,y+6),fill=color)
        if ranges:
            for x,(lo,hi) in zip(centers,ranges):
                for y in (self.y(lo),self.y(hi)):
                    self.draw.line((x-9,y,x+9,y),fill=COLORS[0],width=2)
                self.draw.line((x,self.y(lo),x,self.y(hi)),fill=COLORS[0],width=2)
        self.legend(legend)

    def save(self, folder, name):
        self.image.save(folder / (name + ".png"), dpi=(220,220), optimize=True)


def render(font, folder, source):
    levels = (("precision_at_5", "Precision@5"), ("recall_at_10", "Recall@10"),
              ("mrr", "MRR"), ("ndcg_at_10", "NDCG@10"))
    quality = load(source / "retrieval_quality.json")
    chart = Chart(font,"检索相关性对照","36 条独立测试查询，按查询宏平均", (0,.2,.4,.6,.8,1))
    chart.bars([label for _,label in levels], [[row[key] for key,_ in levels] for row in quality["summary"]],
               list(zip(METHODS.values(),COLORS)), ".3f")
    chart.save(folder,"01-retrieval-quality")

    groups = capacity_groups(source)
    collect(groups, source)
    x = [f"{size.title()}  {runs[0]['dataset']['core_rows']:,} 行" for size,runs in groups.items()]
    def across(extract):
        return [median(extract(run) for run in runs) for runs in groups.values()]

    warm = [[median(run["warm_search"][key]["p95_ms"] for run in groups[size]) for size in SIZES]
            for key in METHODS]
    chart = Chart(font,"不同数据规模的检索延迟","热 Flask 请求，各规模三轮 P95 中位数（ms）",
                  linear_ticks(warm))
    chart.series(x,warm,list(zip(METHODS.values(),COLORS)))
    chart.save(folder,"02-query-scale")

    queries = list(QUERIES)[:4]
    sql = [[median(run["sql"][key][phase]["p95_ms"] for run in groups["large"]) for key in queries]
           for phase in ("before","after")]
    chart = Chart(font,"查询优化前后对比","Large，三轮 P95 中位数（ms，对数坐标）",
                  (.001,.01,.1,1,10,100),(.001,100))
    chart.bars([QUERIES[key] for key in queries],sql,[("优化前",COLORS[1]),("优化后",COLORS[0])],".3f")
    chart.save(folder,"03-index-comparison")

    values = [[run["process_peak_rss_bytes"]/1048576 for run in runs] for runs in groups.values()]
    high = max(max(row) for row in values)
    step = max(20, round(high/5/10)*10)
    ticks = tuple(i*step for i in range(int(high//step)+2))
    chart = Chart(font,"数据规模与内存峰值","进程峰值工作集（MiB），点为中位数，短线标示三轮最小与最大值", ticks)
    chart.series(x,[[median(row) for row in values]],[("进程峰值工作集",COLORS[0])],
                 ranges=[(min(row),max(row)) for row in values])
    chart.save(folder,"04-memory-scale")

    concurrency = [[median(run["concurrency"]["clients"][str(c)]["p95_ms"] for run in groups[size])
                    for c in (1,4,8)] for size in SIZES]
    chart = Chart(font,"并发客户端数与接口延迟","混合请求，4 个 Waitress 工作线程，三轮 P95 中位数（ms）",
                  linear_ticks(concurrency))
    chart.series(["1 客户端","4 客户端","8 客户端"],concurrency,
                 list(zip((size.title() for size in SIZES),COLORS)))
    chart.save(folder,"05-http-concurrency")


def linear_ticks(series):
    high = max(max(values) for values in series)
    base = 10 ** floor(log10(high / 5))
    step = next(base * unit for unit in (1, 2, 2.5, 5, 10) if base * unit >= high / 5)
    return tuple(step * i for i in range(ceil(high / step) + 1))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--font", type=Path, required=True, help="Path to a Chinese TrueType font")
    parser.add_argument("--results", type=Path, default=Path("benchmarks/results/stage6"))
    parser.add_argument("--assets", type=Path, default=Path("docs/report_assets/stage6"))
    args = parser.parse_args()
    args.assets.mkdir(parents=True, exist_ok=True)
    render(args.font, args.assets, args.results)


if __name__ == "__main__":
    main()
