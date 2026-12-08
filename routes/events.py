"""传承活动和活动项目关联接口。"""

from flask import Blueprint, g, request

from db import get_db
from services import event_service as service
from utils.decorators import require_roles
from utils.validators import json_object


bp = Blueprint("events", __name__, url_prefix="/api/events")


@bp.get("")
def listing():
    return service.list_events(get_db(), request.args)


@bp.get("/<int:event_id>")
def detail(event_id):
    return service.detail(get_db(), event_id)


@bp.post("")
@require_roles("admin")
def create():
    return service.create(get_db(), g.user["user_id"], json_object()), 201


@bp.patch("/<int:event_id>")
@require_roles("admin")
def update(event_id):
    return service.update(get_db(), g.user["user_id"], event_id, json_object())
