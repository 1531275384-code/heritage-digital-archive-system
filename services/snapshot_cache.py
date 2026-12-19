"""在 SQLite 读快照内计算派生结构缓存键。"""
from collections import OrderedDict
from threading import Lock


def scope_key(db, actor):
    state = db.execute("SELECT catalog,visibility FROM archive_revision WHERE id=1").fetchone()
    role = actor["role"] if actor else "user"
    if role == "expert":
        return state["catalog"], role, actor["user_id"], state["visibility"]
    if role == "inheritor":
        return state["catalog"], role, actor["inheritor_id"]
    return state["catalog"], "admin" if role == "admin" else "public"


class SnapshotCache:
    def __init__(self, capacity):
        self.capacity = capacity
        self.entries = OrderedDict()
        self.lock = Lock()

    def get(self, key, build, *, slot):
        # 在同一进程中，每个版本首次构建一次，避免冷请求重复分配倒排表。
        with self.lock:
            current = self.entries.get(slot)
            if current is None or current[0] != key:
                current = self.entries[slot] = (key, build())
                self.entries.move_to_end(slot)
                if len(self.entries) > self.capacity:
                    self.entries.popitem(last=False)
            else:
                self.entries.move_to_end(slot)
            return current[1]
