"""集中处理会话身份与角色权限。"""

from functools import wraps

from flask import abort, g


def require_roles(*roles):
    def decorate(view):
        @wraps(view)
        def checked(*args, **kwargs):
            actor = g.get("user")
            if actor is None:
                abort(401, description="请先登录。")
            if roles and actor["role"] not in roles:
                abort(403, description="当前角色无权执行此操作。")
            return view(*args, **kwargs)
        return checked
    return decorate
