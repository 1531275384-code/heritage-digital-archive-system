"""projects 档案接口。"""

from flask import Blueprint, g, request

from db import get_db
from services import project_service as service
from utils.decorators import require_roles
from utils.validators import json_object


bp = Blueprint("projects", __name__, url_prefix="/api/projects")


@bp.get("")
def listing():
    return service.list_projects(get_db(), request.args, g.user)


@bp.get("/options")
@require_roles()
def options():
    return service.options(get_db(), g.user)


@bp.get("/<int:project_id>")
def detail(project_id):
    return service.detail(get_db(), project_id, g.user)


@bp.post("")
@require_roles("admin")
def create():
    return service.create(get_db(), g.user["user_id"], json_object()), 201


@bp.patch("/<int:project_id>")
@require_roles("admin")
def update(project_id):
    return service.update(get_db(), g.user["user_id"], project_id, json_object())


@bp.delete("/<int:project_id>")
@require_roles("admin")
def delete(project_id):
    service.delete(get_db(), g.user["user_id"], project_id)
    return "", 204

@bp.put("/<int:project_id>/inheritors")
@require_roles("admin")
def affiliations(project_id):
    return service.replace_inheritors(get_db(), g.user["user_id"], project_id, json_object())
