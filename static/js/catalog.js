import {allPages, api, busy, element, notify} from "./api.js";
import {scope} from "./catalog-config.js";

const screen = document.querySelector("[data-catalog]");
const cfg = scope[screen.dataset.catalog];
const role = screen.dataset.role;
const tabs = screen.querySelector("[data-filters]");
const table = screen.querySelector("[data-records]");
const message = screen.querySelector("[data-list-message]");
const add = screen.querySelector("[data-record-add]");
const prev = screen.querySelector("[data-previous]");
const next = screen.querySelector("[data-next]");
const dialog = screen.querySelector("[data-record-dialog]");
const title = dialog.querySelector("[data-dialog-title]");
const form = dialog.querySelector("[data-record-form]");
const errorBox = dialog.querySelector("[data-dialog-error]");
const readPanel = dialog.querySelector("[data-read-panel]");
const save = form.querySelector('button[type="submit"]');
const choiceCache = {};
const appAdmin = role === "admin";
let selected = null;
let currentPage = 1;
let listingVersion = 0;

function choices(source) {
  if (!choiceCache[source]) {
    if (source === "projects") {
      choiceCache[source] = allPages("/api/projects").then(rows => rows.map(row => [row.project_id,row.project_name]));
    } else {
      choiceCache[source] = api("/api/projects/options").then(data => source === "regions"
        ? data.regions.map(row => [row.region_id,row.region_name]) : data.categories.map(value => [value,value]));
    }
    choiceCache[source].catch(() => { delete choiceCache[source]; });
  }
  return choiceCache[source];
}

async function control(spec, value, forFilter = false) {
  const label = element("label", undefined, "field");
  const caption = element("span", spec.label);
  caption.id = `catalog-${forFilter ? "filter" : "field"}-${spec.key}`;
  if (spec.area) label.classList.add("wide");
  if (spec.key === "q") label.classList.add("field-search");
  let input;
  if (spec.options || spec.source) {
    input = element("select");
    const blank = element("option", forFilter ? "全部" : "请选择");
    blank.value = "";
    input.append(blank);
    for (const [id, name] of (spec.options || await choices(spec.source))) {
      const option = element("option", name);
      option.value = id;
      input.append(option);
    }
  } else {
    input = element(spec.area ? "textarea" : "input");
    if (!spec.area) input.type = spec.type || "text";
    if (spec.limit) input.maxLength = spec.limit;
    if (spec.placeholder) input.placeholder = spec.placeholder;
  }
  input.name = spec.key;
  input.setAttribute("aria-labelledby", caption.id);
  input.required = Boolean(spec.required);
  input.value = value ?? spec.default ?? "";
  label.append(caption, input);
  return label;
}

function error(message) {
  errorBox.textContent = message || "";
  errorBox.hidden = !message;
}

function button(label, handler, kind = "") {
  const action = element("button", label, "button compact " + kind);
  action.type = "button";
  action.addEventListener("click", handler);
  return action;
}

function renderRows(rows) {
  table.replaceChildren();
  for (const row of rows) {
    const tr = element("tr");
    for (const [key, , style] of cfg.headings) {
      const cell = element("td");
      const value = row[key];
      cell.append(element("span", value ?? "未登记", style === "badge" ? "badge" : `cell-text ${style ? "cell-" + style : ""}`));
      tr.append(cell);
    }
    const cell = element("td");
    const actions = element("div", undefined, "cell-actions");
    if (cfg.link) {
      const link = element("a", "详情", "button compact");
      link.href = cfg.link + row[cfg.id];
      actions.append(link);
    } else {
      actions.append(button("详情", () => display(row[cfg.id])));
    }
    if (appAdmin) {
      actions.append(button("编辑", () => edit(row[cfg.id])));
      actions.append(button("删除", () => remove(row), "danger"));
    }
    cell.append(actions); tr.append(cell); table.append(tr);
  }
}

