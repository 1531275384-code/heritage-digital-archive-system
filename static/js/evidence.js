import {api, element} from "./api.js";

const root = document.querySelector("[data-evidence]");
const status = root.querySelector("[data-evidence-status]");
const timeline = root.querySelector("[data-timeline]");
const checks = root.querySelector("[data-checks]");
const links = root.querySelector("[data-evidence-links]");
const checkLabels = {catalog:"作品归属", authorization:"申请与审核关系", license_period:"许可有效期",
                     audit:"操作记录", work_asset:"登记文件", license_asset_binding:"许可与文件版本"};
const messages = {verified:"核验通过", inconsistent:"记录不一致", incomplete:"记录不全", active:"有效",
                  not_issued:"尚未发证", not_yet_valid:"未生效", expired:"已到期", matched:"指纹一致",
                  mismatch:"指纹不一致", missing:"文件缺失", unreadable:"无法读取", unregistered:"未登记",
                  unbound:"未记录签发版本", not_applicable:"无许可"};
const labels = {work:"作品", project:"项目", inheritor:"创作者", application:"申请", review:"最终审核",
                license:"许可", asset:"文件版本", log:"操作记录"};
const actions = {"application.pending":"提交申请", "application.approved":"专家审核通过",
                 "application.rejected":"专家驳回", "application.withdrawn":"撤回申请", "license.issue":"系统发证"};
const relations = {belongs_to_project:"所属项目", created_by:"创作者", participates_in:"参与项目", requests_use_of:"申请使用",
                   reviews:"审核", licenses_application:"批准使用", registered_version_of:"登记版本", records:"记载"};
function name(node) {
  return node.code || node.application_no || node.license_no || node.name || node.title ||
    actions[node.action] || (node.version ? "版本 " + node.version : labels[node.type]);
}
function render(data) {
  const lookup = new Map(data.nodes.map(node => [node.id, node]));
  const application = data.nodes.find(node => node.type === "application");
  const review = data.nodes.find(node => node.type === "review");
  const license = data.nodes.find(node => node.type === "license");
  for (const log of data.nodes.filter(node => node.type === "log")) {
    const li = element("li");
    let context = "";
    if (log.action === "application.pending") context = `${application.purpose} · ${application.usage_scope}`;
    if (log.action === "application.approved" || log.action === "application.rejected") context = review?.review_note;
    if (log.action === "license.issue" && license) context = `${license.license_no} · ${license.valid_from} 至 ${license.valid_until}`;
    li.append(element("strong", actions[log.action] || log.action), element("time", log.occurred_at + " UTC"), element("p", context));
    timeline.append(li);
  }
  status.textContent = timeline.children.length ? `${timeline.children.length} 条办理记录` : "暂无可见操作记录。";
  for (const [key,value] of Object.entries(data.checks)) {
    const pair = element("div");
    const good = ["verified","active","matched"].includes(value.status);
    const detail = element("dd");
    detail.append(element("span", messages[value.status] || value.status, good ? "badge positive" : "badge attention"));
    if (value.basis.valid_from) detail.append(element("p", `${value.basis.valid_from} 至 ${value.basis.valid_until} · 查询日 ${value.basis.as_of_utc}`));
    if (value.basis.sha256) detail.append(element("p", `版本 ${value.basis.version} · ${value.basis.byte_size} 字节`),
      element("code", value.basis.sha256));
    if (value.basis.missing_actions?.length) detail.append(element("p", value.basis.missing_actions.map(action => actions[action] || action).join("、")));
    pair.append(element("dt", checkLabels[key]), detail);
    checks.append(pair);
  }
  for (const edge of data.edges) {
    const from = lookup.get(edge.from), to = lookup.get(edge.to);
    links.append(element("li", `${labels[from.type]} ${name(from)} — ${relations[edge.relation]} → ${labels[to.type]} ${name(to)}`));
  }
}
api(`/api/authorizations/${root.dataset.evidence}/evidence`).then(render).catch(error => {status.textContent = error.message;});
