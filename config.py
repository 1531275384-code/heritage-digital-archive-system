"""集中管理应用数据库与会话设置。"""

from datetime import timedelta
from pathlib import Path
import os
import secrets

from algorithms.retrieval import DEFAULT_WEIGHTS, weights_for
from db import DEFAULT_DB_PATH


def local_secret(instance: Path) -> str:
    """第一次运行生成签名密钥，之后在本机重复使用。"""
    instance.mkdir(parents=True, exist_ok=True)
    path = instance / ".env.flask-secret"
    try:
        with path.open("x", encoding="ascii") as file:
            file.write(secrets.token_urlsafe(48))
    except FileExistsError:
        pass
    value = path.read_text(encoding="ascii").strip()
    if len(value) < 32:
        raise RuntimeError("本机会话密钥文件格式无效。")
    return value


def configure(app, overrides=None) -> None:
    app.config.from_mapping(
        DATABASE=os.environ.get("HERITAGE_DATABASE", str(DEFAULT_DB_PATH)),
        MAX_CONTENT_LENGTH=64 * 1024,
        SESSION_COOKIE_HTTPONLY=True,
        SESSION_COOKIE_SAMESITE="Lax",
        SESSION_COOKIE_SECURE=os.environ.get("HERITAGE_HTTPS") == "1",
        PERMANENT_SESSION_LIFETIME=timedelta(hours=8),
    )
    weights = os.environ.get("HERITAGE_SEARCH_WEIGHTS")
    app.config.update(
        ARCHIVE_SEARCH_WEIGHTS=tuple(map(float, weights.split(","))) if weights else DEFAULT_WEIGHTS,
        ARCHIVE_INDEX_FILE=os.environ.get("HERITAGE_INDEX_FILE"),
        ARCHIVE_MEDIA_ROOT=os.environ.get("HERITAGE_MEDIA_ROOT", str(Path(app.instance_path) / "media")),
    )
    app.config.update(overrides or {})
    app.config["ARCHIVE_SEARCH_WEIGHTS"] = weights_for(app.config["ARCHIVE_SEARCH_WEIGHTS"])
    path = Path(app.config["DATABASE"]).expanduser().resolve()
    if app.testing and path == DEFAULT_DB_PATH.resolve():
        raise RuntimeError("测试应用必须明确指定独立的 SQLite 文件。")
    app.config["DATABASE"] = path
    if not app.config["SECRET_KEY"]:
        app.config["SECRET_KEY"] = (
            secrets.token_urlsafe(48) if app.testing else
            os.environ.get("HERITAGE_SECRET_KEY") or local_secret(Path(app.instance_path))
        )
