"""仅管理员可读取系统统计及审计。"""

from flask import Blueprint, g, request

from db import get_db
from services import report_service as service
from utils.decorators import require_roles


bp = Blueprint("reports", __name__, url_prefix="/api/reports")


@bp.get("")
@bp.get("/summary")
@require_roles("admin")
def summary():
    return service.summary(get_db(), request.args.get("min_events", 1))


@bp.get("/dashboard")
@require_roles()
def dashboard():
    return service.summary(get_db(), 1, g.user)


@bp.get("/logs")
@require_roles("admin")
def logs():
    return service.logs(get_db(), request.args)
