import {api, busy, element} from "./api.js";

const form = document.querySelector("[data-import]");
const outcome = document.querySelector("[data-import-status]");
const works = document.querySelector("[data-import-works]");
const status = document.querySelector("[data-batch-status]");
const batches = document.querySelector("[data-batches]");
const previous = document.querySelector("[data-batch-prev]");
const next = document.querySelector("[data-batch-next]");
const stats = document.querySelector("[data-quality]");
const labels = {foreign_key_errors:"外键违规", projects_without_sources:"未登记来源的项目",
  works_without_assets:"未登记文件的作品", ich_project:"项目总数", digital_work:"作品总数",
  project_source:"来源总数", work_asset:"文件版本总数"};
let page = 1;

function fact(label, value) {
  const row = element("div");
  row.append(element("dt", label), element("dd", value));
  return row;
}

async function load(target = 1) {
  try {
    const data = await api("/api/data/batches", {params:{page:target, per_page:8}});
    page = data.page;
    const qualityStatus = document.querySelector("[data-quality-status]");
    qualityStatus.textContent = `已接收 ${data.counts.accepted} 批 · 已拒收 ${data.counts.rejected} 批`;
    stats.replaceChildren(...Object.entries({...data.totals,...data.quality}).map(([key,value]) => fact(labels[key], value)));
    batches.replaceChildren(...data.items.map(batch => {
      const row = element("li", null, "batch-row");
      row.append(element("strong", `批次 ${batch.batch_id} · ${batch.source_file}`),
        element("small", `${batch.status === "accepted" ? "已接收" : "已拒收"} · 写入 ${batch.inserted_rows} 行 · ${batch.imported_at} UTC`));
      if (batch.status === "rejected") row.append(element("p", `${batch.quality_result.location} · ${batch.quality_result.error}`));
      return row;
    }));
    status.textContent = data.total ? `共 ${data.total} 批 · 第 ${page} 页` : "暂无导入记录。";
    previous.disabled = page <= 1;
    next.disabled = page * data.per_page >= data.total;
  } catch (failure) { status.textContent = failure.message; }
}
form.elements.format.addEventListener("change", () => {
  const csv = form.elements.format.value === "csv";
  form.elements.files.accept = csv ? ".csv" : ".json";
  form.elements.files.value = "";
  form.querySelector("[data-file-hint]").textContent = csv ?
    "选择 regions、projects、techniques、sources 四份 CSV。请求上限 64 KiB。" :
    "选择一个目录 JSON 文件。请求上限 64 KiB。";
});
form.addEventListener("submit", event => {
  event.preventDefault();
  void busy(form.querySelector("button"), "校验中…", async () => {
    works.replaceChildren();
    try {
      const data = await api("/api/data/import", {method:"POST",body:new FormData(form)});
      outcome.textContent = `批次 ${data.batch_id} 已接收，写入 ${data.inserted} 行。`;
      for (const work of data.draft_works || []) {
        const link = element("a", "审阅草稿 · " + work.title, "button secondary");
        link.href = "/ui/works/" + work.id;
        works.append(link);
      }
      form.elements.files.value = "";
    } catch (failure) {
      outcome.textContent = failure.payload?.location ?
        `批次已拒收 · ${failure.payload.location} · ${failure.message}` : failure.message;
    }
    await load();
  });
});
previous.addEventListener("click", () => load(page-1));
next.addEventListener("click", () => load(page+1));
void load();
