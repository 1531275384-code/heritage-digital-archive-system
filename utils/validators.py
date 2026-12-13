"""验证表单与 JSON 的值域。SQL 绑定由服务层完成。"""

from datetime import date, datetime
import re

from flask import abort, request


def json_object():
    data = request.get_json()
    if not isinstance(data, dict):
        abort(400, description="请求正文必须是 JSON 对象。")
    return data


def only_fields(data, names):
    if set(data) - set(names):
        abort(400, description="请求包含不可写字段。")


def text_value(value, field, limit=200, *, optional=False):
    if value is None and optional:
        return None
    if not isinstance(value, str) or not value.strip() or "\0" in value or len(value.strip()) > limit:
        abort(400, description=f"{field} 必须是 1 至 {limit} 字的文本。")
    return value.strip()


def integer(value, field, maximum=2**63 - 1):
    if isinstance(value, str) and len(value) <= 19 and value.isascii() and value.isdecimal():
        value = int(value)
    if type(value) is not int or not 1 <= value <= maximum:
        abort(400, description=f"{field} 必须是有效正整数。")
    return value


def choice(value, allowed, field):
    if not isinstance(value, str) or value not in allowed:
        abort(400, description=f"{field} 取值无效。")
    return value


def date_value(value, field):
    try:
        parsed = date.fromisoformat(value)
        if parsed.isoformat() == value:
            return value
    except (ValueError, TypeError):
        pass
    abort(400, description=f"{field} 必须是 YYYY-MM-DD 格式的日期。")


def utc_timestamp(value, field):
    try:
        parsed = datetime.strptime(value, "%Y-%m-%d %H:%M:%S")
        if parsed.isoformat(" ", timespec="seconds") == value:
            return value
    except (ValueError, TypeError):
        pass
    abort(400, description=f"{field} 必须是 YYYY-MM-DD HH:MM:SS 格式的 UTC 时间。")


def username_value(value):
    if isinstance(value, str):
        value = value.strip().lower()
        if re.fullmatch(r"[a-z0-9_]{3,32}|[一-鿿]{2,32}", value):
            return value
    abort(400, description="登录名须为 2 至 32 个汉字，或 3 至 32 个英文字母、数字或下划线。")


def password_value(value):
    if not isinstance(value, str) or not 10 <= len(value) <= 128 or "\0" in value:
        abort(400, description="新口令长度须为 10 至 128 个字符。")
    return value
