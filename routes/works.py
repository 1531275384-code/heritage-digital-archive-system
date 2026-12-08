"""数字作品元数据接口。"""

from flask import Blueprint, g, request

from db import get_db
from services import work_service as service
from utils.decorators import require_roles
from utils.validators import json_object


bp = Blueprint("works", __name__, url_prefix="/api/works")


@bp.get("")
def listing():
    return service.list_works(get_db(), request.args, g.user)


@bp.get("/<int:work_id>")
def detail(work_id):
    return service.detail(get_db(), work_id, g.user)


@bp.post("")
@require_roles("admin", "inheritor")
def create():
    return service.create(get_db(), g.user, json_object()), 201


@bp.patch("/<int:work_id>")
@require_roles("admin", "inheritor")
def update(work_id):
    return service.update(get_db(), g.user, work_id, json_object())


@bp.delete("/<int:work_id>")
@require_roles("admin", "inheritor")
def delete(work_id):
    service.delete(get_db(), g.user, work_id)
    return "", 204


@bp.patch("/<int:work_id>/status")
@require_roles("admin")
def state(work_id):
    return service.set_status(get_db(), g.user, work_id, json_object())
