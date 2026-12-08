"""inheritors 档案接口。"""

from flask import Blueprint, g, request

from db import get_db
from services import inheritor_service as service
from utils.decorators import require_roles
from utils.validators import json_object


bp = Blueprint("inheritors", __name__, url_prefix="/api/inheritors")


@bp.get("")
def listing():
    return service.list_inheritors(get_db(), request.args)


@bp.get("/<int:inheritor_id>")
def detail(inheritor_id):
    return service.detail(get_db(), inheritor_id)


@bp.post("")
@require_roles("admin")
def create():
    return service.create(get_db(), g.user["user_id"], json_object()), 201


@bp.patch("/<int:inheritor_id>")
@require_roles("admin")
def update(inheritor_id):
    return service.update(get_db(), g.user["user_id"], inheritor_id, json_object())


@bp.delete("/<int:inheritor_id>")
@require_roles("admin")
def delete(inheritor_id):
    service.delete(get_db(), g.user["user_id"], inheritor_id)
    return "", 204
