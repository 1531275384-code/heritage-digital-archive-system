"""techniques 档案接口。"""

from flask import Blueprint, g, request

from db import get_db
from services import technique_service as service
from utils.decorators import require_roles
from utils.validators import json_object


bp = Blueprint("techniques", __name__, url_prefix="/api/techniques")


@bp.get("")
def listing():
    return service.list_techniques(get_db(), request.args)


@bp.get("/<int:technique_id>")
def detail(technique_id):
    return service.detail(get_db(), technique_id)


@bp.post("")
@require_roles("admin")
def create():
    return service.create(get_db(), g.user["user_id"], json_object()), 201


@bp.patch("/<int:technique_id>")
@require_roles("admin")
def update(technique_id):
    return service.update(get_db(), g.user["user_id"], technique_id, json_object())


@bp.delete("/<int:technique_id>")
@require_roles("admin")
def delete(technique_id):
    service.delete(get_db(), g.user["user_id"], technique_id)
    return "", 204
