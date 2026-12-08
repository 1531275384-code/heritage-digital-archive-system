"""授权申请、审核、撤回和许可追溯接口。"""

from flask import Blueprint, g, request

from db import get_db
from services import authorization_service as service
from utils.decorators import require_roles
from utils.validators import json_object


bp = Blueprint("authorizations", __name__, url_prefix="/api/authorizations")


@bp.get("")
@require_roles()
def listing():
    return service.list_applications(get_db(), g.user, request.args)


@bp.get("/pending")
@require_roles("expert")
def pending():
    return service.pending(get_db(), request.args)


@bp.get("/<int:application_id>")
@require_roles()
def detail(application_id):
    return service.detail(get_db(), g.user, application_id)


@bp.get("/<int:application_id>/history")
@require_roles()
def history(application_id):
    return service.history(get_db(), g.user, application_id)


@bp.get("/licenses/<license_no>")
@require_roles()
def license_detail(license_no):
    return service.by_license(get_db(), g.user, license_no)


@bp.post("")
@require_roles("user")
def submit():
    return service.submit(get_db(), g.user, json_object()), 201


@bp.post("/<int:application_id>/withdraw")
@require_roles("user")
def withdraw(application_id):
    return service.withdraw(get_db(), g.user, application_id)


@bp.post("/<int:application_id>/review")
@require_roles("expert")
def review(application_id):
    return service.review(get_db(), g.user, application_id, json_object())
