import {api, element} from "./api.js";

const root = document.querySelector("[data-relation-kind]");
const canvas = root.querySelector("canvas");
const paths = root.querySelector("[data-path-list]");
const status = root.querySelector("[data-graph-status]");
const form = root.querySelector("form");
const kinds = {work:"作品", project:"项目", technique:"技艺", event:"活动", region:"地区", inheritor:"传承人"};
const labels = {located_in:"所在地区", part_of:"上级地区", has_inheritor:"传承参与", belongs_to_project:"所属项目",
                created_by:"创作者", features_project:"活动关联项目"};
const key = node => node.kind + ":" + node.id;
let requestNumber = 0;

function draw(data) {
  const layers = [[data.start]];
  for (const entry of data.items) (layers[entry.distance] ||= []).push(entry.node);
  const positions = new Map();
  const ctx = canvas.getContext("2d");
  const width = canvas.width;
  const height = canvas.height = Math.max(270, 52 * Math.max(...layers.map(layer => layer.length)) + 64);
  const step = (width - 180) / Math.max(layers.length - 1, 1);
  ctx.fillStyle = "#fffefa"; ctx.fillRect(0, 0, width, height);
  ctx.textAlign = "center"; ctx.textBaseline = "middle";
  layers.forEach((nodes, distance) => {
    const x = layers.length === 1 ? width / 2 : 90 + distance * step;
    const yStep = (height - 62) / nodes.length;
    ctx.fillStyle = "#596057";
    ctx.font = "14px Microsoft YaHei, sans-serif";
    ctx.fillText(distance ? `${distance} 跳` : "起点", x, 24);
    nodes.forEach((node, i) => positions.set(key(node), {x,y:50+(i+.5)*yStep,node}));
  });
  const rendered = new Set();
  ctx.strokeStyle = "#8da398"; ctx.lineWidth = 1.5;
  for (const entry of data.items) {
    for (const {from,to} of entry.path) {
      const edge = key(from) + ">" + key(to);
      if (rendered.has(edge)) continue;
      rendered.add(edge);
      const a = positions.get(key(from)), b = positions.get(key(to));
      ctx.beginPath(); ctx.moveTo(a.x+76,a.y); ctx.lineTo(b.x-76,b.y); ctx.stroke();
    }
  }
  for (const {x,y,node} of positions.values()) {
    const selected = key(node) === key(data.start);
    ctx.fillStyle = selected ? "#536f60" : "#e9efe8";
    ctx.strokeStyle = "#a4b3a8";
    ctx.beginPath(); ctx.roundRect(x-76,y-23,152,46,8); ctx.fill(); ctx.stroke();
    ctx.fillStyle = selected ? "#fffefa" : "#445b4c";
    ctx.font = "12px Microsoft YaHei, sans-serif"; ctx.fillText(kinds[node.kind] + " · " + node.code, x, y-9, 140);
    ctx.font = "bold 14px Microsoft YaHei, sans-serif";
    const short = Array.from(node.label).slice(0,10).join("");
    ctx.fillText(short === node.label ? short : short + "…", x, y+10, 140);
  }
}

function pathItem(entry) {
  const li = element("li");
  const item = entry.node;
  const description = [entry.path[0].from.label];
  for (const step of entry.path) description.push(
    `—${labels[step.relation] || step.relation}${step.reverse ? "（反向）" : ""}→ ${step.to.label}`);
  const title = element(item.kind === "work" || item.kind === "project" ? "a" : "strong",
    `${item.label} · ${entry.distance} 跳`, "text-button");
  if (item.kind === "work" || item.kind === "project") title.href = `/ui/${item.kind}s/${item.id}`;
  li.append(title, element("p", description.join(" ")));
  return li;
}

async function load() {
  const serial = ++requestNumber;
  status.textContent = "正在查询路径…";
  try {
    const data = await api(`/api/relations/${root.dataset.relationKind}/${root.dataset.relationKey}`,
      {params:{depth:form.elements.depth.value,limit:12}});
    if (serial !== requestNumber) return;
    document.querySelector("[data-graph-origin]").textContent = `${data.start.label} · ${data.start.code}`;
    status.textContent = data.items.length ? `图中展示 ${data.items.length} 个关联节点 · ${data.recommendations.length} 件关联作品` : "当前范围内无关联节点。";
    paths.replaceChildren(...data.items.map(pathItem));
    canvas.parentElement.hidden = false;
    draw(data);
  } catch (failure) {
    if (serial !== requestNumber) return;
    status.textContent = failure.message;
    canvas.parentElement.hidden = true;
    paths.replaceChildren();
  }
}
form.addEventListener("submit", event => { event.preventDefault(); void load(); });
void load();
