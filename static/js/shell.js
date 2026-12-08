"use strict";

const navToggle = document.querySelector("[data-nav-toggle]");
if (navToggle) {
  const sidebar = document.querySelector("#site-navigation");
  const closeNavigation = (restoreFocus = false) => {
    document.body.classList.remove("nav-open");
    navToggle.setAttribute("aria-expanded", "false");
    navToggle.setAttribute("aria-label", "打开导航");
    if (restoreFocus) navToggle.focus();
  };
  navToggle.addEventListener("click", () => {
    const open = document.body.classList.toggle("nav-open");
    navToggle.setAttribute("aria-expanded", String(open));
    navToggle.setAttribute("aria-label", open ? "关闭导航" : "打开导航");
    if (open) (sidebar.querySelector("[aria-current=page]") || sidebar.querySelector("a")).focus();
  });
  document.addEventListener("keydown", (event) => {
    if (event.key === "Escape" && document.body.classList.contains("nav-open")) closeNavigation(true);
  });
  document.addEventListener("click", (event) => {
    if (!sidebar.contains(event.target) && !navToggle.contains(event.target)) closeNavigation();
  });
  window.matchMedia("(max-width: 690px)").addEventListener("change", () => closeNavigation());
}

const secretSwitch = document.querySelector("[data-secret-toggle]");
if (secretSwitch) {
  const input = document.querySelector("#login-secret");
  secretSwitch.addEventListener("click", () => {
    const show = input.type === "password";
    input.type = show ? "text" : "password";
    secretSwitch.textContent = show ? "隐藏" : "显示";
    secretSwitch.setAttribute("aria-pressed", String(show));
  });
}

const loginForm = document.querySelector("[data-login-form]");
if (loginForm) {
  const submit = loginForm.querySelector("button[type=submit]");
  const restore = () => { submit.disabled = false; submit.textContent = "登录"; };
  loginForm.addEventListener("submit", () => {
    submit.disabled = true;
    submit.textContent = "登录中…";
  });
  window.addEventListener("pageshow", restore);
}
