import {allPages, api, busy, element, notify} from "./api.js";

const screen = document.querySelector("[data-authorization]");
const mode = screen.dataset.authorization;
const applicant = screen.dataset.role === "user";
const endpoint = "/api/authorizations";
const dialog = screen.querySelector("[data-authorization-dialog]");
const heading = dialog.querySelector("[data-dialog-title]");
const content = dialog.querySelector("[data-dialog-content]");
const dialogError = dialog.querySelector("[data-dialog-error]");
const filters = screen.querySelector("[data-authorization-filters]");
const rows = screen.querySelector("[data-authorization-rows]");
const summary = screen.querySelector("[data-page-summary]");
const message = screen.querySelector("[data-workflow-message]");
const retry = screen.querySelector("[data-workflow-retry]");
const previous = screen.querySelector("[data-previous]");
const next = screen.querySelector("[data-next]");
const viewTabs = screen.querySelectorAll("[data-review-list]");
const urlParams = new URLSearchParams(location.search);
const recordId = value => /^[1-9]\d{0,14}$/.test(value || "") ? Number(value) : null;
const today = new Date().toISOString().slice(0, 10);
const statuses = {pending:"待审核",approved:"已通过",rejected:"已驳回",withdrawn:"已撤回",
  active:"有效",not_yet_valid:"未生效",expired:"已到期"};
const actions = {"application.pending":"提交申请","application.approved":"审核通过",
  "application.rejected":"审核驳回","application.withdrawn":"撤回申请","license.issue":"生成授权"};
const columns = mode === "licenses"
  ? [["license_no","授权编号","code"],["title","作品名称","name"],["applicant_name","申请人"],
     ["valid_from","授权开始日期"],["valid_until","授权结束日期"],["license_status","授权状态","badge"]]
  : [["application_no","申请编号","code"],["title","作品名称","name"],["applicant_name","申请人"],
     ...(mode === "reviews" ? [["purpose","授权用途"],["usage_scope","授权范围"]] : []),
     ["submitted_at","申请时间（UTC）"],["status","审核状态","badge"]];
let scopedWork = recordId(urlParams.get("work_id"));
let listing = "pending";
let current = 1;
let requestSerial = 0;
let dialogSerial = 0;
let acting = false;

function updateScope() {
  const note = screen.querySelector("[data-work-filter]");
  if (!note) return;
  note.hidden = !scopedWork;
  note.textContent = scopedWork ? "当前按所选作品筛选。重置可查看全部有权访问的记录。" : "";
}

function removeUrlFilter(name) {
  if (!urlParams.has(name)) return;
  urlParams.delete(name);
  const parameters = urlParams.toString();
  history.replaceState(null, "", location.pathname + (parameters ? "?" + parameters : "") + location.hash);
}

function error(message = "") {
  dialogError.hidden = !message;
  dialogError.textContent = message;
}

function open(title) {
  heading.textContent = title;
  error();
  content.replaceChildren();
  if (!dialog.open) dialog.showModal();
  return ++dialogSerial;
}

function button(text, callback, extra = "") {
  const node = element("button", text, "button compact " + extra);
  node.type = "button";
  node.addEventListener("click", callback);
  return node;
}

function tag(status) {
  return element("span", statuses[status] || "—", "badge state-" + status);
}

function render(items) {
  rows.replaceChildren();
  for (const row of items) {
    const tr = element("tr");
    for (const [key, , style] of columns) {
      const cell = element("td");
      const value = key === "status" && mode === "reviews" && listing === "pending" ? "pending" : row[key];
      cell.append(style === "badge" ? tag(value) : element("span", value ?? "—", "cell-text" + (style ? " cell-" + style : "")));
      tr.append(cell);
    }
    const cell = element("td");
    const commands = element("div", undefined, "cell-actions");
    const canReview = mode === "reviews" && listing === "pending";
    commands.append(button(canReview ? "审核" : "查看详情", () => detail(row.application_id, canReview)));
    if (applicant && mode === "applications" && row.status === "pending") {
      commands.append(button("撤回", event => withdraw(row, event.currentTarget), "danger"));
    }
    cell.append(commands);
    tr.append(cell);
    rows.append(tr);
  }
}

