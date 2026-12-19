import {api, busy, element, notify} from "./api.js";

const typeLabels = {simulation:"教学模拟", institution:"机构采集", publication:"出版资料"};
const fileStates = {matched:"指纹一致", mismatch:"指纹不一致", missing:"文件缺失", unreadable:"无法读取", unregistered:"未登记"};

for (const panel of document.querySelectorAll("[data-sources]")) {
  const status = panel.querySelector("[data-source-status]");
  const items = panel.querySelector("[data-source-items]");
  const more = panel.querySelector("[data-source-more]");
  let page = 1;
  async function load() {
    try {
      const data = await api(`/api/projects/${panel.dataset.sources}/sources`, {params:{page, per_page:10}});
      for (const source of data.items) {
        const li = element("li");
        li.append(element("span", `${source.provider} · ${source.external_id}`),
          element("small", `${typeLabels[source.source_type]} · ${source.collected_on}`));
        items.append(li);
      }
      status.textContent = data.total ? `已登记 ${data.total} 条来源` : "该项目暂无已登记来源。";
      more.hidden = items.children.length >= data.total;
      page += 1;
    } catch (failure) { status.textContent = failure.message; }
  }
  more.addEventListener("click", () => busy(more, "正在读取…", load));
  void load();
}

const assets = document.querySelector("[data-assets]");
if (assets) {
  const endpoint = `/api/works/${assets.dataset.assets}`;
  const status = assets.querySelector("[data-asset-status]");
  const items = assets.querySelector("[data-asset-items]");
  const prev = assets.querySelector("[data-asset-prev]");
  const next = assets.querySelector("[data-asset-next]");
  const canManage = assets.dataset.manage === "yes";
  let page = 1;
  async function load(target=1) {
    try {
      const data = (await api(endpoint + "/context", {params:{page:target, per_page:5}})).assets;
      page = data.page;
      items.replaceChildren();
      for (const asset of data.items) {
        const record = element("article", null, "asset-record");
        const check = element("span");
        record.append(element("h3", `版本 ${asset.version} · ${asset.byte_size} 字节`),
          element("p", `登记时间 ${asset.registered_at} UTC`), element("code", asset.sha256));
        if (canManage) {
          const actions = element("div", null, "integration-actions");
          const button = element("button", "核验完整性", "button secondary");
          button.addEventListener("click", () => busy(button, "核验中…", async () => {
            try {
              const verification = await api(endpoint + `/assets/${asset.version}/verify`, {method:"POST"});
              check.textContent = fileStates[verification.status] || verification.status;
            } catch (failure) { check.textContent = failure.message; }
          }));
          actions.append(button, check);
          record.append(actions);
        }
        items.append(record);
      }
      status.textContent = data.total ? `共 ${data.total} 个登记版本 · 第 ${page} 页` : "该作品暂无已登记文件版本。";
      prev.hidden = page <= 1;
      next.hidden = page * data.per_page >= data.total;
    } catch (failure) { status.textContent = failure.message; }
  }
  prev.addEventListener("click", () => load(page-1));
  next.addEventListener("click", () => load(page+1));
  assets.querySelector("[data-asset-register]")?.addEventListener("submit", event => {
    event.preventDefault();
    const form = event.currentTarget;
    void busy(form.querySelector("button"), "登记中…", async () => {
      try {
        await api(endpoint + "/assets", {method:"POST", body:Object.fromEntries(new FormData(form))});
        notify("文件版本已登记。");
        await load();
      } catch (failure) { notify(failure.message, true); }
    });
  });
  void load();
}

const publish = document.querySelector("[data-publish]");
publish?.addEventListener("click", () => busy(publish, "发布中…", async () => {
  try {
    await api(`/api/works/${publish.dataset.publish}/status`, {method:"PATCH", body:{archive_status:"published"}});
    notify("档案已发布，可在智能检索中查询。");
    publish.hidden = true;
  } catch (failure) { notify(failure.message, true); }
}));

const related = document.querySelector("[data-related]");
if (related) {
  const status = related.querySelector("[data-related-status]");
  const items = related.querySelector("[data-related-items]");
  api(`/api/relations/work/${related.dataset.related}`, {params:{depth:2,limit:18}}).then(data => {
    for (const {node,distance} of data.recommendations) {
      const li = element("li");
      const link = element("a", node.label, "text-button");
      link.href = `/ui/works/${node.id}`;
      li.append(link, element("small", `${distance} 跳`));
      items.append(li);
    }
    status.textContent = items.children.length ? `发现 ${items.children.length} 件关联作品` : "两跳内暂无可见关联作品。";
  }).catch(failure => {status.textContent = failure.message;});
}
