"""Jinja 页面入口。业务读写继续通过有权限约束的 Flask 接口。"""

from functools import wraps

from flask import Blueprint, abort, g, redirect, render_template, request, url_for


bp = Blueprint("pages", __name__, url_prefix="/ui")
ROLE_LABELS = {"admin": "管理员", "inheritor": "传承人", "expert": "专家审核员", "user": "普通用户"}


def page_access(*roles):
    def decorate(view):
        @wraps(view)
        def checked(*args, **kwargs):
            if not g.get("user"):
                return redirect(url_for("auth.login_page"))
            if roles and g.user["role"] not in roles:
                abort(403, description="当前角色无权进入此页面。")
            return view(*args, **kwargs)
        return checked
    return decorate


@bp.app_context_processor
def layout_context():
    sections = [
        ("", [("home", "⌂", "档案总览", ())]),
        ("系统", [("pages.statistics", "▥", "数据统计", ("admin",)), ("pages.account", "◎", "个人账户", ())]),
    ]
    actor = g.get("user")
    navigation = []
    if actor:
        for section, entries in sections:
            visible = [
                {"url": url_for(endpoint), "icon": icon, "label": label,
                 "active": request.endpoint == endpoint}
                for endpoint, icon, label, roles in entries if not roles or actor["role"] in roles
            ]
            if visible:
                navigation.append((section, visible))
    return {"navigation": navigation, "role_labels": ROLE_LABELS}


@bp.get("/account")
@page_access()
def account():
    return render_template("account.html", page_title="个人账户")


@bp.get("/statistics")
@page_access("admin")
def statistics():
    return render_template("home.html", page_title="数据统计", analytics=True)
