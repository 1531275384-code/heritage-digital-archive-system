# 模拟演示账号

这些账号仅用于本机课程演示。执行 `python scripts/seed_data.py` 后，真实演示口令写入数据库同目录下的 `.env.demo-<库名>-*.local`。程序只显示文件路径。每次重置重新生成口令，以最近一次成功运行显示的路径为准。

| 角色 | 数量 | 模拟登录名 |
| --- | ---: | --- |
| 管理员 `admin` | 1 | `demo_admin01` |
| 专家 `expert` | 3 | `demo_expert01` 至 `demo_expert03` |
| 传承人 `inheritor` | 4 | `demo_inheritor01` 至 `demo_inheritor04` |
| 普通用户 `user` | 4 | `demo_user01` 至 `demo_user04` |

本地文件中的键是登录名的大写写法，值为对应的登录口令。SQLite 仅存储 Werkzeug 生成的带盐 scrypt 哈希。示例文档和 CSV 均不提供实际口令或哈希。

【对应《数据库系统概论》知识点】

数据库安全性、数据库应用程序、数据管理及实体完整性。
