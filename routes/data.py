"""管理员数据治理与按原范围读取档案补充事实。"""
from pathlib import Path
from tempfile import TemporaryDirectory
import sqlite3

from flask import Blueprint, abort, current_app, g, request
from werkzeug.utils import secure_filename

from db import get_db, read_snapshot
from scripts.catalog_exchange import FIELDS, apply_batch
from scripts.media_assets import register
from services import data_service, work_service
from utils.decorators import require_roles
from utils.validators import choice, integer, json_object, only_fields, text_value

bp = Blueprint("archive_data", __name__, url_prefix="/api")


@bp.get("/data/batches")
@require_roles("admin")
def batches():
    with read_snapshot(get_db()) as db:
        return data_service.dashboard(db, request.args)


@bp.post("/data/import")
@require_roles("admin")
def import_data():
    if request.mimetype != "multipart/form-data":
        abort(415, description="请选择 JSON 或 CSV 文件上传。")
    fmt = choice(request.form.get("format"), ("json", "csv"), "format")
    uploads = request.files.getlist("files")
    if fmt == "json":
        if len(uploads) != 1 or Path(uploads[0].filename or "").suffix.lower() != ".json":
            abort(400, description="JSON 导入须上传一份 .json 文件。")
        original = uploads[0].filename.replace("\\", "/").rsplit("/", 1)[-1]
        source = text_value(original, "文件名", 160)
        names = [secure_filename(source) or "catalog.json"]
    else:
        names = [file.filename for file in uploads]
        if len(names) != len(FIELDS) or set(names) != {group + ".csv" for group in FIELDS}:
            abort(400, description="请选择 regions、projects、techniques、sources 四份标准 CSV 文件。")
        source = "regions.csv + projects.csv + techniques.csv + sources.csv"
    with TemporaryDirectory(prefix="archive-import-") as folder:
        root = Path(folder)
        for upload, name in zip(uploads, names, strict=True):
            upload.save(root / name)
        result = apply_batch(get_db(), root / names[0] if fmt == "json" else root, fmt, source,
                             actor_id=g.user["user_id"])
    return result, 201 if result["status"] == "accepted" else 422


@bp.get("/projects/<int:project_id>/sources")
@require_roles()
def sources(project_id):
    with read_snapshot(get_db()) as db:
        return data_service.sources(db, project_id, g.user, request.args)


@bp.get("/works/<int:work_id>/context")
@require_roles()
def context(work_id):
    with read_snapshot(get_db()) as db:
        return data_service.work_context(db, work_id, g.user, request.args)


@bp.post("/works/<int:work_id>/assets")
@require_roles("admin")
def register_asset(work_id):
    db = get_db()
    work = work_service.detail(db, work_id, g.user)
    payload = json_object()
    only_fields(payload, ("path", "version"))
    version = integer(payload.get("version"), "version")
    relative = text_value(payload.get("path"), "path", 240)
    try:
        result = register(db, Path(current_app.config["ARCHIVE_MEDIA_ROOT"]), work["work_code"], version, relative)
    except ValueError as error:
        abort(400, description=str(error))
    except (OSError, RuntimeError):
        abort(400, description="无法读取受控媒体目录中的文件。")
    return result, 201


@bp.post("/works/<int:work_id>/assets/<int:version>/verify")
@require_roles("admin")
def verify_asset(work_id, version):
    with read_snapshot(get_db()) as db:
        return data_service.verify_asset(db, integer(work_id, "work_id"), integer(version, "version"),
                                         Path(current_app.config["ARCHIVE_MEDIA_ROOT"]))