async function load(page = 1) {
  const serial = ++requestSerial;
  const path = mode === "reviews" && listing === "pending" ? endpoint + "/pending" : endpoint;
  const params = {page, per_page:10, ...(filters ? Object.fromEntries(new FormData(filters)) : {})};
  if (mode === "licenses") params.status = "approved";
  if (mode === "reviews" && listing === "reviewed") params.reviewed = "1";
  if (scopedWork) params.work_id = scopedWork;
  updateScope();
  message.textContent = "正在读取记录…";
  message.classList.remove("error");
  retry.hidden = true;
  rows.setAttribute("aria-busy", "true");
  previous.disabled = next.disabled = true;
  try {
    const data = await api(path, {params});
    if (serial !== requestSerial) return;
    current = data.page;
    const pages = Math.max(1, Math.ceil(data.total / data.per_page));
    render(data.items);
    message.textContent = data.items.length ? "" : "当前没有符合条件的记录。";
    summary.textContent = `共 ${data.total} 条 · 第 ${current} / ${pages} 页`;
    previous.disabled = current <= 1;
    next.disabled = current >= pages;
  } catch (failure) {
    if (serial !== requestSerial) return;
    render([]);
    summary.textContent = "";
    message.classList.add("error");
    message.textContent = failure.message;
    retry.hidden = false;
  } finally {
    if (serial === requestSerial) rows.setAttribute("aria-busy", "false");
  }
}

function facts(application) {
  const details = element("dl", undefined, "details workflow-details");
  const values = [
    ["申请编号",application.application_no],["申请人",application.applicant_name],
    ["作品",application.title],["申请时间（UTC）",application.submitted_at],
    ["申请期限",application.requested_start_on + " 至 " + application.requested_end_on],
    ["审核状态",tag(application.status)],["授权用途",application.purpose],["授权范围",application.usage_scope],
  ];
  if (application.review_note) values.push(["审核意见",application.review_note],["审核时间（UTC）",application.reviewed_at]);
  if (application.license_no) values.push(["授权编号",application.license_no],
    ["授权期限",application.valid_from + " 至 " + application.valid_until],["授权状态",tag(application.license_status)]);
  for (const [label, value] of values) {
    const pair = element("div");
    const field = element("dd", undefined, "long-copy");
    field.append(value instanceof Node ? value : document.createTextNode(value ?? "—"));
    pair.append(element("dt", label), field);
    details.append(pair);
  }
  return details;
}

async function detail(id, canReview) {
  const serial = open("正在读取授权详情…");
  try {
    const trace = await api(endpoint + "/" + id + "/history");
    if (serial !== dialogSerial || !dialog.open) return;
    const application = trace.application;
    heading.textContent = canReview ? "审核授权申请" : mode === "licenses" ? "授权详情" : "申请详情";
    content.append(facts(application));
    if (canReview && application.status === "pending") {
      const form = screen.querySelector("[data-review-template]").content.firstElementChild.cloneNode(true);
      form.addEventListener("submit", event => review(event, id));
      content.append(form);
    } else {
      const evidence = element("a", "查看完整证据链", "button secondary");
      evidence.href = "/ui/applications/" + id + "/evidence";
      content.append(evidence, element("h3", "授权溯源", "detail-subtitle"));
      const history = element("ol", undefined, "workflow-history");
      for (const entry of trace.items) {
        const item = element("li");
        item.append(element("strong", actions[entry.action] || entry.action),
          element("time", entry.occurred_at + " UTC"), element("p", entry.detail));
        history.append(item);
      }
      content.append(trace.items.length ? history : element("p", "暂无处理记录。", "empty-note"));
    }
  } catch (failure) {
    if (serial !== dialogSerial || !dialog.open) return;
    heading.textContent = "读取详情失败";
    error(failure.message);
  }
}

async function mutation(trigger, pending, request, confirmation, refresh = current) {
  if (acting) return;
  acting = true;
  error();
  try {
    await busy(trigger, pending, async () => {
      try {
        await request();
        dialog.close();
        notify(confirmation);
        await load(refresh);
      } catch (failure) {
        if (dialog.open) error(failure.message);
        else notify(failure.message, true);
      }
    });
  } finally {
    acting = false;
  }
}

