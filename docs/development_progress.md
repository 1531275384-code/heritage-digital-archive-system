# 开发进度

## 步骤 0 · 开发环境与 GitHub 初始化

| 项目 | 记录 |
| --- | --- |
| 本地环境 | 2026-12-07 检查 Windows 环境。系统 `python` 别名无法运行，使用可运行的 Codex 内置 Python 3.12.14。Git 版本为 2.56.0.windows.4。 |
| 项目目录 | `heritage_system/`。初始文件为 README、依赖清单、忽略规则、进度记录和 `instance/.gitkeep`。 |
| Python 虚拟环境 | 已创建并在 PowerShell 激活 `.venv/`，验证 Python 3.12.14 和 `python -m pip` 25.0.1 可运行。Windows 应用控制策略阻止直接运行 `pip.exe`。本阶段无需安装应用依赖。 |
| Git 分支与身份 | `main`。已按用户提供的信息配置并验证本仓库的提交用户名与邮箱。 |
| GitHub 仓库配置 | 已用 GitHub CLI 2.106.1 创建 [私有仓库](https://github.com/1531275384-code/heritage-digital-archive-system)，验证仓库归属、可见性和管理员权限。通过 Git HTTPS 确认远程仓库为空，并配置为 `origin`。 |
| 环境与文件检查 | 验证虚拟环境中的 Python、pip 和 SQLite，检查初始文件清单、空白、忽略规则及常见凭据。 |
| 对应教材知识点 | 数据库系统概述、数据库应用程序开发环境。教材章节待按实际版本目录核对。 |
| Commit Message | `chore: initialize project and GitHub workflow`。 |
| Commit SHA | `971f91472a22d95daaab1d91fc98ca9eb9dd0ca9`。 |
| Push 状态 | 首次推送成功，`main` 已跟踪 `origin/main`。推送后通过 `git ls-remote` 确认远程 SHA 与首次提交一致，工作区干净。 |
| 当前开发状态 | 步骤 0 初始化完成，业务功能为计划实现。 |
| 下一阶段 | 等待阶段一指令。计划梳理需求与授权规则，绘制 E-R 模型并推导关系模式。 |

以后每次推送后，在项目目录用 `git rev-parse HEAD` 和 `git ls-remote origin refs/heads/main` 核对提交 SHA，再用 `git status --short` 检查工作区。

## 阶段一 · 需求分析与数据库概念结构设计

| 任务 | 内容与检查 | 对应知识点 | 提交信息 | Commit SHA 与 Push |
| --- | --- | --- | --- | --- |
| 1 | 完成需求分析，核对四种角色、三个授权状态、各模块要求和 1,317 条模拟数据目标。 | 数据库系统、数据库需求分析、事务 | `docs(design): complete system requirements analysis` | `35578bb084011af2549c9086d18d8c08d36c07ca`，已推送并核对远程 SHA。 |
| 2 | 完成实体分析与数据字典，核对 13 张表、77 个字段、两组联合主码、16 个单列外码及一个联合外码。 | 实体与联系、主键和外键、实体与参照完整性 | `docs(database): define entities and data dictionary` | `c0240e32b4e4177e3f479a3401ccc41a55c34389`，网络错误重试后推送成功，已核对远程 SHA。 |
| 3 | 完成 E-R 图和关系模式。字段、键及 17 条联系的结构检查通过，两个多对多联系均经关联表实现。 | 概念结构设计、E-R 模型、关系模式、函数依赖 | `docs(design): complete ER model and relational schema` | `6cbbebc4381d9cbb25dc48b3bf308999643b4477`，网络错误重试后推送成功，已核对远程 SHA。 |

阶段一设计验收通过。每次设计提交均检查文件清单、差异空白和常见敏感信息。当前环境未找到 Mermaid CLI，交付 `erd.mmd` 源文件。等待阶段二指令，届时按实际候选码完成 1NF、2NF、3NF 的严格分析。

## 【对应《数据库系统概论》知识点】

数据库系统、数据库需求分析、数据模型、关系模型、E-R 模型、实体与联系、数据库概念结构设计、关系模式、主键和外键、函数依赖及完整性约束。章节以实际教材版本为准。
