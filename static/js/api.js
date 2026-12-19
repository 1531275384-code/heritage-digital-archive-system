// 同源 JSON 请求统一发送 CSRF，保留后端的业务错误提示。
export async function api(path, {method = "GET", body, params} = {}) {
  const url = new URL(path, location.origin);
  if (params) for (const [key, value] of Object.entries(params)) {
    if (value !== "" && value !== null && value !== undefined) url.searchParams.set(key, value);
  }
  const headers = {Accept: "application/json"};
  if (method !== "GET") headers["X-CSRF-Token"] = document.querySelector('meta[name="csrf-token"]').content;
  const multipart = body instanceof FormData;
  if (body !== undefined && !multipart) headers["Content-Type"] = "application/json";
  const response = await fetch(url, {method, headers, body: multipart ? body : JSON.stringify(body)});
  if (response.status === 204) return null;
  const payload = await response.json().catch(() => ({}));
  if (response.status === 401) location.assign("/login");
  if (!response.ok) {
    const failure = new Error(payload.error || "无法完成请求，请稍后重试。");
    failure.payload = payload;
    throw failure;
  }
  return payload;
}

export function element(tag, text, className) {
  const node = document.createElement(tag);
  if (text !== undefined && text !== null) node.textContent = text;
  if (className) node.className = className;
  return node;
}

export function notify(message, error = false) {
  const toast = element("div", message, error ? "toast error" : "toast");
  const region = document.querySelector("[data-toasts]");
  region.append(toast);
  setTimeout(() => toast.remove(), error ? 7000 : 3200);
}

export async function allPages(path, params = {}) {
  const objects = [];
  for (let page = 1; ; page += 1) {
    const result = await api(path, {params: {...params, page, per_page: 100}});
    objects.push(...result.items);
    if (!result.items.length || objects.length >= result.total) return objects;
  }
}

export async function busy(button, message, run) {
  if (button.disabled) return;
  const original = button.textContent;
  button.disabled = true;
  button.textContent = message;
  try {
    return await run();
  } finally {
    button.textContent = original;
    button.disabled = false;
  }
}