function review(event, id) {
  event.preventDefault();
  const form = event.currentTarget;
  const trigger = event.submitter;
  if (!trigger) return;
  const note = form.elements.review_note.value.trim();
  if (!note) return error("请输入审核意见。");
  const decision = trigger.value;
  if (!window.confirm(decision === "approved" ? "确认通过并生成授权记录？" : "确认驳回此授权申请？")) return;
  mutation(trigger, "正在提交…", () => api(endpoint + "/" + id + "/review",
    {method:"POST", body:{decision,review_note:note}}), decision === "approved" ? "已审核通过并生成授权记录。" : "已驳回申请。", 1);
}

async function apply(workId) {
  const serial = open("提交授权申请");
  content.append(element("p", "正在读取已发布作品…", "empty-note"));
  try {
    const works = await allPages("/api/works", {archive_status:"published"});
    if (serial !== dialogSerial || !dialog.open) return;
    const form = screen.querySelector("[data-apply-template]").content.firstElementChild.cloneNode(true);
    const select = form.elements.work_id;
    const blank = element("option", "请选择作品");
    blank.value = "";
    select.append(blank);
    for (const row of works) {
      const option = element("option", row.title + "（" + row.work_code + "）");
      option.value = row.work_id;
      select.append(option);
    }
    if (!works.length) {
      content.replaceChildren(element("p", "暂无可申请授权的已发布作品。", "empty-note"));
      return;
    }
    select.value = works.some(row => row.work_id === workId) ? workId : "";
    const start = form.elements.requested_start_on;
    const end = form.elements.requested_end_on;
    start.min = end.min = today;
    start.addEventListener("change", () => { end.min = start.value || today; });
    form.addEventListener("submit", event => {
      event.preventDefault();
      const body = Object.fromEntries(new FormData(form));
      body.purpose = body.purpose.trim();
      body.usage_scope = body.usage_scope.trim();
      if (!body.purpose || !body.usage_scope) return error("请填写授权用途和授权范围。");
      if (body.requested_start_on < today || body.requested_end_on < body.requested_start_on) {
        return error("请确认申请期限从 UTC 今日或之后开始，且结束日期不早于开始日期。");
      }
      body.work_id = Number(body.work_id);
      mutation(event.submitter, "正在提交…", async () => {
        await api(endpoint, {method:"POST", body});
        filters.reset();
        scopedWork = null;
        removeUrlFilter("work_id");
      }, "申请已提交，等待专家审核。", 1);
    });
    content.replaceChildren(form);
    select.focus();
  } catch (failure) {
    if (serial !== dialogSerial || !dialog.open) return;
    content.replaceChildren();
    error(failure.message);
  }
}

function withdraw(row, trigger) {
  if (window.confirm(`确认撤回申请 ${row.application_no}？`)) {
    mutation(trigger, "正在撤回…", () => api(endpoint + "/" + row.application_id + "/withdraw", {method:"POST"}), "申请已撤回。", 1);
  }
}

const header = element("tr");
for (const label of [...columns.map(([, label]) => label), "操作"]) {
  const cell = element("th", label);
  cell.scope = "col";
  header.append(cell);
}
screen.querySelector("[data-authorization-columns]").append(header);
for (const tab of viewTabs) tab.addEventListener("click", () => {
  listing = tab.dataset.reviewList;
  for (const button of viewTabs) button.setAttribute("aria-pressed", String(button === tab));
  load();
});
filters?.addEventListener("submit", event => { event.preventDefault(); load(); });
screen.querySelector("[data-clear-filters]")?.addEventListener("click", () => {
  scopedWork = null;
  removeUrlFilter("work_id");
  filters.reset();
  load();
});
screen.querySelector("[data-new-application]")?.addEventListener("click", () => apply());
dialog.querySelector("[data-dialog-close]").addEventListener("click", () => { if (!acting) dialog.close(); });
dialog.addEventListener("cancel", event => { if (acting) event.preventDefault(); });
previous.addEventListener("click", () => load(current - 1));
next.addEventListener("click", () => load(current + 1));
retry.addEventListener("click", () => load(current));
load();
const applyId = recordId(urlParams.get("apply"));
if (applicant && mode === "applications" && applyId) {
  removeUrlFilter("apply");
  apply(applyId);
}
