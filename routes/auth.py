"""数据库安全性：登录、会话、CSRF 和账号管理。"""

from hmac import compare_digest, digest
import secrets

from flask import (
    Blueprint, abort, current_app, g, redirect, render_template, request, session, url_for,
)
from werkzeug.security import check_password_hash, generate_password_hash

from db import get_db, write_transaction
from services.common import audit, require_row
from utils.decorators import require_roles
from utils.validators import choice, integer, json_object, only_fields, password_value, username_value


bp = Blueprint("auth", __name__)
ROLES = ("admin", "inheritor", "expert", "user")
USER_FIELDS = "user_id, username, role, inheritor_id, is_active, created_at"
_DUMMY_HASH = generate_password_hash(secrets.token_urlsafe(24), method="scrypt")


def csrf_token():
    if "_csrf" not in session:
        session["_csrf"] = secrets.token_urlsafe(32)
    return session["_csrf"]


def _auth_stamp(stored_hash):
    return digest(str(current_app.secret_key).encode(), stored_hash.encode(), "sha256").hex()


def load_user():
    g.user = None
    user_id = session.get("user_id")
    if user_id is None:
        return
    row = get_db().execute(
        f"SELECT {USER_FIELDS}, password_hash FROM system_user WHERE user_id = ? AND is_active = 1",
        (user_id,),
    ).fetchone()
    if row is None or not compare_digest(session.get("_auth_stamp", ""), _auth_stamp(row["password_hash"])):
        session.clear()
        return
    g.user = {key: row[key] for key in row.keys() if key != "password_hash"}


def protect_csrf():
    if request.method in ("GET", "HEAD", "OPTIONS"):
        return
    expected = session.get("_csrf")
    supplied = request.headers.get("X-CSRF-Token") or request.form.get("csrf_token", "")
    if not expected or not supplied.isascii() or not compare_digest(expected, supplied):
        abort(400, description="CSRF 校验失败，请刷新页面再试。")


def init_app(app):
    app.before_request(load_user)
    app.before_request(protect_csrf)
    app.jinja_env.globals["csrf_token"] = csrf_token

    @app.after_request
    def private_response(response):
        if request.path.startswith("/api/") or request.path == "/login" or g.get("user"):
            response.headers["Cache-Control"] = "no-store"
        return response


@bp.get("/api/session")
def session_status():
    return {"user": g.user, "csrf_token": csrf_token()}


@bp.get("/login")
def login_page():
    if g.user:
        return redirect(url_for("home"))
    return render_template("login.html")


@bp.post("/login")
@bp.post("/api/login")
def login():
    api = request.is_json or request.path.startswith("/api/")
    data = json_object() if request.is_json else request.form
    name = data.get("username")
    candidate = data.get("password")
    row = None
    if isinstance(name, str) and len(name) <= 64:
        row = get_db().execute(
            "SELECT user_id, username, role, is_active, password_hash FROM system_user WHERE username = ?",
            (name.strip().lower(),),
        ).fetchone()
    key = row["password_hash"] if row else _DUMMY_HASH
    valid = isinstance(candidate, str) and len(candidate) <= 128 and check_password_hash(key, candidate)
    if row is None or not valid or row["is_active"] != 1:
        message = "用户名或口令不正确，或账号已停用。"
        if api:
            return {"error": message}, 401
        return render_template("login.html", error=message), 401

    connection = get_db()
    with write_transaction(connection):
        if not connection.execute(
            "SELECT 1 FROM system_user WHERE user_id = ? AND password_hash = ? AND is_active = 1",
            (row["user_id"], key),
        ).fetchone():
            abort(401, description="账号信息已变更，请重新登录。")
        audit(connection, row["user_id"], "user.login", "system_user", row["user_id"], "验证口令后登录")
    session.clear()
    session.permanent = True
    session["user_id"] = row["user_id"]
    session["_auth_stamp"] = _auth_stamp(key)
    csrf = csrf_token()
    if api:
        return {
            "user": {"user_id": row["user_id"], "username": row["username"], "role": row["role"]},
            "redirect": url_for("home"), "csrf_token": csrf,
        }
    return redirect(url_for("home"), code=303)


@bp.post("/api/logout")
@bp.post("/logout")
@require_roles()
def logout():
    session.clear()
    if request.path.startswith("/api/") or request.is_json:
        return {"user": None, "csrf_token": csrf_token()}
    return redirect(url_for("auth.login_page"), code=303)


@bp.get("/api/users")
@require_roles("admin")
def user_list():
    rows = get_db().execute(f"SELECT {USER_FIELDS} FROM system_user ORDER BY user_id")
    return {"items": [dict(row) for row in rows]}


@bp.post("/api/users")
@require_roles("admin")
def user_create():
    data = json_object()
    only_fields(data, ("username", "password", "role", "inheritor_id"))
    name = username_value(data.get("username"))
    role = choice(data.get("role"), ROLES, "role")
    profile = data.get("inheritor_id")
    if role == "inheritor":
        profile = integer(profile, "inheritor_id")
    elif profile is not None:
        abort(400, description="仅传承人账号可绑定档案。")
    hashed = generate_password_hash(password_value(data.get("password")), method="scrypt")
    connection = get_db()
    with write_transaction(connection):
        uid = connection.execute(
            "INSERT INTO system_user(username, password_hash, role, inheritor_id) VALUES (?, ?, ?, ?)",
            (name, hashed, role, profile),
        ).lastrowid
        audit(connection, g.user["user_id"], "user.create", "system_user", uid)
        row = require_row(connection, f"SELECT {USER_FIELDS} FROM system_user WHERE user_id = ?", (uid,))
    return dict(row), 201


@bp.get("/api/users/<int:user_id>")
@require_roles("admin")
def user_detail(user_id):
    return dict(require_row(get_db(), f"SELECT {USER_FIELDS} FROM system_user WHERE user_id = ?", (user_id,)))


@bp.patch("/api/users/<int:user_id>")
@require_roles("admin")
def user_update(user_id):
    data = json_object()
    only_fields(data, ("is_active", "password"))
    active = data.get("is_active")
    if "is_active" in data and (type(active) not in (bool, int) or active not in (0, 1)):
        abort(400, description="is_active 仅接受 0 或 1。")
    if not data or (active == 0 and user_id == g.user["user_id"]):
        abort(400, description="请提供有效修改，且不能停用当前账号。")
    hashed = generate_password_hash(password_value(data["password"]), method="scrypt") if "password" in data else None
    connection = get_db()
    with write_transaction(connection):
        require_row(connection, "SELECT user_id FROM system_user WHERE user_id = ?", (user_id,))
        connection.execute(
            """UPDATE system_user SET is_active = coalesce(?, is_active),
               password_hash = coalesce(?, password_hash) WHERE user_id = ?""",
            (active, hashed, user_id),
        )
        audit(connection, g.user["user_id"], "user.update", "system_user", user_id)
        row = require_row(connection, f"SELECT {USER_FIELDS} FROM system_user WHERE user_id = ?", (user_id,))
    return dict(row)
