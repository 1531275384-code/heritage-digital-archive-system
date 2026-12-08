// Canvas 只负责呈现接口数据，通过旁边的图例同步提供可读取的数值。
import {api, element} from "./api.js";

const root = document.querySelector("[data-dashboard]");
const palette = ["#a74538", "#677e6a", "#c29358", "#526c79", "#805a6e", "#b86748", "#84905a"];
const statusNames = {pending: "待审核", approved: "已通过", rejected: "已驳回", withdrawn: "已撤回"};
const number = new Intl.NumberFormat("zh-CN");
const charts = new Map();

function tickStep(max) {
  const target = Math.max(1, max / 5);
  const unit = 10 ** Math.floor(Math.log10(target));
  return [1, 2, 5, 10].map(factor => factor * unit).find(step => step >= target);
}

function paint(canvas, d, type) {
  const ratio = Math.min(devicePixelRatio || 1, 2);
  const width = canvas.clientWidth;
  const height = canvas.clientHeight;
  if (!width || !height) return;
  canvas.width = width * ratio;
  canvas.height = height * ratio;
  const ctx = canvas.getContext("2d");
  ctx.scale(ratio, ratio);
  ctx.font = '12px "Microsoft YaHei UI", sans-serif';
  ctx.fillStyle = "#62665a";
  ctx.textAlign = "center";

  const total = d.reduce((sum, item) => sum + item.value, 0);
  if (!total) {
    ctx.fillText("暂无数据", width / 2, height / 2);
  } else if (type === "donut") {
    const x = width / 2, y = height / 2, radius = Math.min(width, height) * .355;
    let angle = -Math.PI / 2;
    d.forEach(({value, color}) => {
      const span = value / total * Math.PI * 2;
      if (!span) return;
      ctx.strokeStyle = color;
      ctx.lineWidth = Math.min(radius * .40, 34);
      ctx.beginPath();
      ctx.arc(x, y, radius, angle, angle + span);
      ctx.stroke();
      angle += span;
    });
    ctx.fillStyle = "#252b24";
    ctx.font = "700 26px Consolas, monospace";
    ctx.fillText(number.format(total), x, y + 3);
    ctx.fillStyle = "#62665a";
    ctx.font = '12px "Microsoft YaHei UI", sans-serif';
    ctx.fillText("项目", x, y + 21);
  } else {
    const left = 34, right = width - 14, top = 17, bottom = height - 30;
    const max = Math.max(...d.map(item => item.value), 1);
    const step = tickStep(max);
    const ceiling = Math.ceil(max / step) * step;
    ctx.textAlign = "right";
    for (let mark = 0; mark <= ceiling; mark += step) {
      const y = bottom - (bottom - top) * mark / ceiling;
      ctx.strokeStyle = "#e6dfd0";
      ctx.beginPath(); ctx.moveTo(left, y); ctx.lineTo(right, y); ctx.stroke();
      ctx.fillText(mark, left - 7, y + 4);
    }
    const slot = (right - left) / d.length;
    const widest = Math.min(90, Math.max(...d.map(item => ctx.measureText(item.label).width)));
    const textInterval = Math.max(1, Math.ceil((widest + 8) / slot));
    const points = d.map((item, i) => ({
      x: left + slot * (i + .5), y: bottom - item.value / ceiling * (bottom - top),
      label: item.label, color: item.color,
    }));
    points.forEach((p, index) => {
      if (type !== "line") {
        ctx.fillStyle = p.color;
        const bar = Math.max(2, Math.min(44, slot * .64));
        ctx.fillRect(p.x - bar / 2, p.y, bar, bottom - p.y);
      }
      if (index % textInterval === 0) {
        ctx.fillStyle = "#62665a";
        ctx.textAlign = "center";
        const maxWidth = Math.min(slot * textInterval - 4, p.x * 2, (width - p.x) * 2);
        ctx.fillText(p.label, p.x, bottom + 17, maxWidth);
      }
    });
    if (type === "line") {
      ctx.strokeStyle = "#567161"; ctx.lineWidth = 2.5; ctx.beginPath();
      points.forEach((p, index) => index ? ctx.lineTo(p.x, p.y) : ctx.moveTo(p.x, p.y));
      ctx.stroke();
      points.forEach((p) => {
        ctx.fillStyle = "#567161"; ctx.beginPath(); ctx.arc(p.x, p.y, 4, 0, Math.PI * 2); ctx.fill();
      });
    }
  }
  canvas.dataset.rendered = "true";
}

function assign(key, values, type) {
  const card = root.querySelector(`[data-chart="${key}"]`);
  const canvas = card.querySelector("canvas");
  const legend = card.querySelector("ul");
  legend.replaceChildren();
  charts.set(canvas, {values, type});
  for (const item of values) {
    const line = element("li");
    const dot = element("span", "", "legend-dot");
    dot.style.backgroundColor = item.color;
    line.append(dot, element("span", item.label), element("strong", number.format(item.value)));
    legend.append(line);
  }
  paint(canvas, values, type);
}

function display(data) {
  const metrics = {...data.totals, pending: data.applications.pending, licensed: data.licensed_works};
  for (const [key, value] of Object.entries(metrics)) {
    root.querySelector(`[data-metric="${key}"]`).textContent = number.format(value);
  }
  const rate = root.querySelector("[data-approval-rate]");
  if (rate) rate.textContent = data.applications.approval_rate_pct === null
    ? "尚无最终审核" : number.format(data.applications.approval_rate_pct) + "%";
  assign("category", data.categories.map((row,i) => ({
    label: row.category, value: row.project_count, color: palette[i % palette.length],
  })), "donut");
  assign("region", data.regions.map((row) => ({
    label: row.region_name.replace(/^【模拟】/, ""), value: row.direct_project_count, color: "#a74538",
  })), "bar");
  assign("year", data.annual_events.map(row => ({label: String(row.year), value: row.event_count, color: "#567161"})), "line");
  assign("status", Object.entries(statusNames).map(([key,label],i) => ({
    label, value: data.applications[key], color: palette[(i + 1) % palette.length],
  })), "bar");
}

const feedback = root.querySelector("[data-dashboard-message]");
const retry = root.querySelector("[data-dashboard-retry]");
const filter = root.querySelector("[data-analytics-filter]");
const graphs = root.querySelector("[data-analytics-graphs]");
let update = 0;
async function refresh() {
  const serial = ++update;
  feedback.textContent = "正在读取统计数据…";
  feedback.classList.remove("error");
  retry.hidden = true;
  graphs.setAttribute("aria-busy", "true");
  try {
    const data = await api(root.dataset.dashboard, {params: filter ? Object.fromEntries(new FormData(filter)) : {}});
    if (serial !== update) return;
    display(data);
    feedback.textContent = "";
  } catch (error) {
    if (serial !== update) return;
    feedback.textContent = error.message;
    feedback.classList.add("error");
    retry.hidden = false;
  } finally {
    if (serial === update) graphs.setAttribute("aria-busy", "false");
  }
}
filter?.addEventListener("submit", (event) => { event.preventDefault(); refresh(); });
retry.addEventListener("click", refresh);
const observer = new ResizeObserver(entries => {
  for (const {target} of entries) {
    const data = charts.get(target);
    if (data) paint(target, data.values, data.type);
  }
});
for (const canvas of root.querySelectorAll("canvas")) observer.observe(canvas);
refresh();
