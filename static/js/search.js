import {api, element} from "./api.js";

const form = document.querySelector("[data-search-form]");
const status = document.querySelector("[data-search-status]");
const results = document.querySelector("[data-search-results]");
const pager = document.querySelector("[data-search-pager]");
const previous = document.querySelector("[data-search-prev]");
const next = document.querySelector("[data-search-next]");
const labels = {name:"名称", technique:"技艺", summary:"摘要", tags:"关联信息", title:"标题", work_code:"作品编号", project_code:"项目编号"};
let activeQuery, requestNumber = 0, page = 1;

async function loadOptions() {
  try {
    const options = await api("/api/projects/options");
    for (const item of options.regions) form.elements.region_id.add(new Option(item.region_name, item.region_id));
    for (const category of options.categories) form.elements.category.add(new Option(category, category));
  } catch (failure) {
    status.textContent = failure.message;
  }
}

function card(item, method) {
  const panel = element("article", null, "result-card");
  const title = element("h3");
  const link = element("a", item.title);
  link.href = "/ui/works/" + item.work_id;
  title.append(link);
  const matches = item.matched_fields.map(field => labels[field] || field).join("、");
  const score = method === "weighted" || method === "single" ? `相关性 ${item.score.toFixed(3)}` : "直接匹配";
  const explanation = Object.entries(item.contributions).map(([field, value]) =>
    `${labels[field] || field} ${value.toFixed(3)}`).join(" · ");
  const detail = element("a", "查看资源详情 →", "text-button");
  detail.href = link.href;
  panel.append(element("p", item.work_code, "record-code"), title,
    element("p", [item.project_name, item.creator_name, item.region_name].join(" · "), "result-meta"),
    element("p", item.summary, "long-copy"),
    element("p", score, "metric-score"), element("small", `命中 ${matches}${explanation ? " · " + explanation : ""}`), detail);
  return panel;
}

async function load(target) {
  const serial = ++requestNumber;
  status.textContent = "正在检索…";
  previous.disabled = next.disabled = true;
  try {
    const data = await api("/api/search", {params: {...activeQuery, page:target, per_page:6, limit:60}});
    if (serial !== requestNumber) return;
    page = data.page;
    results.replaceChildren(...data.items.map(item => card(item, data.method)));
    const pages = Math.max(1, Math.ceil(data.total / data.per_page));
    status.textContent = data.total ? `前 60 条内匹配 ${data.total} 件 · 第 ${page} / ${pages} 页` : "未找到可见的匹配作品。";
    pager.hidden = pages < 2;
    previous.disabled = page <= 1;
    next.disabled = page >= pages;
  } catch (failure) {
    if (serial !== requestNumber) return;
    results.replaceChildren();
    pager.hidden = true;
    status.textContent = failure.message;
  }
}
form.addEventListener("submit", event => {
  event.preventDefault();
  activeQuery = Object.fromEntries(new FormData(form));
  void load(1);
});
previous.addEventListener("click", () => load(page - 1));
next.addEventListener("click", () => load(page + 1));
void loadOptions();
