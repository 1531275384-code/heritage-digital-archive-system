"""Jinja 页面入口。业务读写继续通过有权限约束的 Flask 接口。"""

from functools import wraps

from flask import Blueprint, abort, g, redirect, render_template, request, url_for

from db import get_db, read_snapshot
from services import data_service, project_service, work_service
from utils.validators import choice, integer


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
        ("", [("home", "⌂", "档案总览", ()), ("pages.search", "⌕", "智能检索", ())]),
        ("档案管理", [
            ("pages.project_list", "▤", "非遗项目", ()),
            ("pages.inheritor_list", "◎", "传承人", ()),
            ("pages.technique_list", "▧", "传统技艺", ()),
            ("pages.work_list", "▣", "数字作品", ()),
            ("pages.event_list", "▦", "传承活动", ()),
        ]),
        ("授权溯源", [
            ("pages.applications", "◇", "授权申请", ()),
            ("pages.reviews", "✓", "专家审核", ("expert",)),
            ("pages.licenses", "▱", "授权记录", ()),
        ]),
        ("系统", [("pages.statistics", "▥", "数据统计", ("admin",)), ("pages.data_management", "≋", "数据管理", ("admin",)), ("pages.account", "◎", "个人账户", ())]),
    ]
    actor = g.get("user")
    navigation = []
    if actor:
        for section, entries in sections:
            visible = [
                {"url": url_for(endpoint), "icon": icon, "label": label,
                 "active": request.endpoint == endpoint
                 or (endpoint == "pages.project_list" and request.endpoint == "pages.project_detail")}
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


@bp.get("/projects")
@page_access()
def project_list():
    return render_template("catalog.html", page_title="非遗项目", page_description="按地区、类别和级别检索非遗项目。", resource="projects")


@bp.get("/projects/<int:project_id>")
@page_access()
def project_detail(project_id):
    with read_snapshot(get_db()) as db:
        project = project_service.detail(db, project_id, g.user)
    return render_template("project_detail.html", page_title="项目详情", project=project)


@bp.get("/inheritors")
@page_access()
def inheritor_list():
    return render_template("catalog.html", page_title="传承人", page_description="查阅传承等级、所属机构和项目关联。", resource="inheritors")


@bp.get("/techniques")
@page_access()
def technique_list():
    return render_template("catalog.html", page_title="传统技艺", page_description="查阅技艺的所属项目、材料与制作步骤。", resource="techniques")


@bp.get("/works")
@page_access()
def work_list():
    return render_template("catalog.html", page_title="数字作品", page_description="检索数字档案，查阅作品的项目、创作者与归档状态。", resource="works")


@bp.get("/events")
@page_access()
def event_list():
    return render_template("catalog.html", page_title="传承活动", page_description="按类型和时间检索展览、展演、传习活动及相关项目。", resource="events")


@bp.get("/applications")
@page_access()
def applications():
    return render_template("authorization.html", page_title="授权申请", mode="applications",
                           page_description="查看账号可见的申请、审核意见与处理进度。")


@bp.get("/reviews")
@page_access("expert")
def reviews():
    return render_template("authorization.html", page_title="专家审核", mode="reviews",
                           page_description="核对作品使用条件，填写审核意见并查阅本人经办记录。")


@bp.get("/licenses")
@page_access()
def licenses():
    return render_template("authorization.html", page_title="授权记录", mode="licenses",
                           page_description="按授权编号、作品或申请人查询许可证与溯源记录。")


@bp.get("/search")
@page_access()
def search():
    return render_template("search.html", page_title="智能检索")


@bp.get("/works/<int:work_id>")
@page_access()
def work_detail(work_id):
    with read_snapshot(get_db()) as db:
        result = data_service.work_context(db, work_id, g.user, {"per_page": 10})
    return render_template("resource_detail.html", page_title="资源详情", **result)


@bp.get("/relations/<kind>/<int:key>")
@page_access()
def relation_graph(kind, key):
    choice(kind, ("work", "project", "technique", "inheritor", "event", "region"), "kind")
    integer(key, "id")
    return render_template("relations.html", page_title="关联分析", kind=kind, key=key)


@bp.get("/applications/<int:application_id>/evidence")
@page_access()
def evidence(application_id):
    from services.authorization_service import detail

    application = detail(get_db(), g.user, application_id)
    return render_template("evidence.html", page_title="授权证据链", application=application)


@bp.get("/data")
@page_access("admin")
def data_management():
    return render_template("data_management.html", page_title="数据管理")
