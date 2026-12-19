import {allPages, api, busy, element, notify} from "./api.js";
import {scope} from "./catalog-config.js";

const screen = document.querySelector("[data-catalog]");
const cfg = scope[screen.dataset.catalog];
const role = screen.dataset.role;
const tabs = screen.querySelector("[data-filters]");
const table = screen.querySelector("[data-records]");
const message = screen.querySelector("[data-list-message]");
const retry = screen.querySelector("[data-list-retry]");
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
const fields = cfg.fields.filter(spec => !spec.admin || appAdmin);
const editable = row => cfg.editable ? cfg.editable(role, row) : appAdmin;
const deletable = row => cfg.deletable ? cfg.deletable(role, row) : appAdmin;
let selected = null;
let currentPage = 1;
let listingVersion = 0;
let dialogVersion = 0;
let filtersReady = false;

function choices(source) {
  if (!choiceCache[source]) {
    if (source === "projects") {
      choiceCache[source] = allPages("/api/projects").then(rows => rows.map(row => [row.project_id,row.project_name]));
    } else if (source === "creators") {
      choiceCache[source] = allPages("/api/inheritors").then(rows => rows.map(row => [row.inheritor_id,row.full_name]));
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
  if (spec.area || spec.multiple) label.classList.add("wide");
  if (spec.key === "q") label.classList.add("field-search");
  let input;
  if (spec.options || spec.source) {
    input = element("select");
    input.multiple = Boolean(spec.multiple);
    if (spec.multiple) {
      input.size = 4;
    } else {
      const blank = element("option", forFilter ? "全部" : "请选择");
      blank.value = "";
      input.append(blank);
    }
    for (const [id, name] of (spec.options || await choices(spec.source))) {
      const option = element("option", name);
      option.value = id;
      input.append(option);
    }
  } else {
    input = element(spec.area ? "textarea" : "input");
    if (!spec.area) input.type = spec.type || "text";
    if (spec.type === "datetime-local") input.step = "1";
    if (spec.key === "created_on") input.max = new Date().toISOString().slice(0, 10);
    if (spec.limit) input.maxLength = spec.limit;
    if (spec.placeholder) input.placeholder = spec.placeholder;
  }
  input.name = spec.key;
  input.setAttribute("aria-labelledby", caption.id);
  input.required = Boolean(spec.required);
  if (spec.multiple) {
    for (const option of input.options) option.selected = (value || []).includes(Number(option.value));
  } else {
    input.value = value ?? spec.default ?? "";
  }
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

function labelFor(key, value) {
  return cfg.labels?.[key]?.find(([code]) => code === value)?.[1] ?? value ?? "未登记";
}

function renderRows(rows) {
  table.replaceChildren();
  for (const row of rows) {
    const tr = element("tr");
    for (const [key, , style] of cfg.headings) {
      const cell = element("td");
      const value = labelFor(key, row[key]);
      if (style === "cover") {
        const entry = element("span", undefined, "work-cover");
        const thumbnail = element("img");
        thumbnail.src = screen.dataset.asset;
        thumbnail.alt = "";
        entry.append(thumbnail, element("span", value, "cell-name"));
        cell.append(entry);
      } else {
        cell.append(element("span", value, style === "badge" ? "badge" : `cell-text ${style ? "cell-" + style : ""}`));
      }
      tr.append(cell);
    }
    const cell = element("td");
    const actions = element("div", undefined, "cell-actions");
    if (cfg.link) {
      const link = element("a", "详情", "button compact");
      link.href = cfg.link + row[cfg.id];
      actions.append(link);
    } else if (screen.dataset.catalog === "works") {
      const link = element("a", "资源详情", "text-button");
      link.href = "/ui/works/" + row.work_id;
      actions.append(link);
    } else {
      actions.append(button("详情", () => display(row[cfg.id])));
    }
    if (editable(row)) actions.append(button("编辑", () => edit(row[cfg.id])));
    if (deletable(row)) actions.append(button("删除", event => remove(row, event.currentTarget), "danger"));
    const transition = cfg.statusActions?.[row.archive_status];
    if (appAdmin && transition) {
      actions.append(button(transition[0], event => changeStatus(row, transition, event.currentTarget)));
    }
    cell.append(actions); tr.append(cell); table.append(tr);
  }
}

async function load(page = 1) {
  const version = ++listingVersion;
  message.textContent = "正在读取档案…";
  message.classList.remove("error");
  retry.hidden = true;
  prev.disabled = next.disabled = true;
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
    retry.hidden = false;
    screen.querySelector("[data-page-summary]").textContent = "";
    prev.disabled = next.disabled = true;
  } finally {
    if (version === listingVersion) table.setAttribute("aria-busy","false");
  }
}

function openDialog(heading) {
  title.textContent = heading;
  error("");
  form.hidden = true;
  form.querySelector("[data-record-fields]").replaceChildren();
  readPanel.replaceChildren();
  if (!dialog.open) dialog.showModal();
  return ++dialogVersion;
}
async function display(id) {
  const version = openDialog("正在读取详情…");
  try {
    const row = await api(cfg.endpoint + "/" + id);
    if (version !== dialogVersion || !dialog.open) return;
    title.textContent = row[cfg.name];
    const details = element("dl", undefined, "details");
    for (const [key,label] of [...cfg.headings, ...(cfg.details || [])].filter(([key]) => key !== "project_names")) {
      const wrapper = element("div");
      wrapper.append(element("dt",label), element("dd",labelFor(key,row[key]), "long-copy"));
      details.append(wrapper);
    }
    if (Array.isArray(row.projects)) {
      const wrapper = element("div");
      wrapper.append(element("dt",screen.dataset.catalog === "events" ? "关联项目" : "参与项目"),
        element("dd",row.projects.map(p=>p.project_name).join("、") || "暂无"));
      details.append(wrapper);
    }
    readPanel.append(details);
    if (screen.dataset.catalog === "works") {
      const actions = element("div", undefined, "dialog-actions");
      const license = element("a", "查看授权记录", "button secondary");
      license.href = "/ui/licenses?work_id=" + row.work_id;
      actions.append(license);
      if (role === "user" && row.archive_status === "published") {
        const apply = element("a", "申请授权", "button primary");
        apply.href = "/ui/applications?apply=" + row.work_id;
        actions.append(apply);
      }
      readPanel.append(actions);
    }
  } catch (exception) {
    if (version !== dialogVersion || !dialog.open) return;
    title.textContent = "读取详情失败";
    error(exception.message);
  }
}
async function edit(id) {
  selected = id;
  const version = openDialog(id ? `编辑${cfg.label}` : `新增${cfg.label}`);
  try {
    const row = id ? await api(cfg.endpoint + "/" + id) : {};
    if (!editable(id ? row : undefined)) throw new Error("当前记录不能编辑。");
    const controls = await Promise.all(fields.map(spec => {
      let value = row[spec.key];
      if (spec.multiple) value = row.projects?.map(project => project.project_id);
      if (spec.type === "datetime-local" && value) value = value.replace(" ", "T");
      return control(spec, value).then(field => {
        if (spec.key === "created_on" && row.uploaded_at) field.querySelector("input").max = row.uploaded_at.slice(0, 10);
        return field;
      });
    }));
    if (version !== dialogVersion || !dialog.open) return;
    form.querySelector("[data-record-fields]").replaceChildren(...controls);
    form.hidden = false;
    form.querySelector("input,select,textarea")?.focus();
  } catch (exception) {
    if (version === dialogVersion && dialog.open) error(exception.message);
  }
}
async function remove(row, trigger) {
  if (!window.confirm(`确定删除「${row[cfg.name]}」？`)) return;
  await busy(trigger, "删除中…", async () => {
    try {
      await api(cfg.endpoint + "/" + row[cfg.id], {method:"DELETE"});
      notify("删除成功。");
      await load();
    } catch (exception) { notify(exception.message,true); }
  });
}

async function changeStatus(row, [label, status], trigger) {
  if (!window.confirm(`确定${label}「${row[cfg.name]}」？`)) return;
  await busy(trigger, `${label}中…`, async () => {
    try {
      await api(cfg.endpoint + "/" + row[cfg.id] + "/status", {method:"PATCH",body:{archive_status:status}});
      notify(`作品已${label}。`);
      await load(currentPage);
    } catch (exception) { notify(exception.message, true); }
  });
}
form.addEventListener("submit", async (event) => {
  event.preventDefault();
  if (!form.reportValidity()) return;
  const data = new FormData(form);
  const payload = {};
  for (const spec of fields) {
    let value = data.get(spec.key)?.trim();
    if (spec.required && !value) {
      error(`请填写${spec.label}。`);
      form.elements[spec.key].focus();
      return;
    }
    if (spec.type === "datetime-local" && value) {
      value = value.replace("T", " ");
      if (value.length === 16) value += ":00";
    }
    payload[spec.key] = spec.multiple ? data.getAll(spec.key).map(Number)
      : spec.integer ? Number(value) : value || null;
  }
  if (payload.ends_at < payload.starts_at) {
    error("结束时间不得早于开始时间。");
    return;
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
for (const btn of dialog.querySelectorAll("[data-dialog-close]")) btn.addEventListener("click", () => {
  if (!save.disabled) dialog.close();
});
dialog.addEventListener("cancel", event => { if (save.disabled) event.preventDefault(); });
prev.addEventListener("click", () => load(currentPage - 1));
next.addEventListener("click", () => load(currentPage + 1));
add.hidden = !editable();
add.textContent = `新增${cfg.label}`;
add.addEventListener("click", () => edit());

async function init() {
  retry.hidden = true;
  message.textContent = "正在读取筛选条件…";
  message.classList.remove("error");
  if (!screen.querySelector("[data-columns] tr")) {
    const tr = element("tr");
    for (const label of [...cfg.headings.map(([, label]) => label), "操作"]) {
      const column = element("th", label);
      column.scope = "col";
      tr.append(column);
    }
    screen.querySelector("[data-columns]").append(tr);
  }
  try {
    tabs.querySelector("[data-filter-fields]").append(...await Promise.all(cfg.filters.map(spec => control(spec,null,true))));
    await load();
    filtersReady = true;
    const editId = new URLSearchParams(location.search).get("edit");
    if (appAdmin && /^[1-9]\d*$/.test(editId || "")) edit(editId);
  } catch (exception) {
    message.textContent = exception.message;
    message.classList.add("error");
    retry.hidden = false;
  }
}
retry.addEventListener("click", () => { if (filtersReady) load(currentPage); else init(); });
init();