async function load(page = 1) {
  const version = ++listingVersion;
  message.textContent = "正在读取档案…";
  message.classList.remove("error");
  table.setAttribute("aria-busy","true");
  try {
    const params = Object.fromEntries(new FormData(tabs));
    const result = await api(cfg.endpoint, {params:{...params, page, per_page:10}});
    if (version !== listingVersion) return;
    currentPage = result.page;
    renderRows(result.items);
    message.textContent = result.items.length ? "" : "未找到符合条件的记录。";
    const pages = Math.max(1, Math.ceil(result.total / result.per_page));
    screen.querySelector("[data-page-summary]").textContent = `共 ${result.total} 条 · 第 ${currentPage} / ${pages} 页`;
    prev.disabled = currentPage <= 1;
    next.disabled = currentPage >= pages;
  } catch (exception) {
    if (version !== listingVersion) return;
    renderRows([]);
    message.textContent = exception.message;
    message.classList.add("error");
    prev.disabled = next.disabled = true;
  } finally {
    if (version === listingVersion) table.setAttribute("aria-busy","false");
  }
}

function openDialog(heading) {
  title.textContent = heading;
  error("");
  form.hidden = true;
  readPanel.replaceChildren();
  if (!dialog.open) dialog.showModal();
}
async function display(id) {
  openDialog("正在读取详情…");
  try {
    const row = await api(cfg.endpoint + "/" + id);
    title.textContent = row[cfg.name];
    const details = element("dl", undefined, "details");
    for (const [key,label] of cfg.headings.filter(([key]) => key !== "project_names")) {
      const wrapper = element("div");
      wrapper.append(element("dt",label), element("dd",row[key] ?? "未登记", "long-copy"));
      details.append(wrapper);
    }
    if (Array.isArray(row.projects)) {
      const wrapper = element("div");
      wrapper.append(element("dt","参与项目"), element("dd",row.projects.map(p=>p.project_name).join("、") || "暂无"));
      details.append(wrapper);
    }
    readPanel.append(details);
  } catch (exception) { title.textContent = "读取详情失败"; error(exception.message); }
}
async function edit(id) {
  selected = id;
  openDialog(id ? `编辑${cfg.label}` : `新增${cfg.label}`);
  try {
    const row = id ? await api(cfg.endpoint + "/" + id) : {};
    const controls = await Promise.all(cfg.fields.map(spec => control(spec,row[spec.key])));
    form.querySelector("[data-record-fields]").replaceChildren(...controls);
    form.hidden = false;
    form.querySelector("input,select,textarea")?.focus();
  } catch (exception) { error(exception.message); }
}
async function remove(row) {
  if (!window.confirm(`确定删除「${row[cfg.name]}」？`)) return;
  try {
    await api(cfg.endpoint + "/" + row[cfg.id], {method:"DELETE"});
    notify("删除成功。");
    await load();
  } catch (exception) { notify(exception.message,true); }
}
form.addEventListener("submit", async (event) => {
  event.preventDefault();
  if (!form.reportValidity()) return;
  const data = new FormData(form);
  const payload = {};
  for (const spec of cfg.fields) {
    const value = data.get(spec.key)?.trim();
    payload[spec.key] = spec.integer ? Number(value) : value || null;
  }
  error("");
  await busy(save,"保存中…",async () => {
    try {
      await api(cfg.endpoint + (selected ? "/" + selected : ""), {
        method: selected ? "PATCH" : "POST", body: payload,
      });
      dialog.close();
      notify("档案已保存。");
      if (!selected) tabs.reset();
      await load(selected ? currentPage : 1);
    } catch (exception) { error(exception.message); }
  });
});
tabs.addEventListener("submit", event => { event.preventDefault(); load(); });
tabs.querySelector("[data-reset]").addEventListener("click", () => { tabs.reset(); load(); });
for (const btn of dialog.querySelectorAll("[data-dialog-close]")) btn.addEventListener("click", () => dialog.close());
prev.addEventListener("click", () => load(currentPage - 1));
next.addEventListener("click", () => load(currentPage + 1));
add.hidden = !appAdmin;
add.textContent = `新增${cfg.label}`;
add.addEventListener("click", () => edit());

async function init() {
  const tr = element("tr");
  for (const [,label] of cfg.headings) {
    const column = element("th",label);
    column.scope = "col"; tr.append(column);
  }
  tr.append(element("th","操作"));
  screen.querySelector("[data-columns]").append(tr);
  try {
    tabs.querySelector("[data-filter-fields]").append(...await Promise.all(cfg.filters.map(spec => control(spec,null,true))));
    await load();
    const editId = new URLSearchParams(location.search).get("edit");
    if (appAdmin && /^[1-9]\d*$/.test(editId || "")) edit(editId);
  } catch (exception) {
    message.textContent = exception.message;
    message.classList.add("error");
  }
}
init();
