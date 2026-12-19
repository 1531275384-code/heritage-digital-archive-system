"""为课程设计生成明确标注为模拟的非遗档案。"""

import argparse
from contextlib import closing
from dataclasses import dataclass, field
from datetime import datetime, timedelta, timezone
from pathlib import Path
import random
import secrets
import sqlite3
import sys
from tempfile import NamedTemporaryFile


if not __package__:
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from db import DEFAULT_DB_PATH, PROJECT_ROOT, connect_db, write_transaction
from scripts.init_db import EXTENSIONS, RUNTIME_OBJECTS, initialize
from scripts.seed_validation import (
    DEMO_ROLES, MARKER_ACTION, SEED, TARGET_COUNTS, TARGET_STATES, SCALE_FACTORS, expected_counts, DataReport,
    dataset_digest, row_counts, verify_data, write_report,
)


DEFAULT_REPORT = PROJECT_ROOT / "docs" / "seed_data_report.md"
SIMULATION_START = datetime(2026, 1, 5, 9, tzinfo=timezone.utc)
CATEGORY_THEMES = {
    "传统技艺": ("云箔编结", "灯笺拓印", "竹络细编"),
    "传统美术": ("砂纹彩绘", "云剪纸刻", "星泥彩塑"),
    "传统音乐": ("石铃慢调", "竹风小曲", "丝弦散章"),
    "传统舞蹈": ("栖霞踏步", "禾灯回旋", "云幕行舞"),
    "传统戏剧": ("篆影折戏", "纸幕偶戏", "星窗灯戏"),
    "曲艺": ("花间唱叙", "水纹鼓书", "山窗说唱"),
    "民俗": ("合灯迎秋", "辑穗礼俗", "风筝会俗"),
}
PROJECT_LEVELS = ("国家级", "省级", "市级", "县级")
REGION_NAMES = (
    ("岚纹", (("竹澄", "玉芽"), ("檐舟", "折溪"))),
    ("禾灯", (("绢泊", "灯穗"), ("琴禾", "棠陌"))),
    ("星汀", (("砂翎", "纹舟"), ("苇晴", "云盏"))),
)
PROJECT_MOTIFS = ("晴溪", "纸云", "榆舟", "素灯", "藤雨", "篆花", "星湾", "绢岸")
INHERITOR_ALIASES = ("禾绢", "柳笺", "岑灯", "竹汐", "桐弦", "叶翎", "黎穗", "陶篆")


@dataclass(frozen=True)
class DemoProject:
    project_id: int
    name: str
    category: str
    theme: str


@dataclass(frozen=True)
class Catalog:
    projects: tuple[DemoProject, ...]
    creators_by_project: dict[int, tuple[int, ...]]


def code(prefix: str, number: int) -> str:
    """按数据字典生成有固定前缀和六位数字的模拟编号。"""
    return f"{prefix}-{number:06d}"


def generate_regions(connection: sqlite3.Connection) -> list[int]:
    rows = []
    for province, cities in REGION_NAMES:
        province_id = len(rows) + 1
        rows.append((province_id, code("RGN", province_id), f"【模拟】{province}省", "province", None))
        for city, county in cities:
            city_id = len(rows) + 1
            rows.append((city_id, code("RGN", city_id), f"【模拟】{city}市", "city", province_id))
            county_id = len(rows) + 1
            rows.append((county_id, code("RGN", county_id), f"【模拟】{county}县", "county", city_id))
    # executemany 按给定顺序插入，因此每个上级节点都先于下级节点存在。
    connection.executemany(
        "INSERT INTO region(region_id, region_code, region_name, region_level, parent_id) VALUES (?, ?, ?, ?, ?)",
        rows,
    )
    return [row[0] for row in rows]


def generate_catalog(connection: sqlite3.Connection, factor=1) -> Catalog:
    """每 50 个项目分配 100 名虚构传承人与 150 条参与关系。"""
    random.seed(SEED)
    region_ids = generate_regions(connection)
    random.shuffle(region_ids)
    categories = tuple(CATEGORY_THEMES)
    project_rows = []
    projects = []
    for pid in range(1, 50 * factor + 1):
        category = categories[(pid - 1) % len(categories)]
        theme = random.choice(CATEGORY_THEMES[category])
        name = f"【模拟】{random.choice(PROJECT_MOTIFS)}·{theme}（{pid:02d}）"
        project_rows.append((
            pid, code("PRJ", pid), name, region_ids[(pid - 1) % len(region_ids)], category,
            PROJECT_LEVELS[(pid - 1) % len(PROJECT_LEVELS)],
            f"课程虚构条目，用于记录{theme}的传习要点、演示资料及相关活动。",
        ))
        projects.append(DemoProject(pid, name, category, theme))
    connection.executemany(
        """INSERT INTO ich_project(project_id, project_code, project_name, region_id, category, level, description)
           VALUES (?, ?, ?, ?, ?, ?, ?)""",
        project_rows,
    )

    inheritor_ids = list(range(1, 100 * factor + 1))
    connection.executemany(
        """INSERT INTO inheritor(inheritor_id, inheritor_code, full_name, biography, inheritor_level, organization)
           VALUES (?, ?, ?, ?, ?, ?)""",
        [(i, code("IHR", i), f"【虚构】{random.choice(INHERITOR_ALIASES)}传习员{i:03d}",
          "课程模拟传承人，参与非遗档案示范、资料整理或传习记录。",
          PROJECT_LEVELS[(i - 1) % len(PROJECT_LEVELS)],
          f"【模拟】{REGION_NAMES[(i - 1) % len(REGION_NAMES)][0]}传习工坊") for i in inheritor_ids],
    )

    participants = inheritor_ids.copy()
    random.shuffle(participants)
    assignments = {}
    memberships = []
    for index, project in enumerate(projects):
        first, second = participants[index * 2:index * 2 + 2]
        if factor == 1:
            collaborator = random.choice([i for i in inheritor_ids if i not in (first, second)])
        else:
            collaborator = random.choice(inheritor_ids)
            while collaborator in (first, second):
                collaborator = random.choice(inheritor_ids)
        assignments[project.project_id] = (first, second, collaborator)
        for person, role in zip(assignments[project.project_id], ("主讲传习", "示范协作", "档案整理"), strict=True):
            memberships.append((project.project_id, person, role))
    connection.executemany(
        "INSERT INTO project_inheritor(project_id, inheritor_id, participation_role) VALUES (?, ?, ?)",
        memberships,
    )
    return Catalog(tuple(projects), assignments)


def timestamp(value: datetime) -> str:
    """与 SQLite 字典约定一致，输出无时区后缀的 UTC 时间。"""
    return value.strftime("%Y-%m-%d %H:%M:%S")


def generate_resources(connection: sqlite3.Connection, catalog: Catalog) -> None:
    """按项目生成技艺和作品，再写入活动及其关联项目。"""
    techniques = []
    works = []
    to_publish = []
    to_archive = []
    media = (
        ("image", "png", "档案照片"),
        ("audio", "ogg", "口述讲解"),
        ("video", "mp4", "示范短片"),
        ("document", "pdf", "图文记录"),
    )
    technique_steps = (
        ("辨认与准备", "记录教学用材料和准备条件"),
        ("过程示范", "记录示范步骤及适合初学者观察的细节"),
        ("整理归档", "将作品、口述和传习笔记编入课程档案"),
    )

    for project in catalog.projects:
        for label, detail in technique_steps:
            tid = len(techniques) + 1
            techniques.append((
                tid, code("TEC", tid), project.project_id, f"【模拟】{project.theme}·{label}",
                f"{project.category}演示项目。{detail}，内容仅作数据库课程示例。",
                "课程示例用样品、记录纸及归档标签", f"整理演示资料、执行{label}、登记本阶段成果。",
            ))

        creators = catalog.creators_by_project[project.project_id]
        for offset, (kind, extension, label) in enumerate(media):
            wid = len(works) + 1
            uploaded = SIMULATION_START + timedelta(days=(wid - 1) % 48, hours=offset)
            works.append((
                wid, code("WRK", wid), project.project_id, creators[offset % len(creators)],
                f"【模拟】{project.theme}·{label}（{wid:03d}）", kind,
                f"{project.name}的{label}示例。媒体路径为虚构档案定位符。",
                f"demo/media/{kind}/{code('WRK', wid)}.{extension}", timestamp(uploaded),
                (uploaded.date() - timedelta(days=7)).isoformat(),
            ))
            if offset < 3:
                to_publish.append((wid,))
            if offset == 2 and project.project_id % 5 == 0:
                to_archive.append((wid,))

    connection.executemany(
        """INSERT INTO technique(technique_id, technique_code, project_id, technique_name, description, materials, process_steps)
           VALUES (?, ?, ?, ?, ?, ?, ?)""",
        techniques,
    )
    connection.executemany(
        """INSERT INTO digital_work(work_id, work_code, project_id, creator_id, title, media_type,
                                    summary, storage_path, uploaded_at, created_on)
           VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
        works,
    )
    # 作品插入时必须是草稿。后续发布和归档依次经过现有状态触发器。
    connection.executemany("UPDATE digital_work SET archive_status = 'published' WHERE work_id = ?", to_publish)
    connection.executemany("UPDATE digital_work SET archive_status = 'archived' WHERE work_id = ?", to_archive)

    project_order = list(catalog.projects)
    random.shuffle(project_order)
    event_rows = []
    event_links = []
    event_types = (
        ("workshop", "传习体验"),
        ("exhibition", "数字档案展示"),
        ("performance", "主题展演"),
        ("lecture", "口述分享"),
        ("other", "课程交流"),
    )
    for offset in range(len(project_order) * 4 // 5):
        eid = offset + 1
        lead = project_order[offset]
        partner = project_order[(offset + 40) % len(project_order)]
        kind, label = event_types[offset % len(event_types)]
        starts = SIMULATION_START + timedelta(days=60 + (offset % 40) * 5, hours=random.choice((0, 1, 4)))
        ends = starts + timedelta(minutes=random.choice((60, 90, 120, 150)))
        event_rows.append((
            eid, code("EVT", eid), f"【模拟】{lead.theme}·{label}（{eid:02d}）",
            kind, f"【模拟场地】档案教室{1 + offset % 4}",
            timestamp(starts), timestamp(ends), f"联合展示{lead.theme}与{partner.theme}的模拟档案。",
        ))
        event_links.extend(((eid, lead.project_id), (eid, partner.project_id)))

    connection.executemany(
        """INSERT INTO event(event_id, event_code, event_name, event_type, venue, starts_at, ends_at, description)
           VALUES (?, ?, ?, ?, ?, ?, ?, ?)""",
        event_rows,
    )
    connection.executemany("INSERT INTO event_project(event_id, project_id) VALUES (?, ?)", event_links)


MARKER_TIME = timestamp(SIMULATION_START + timedelta(days=360))
APPLICATION_NOTES = (
    ("课堂教学", "校内课堂中限次展示，注明非遗档案课程来源"),
    ("展览导览", "模拟展厅内循环展示，排除线上公开发布"),
    ("研究摘要", "仅供课程研究和非营利汇报中的节选"),
    ("传习训练", "在指定的学生传习小组内使用"),
    ("社团交流", "仅限校内交流活动的现场播放"),
)


@dataclass(frozen=True)
class DemoAccount:
    username: str
    secret: str = field(repr=False)


@dataclass(frozen=True)
class SeedResult:
    credentials_file: Path
    report: DataReport


def generate_users(connection: sqlite3.Connection) -> list[DemoAccount]:
    """为课程账号创建独立随机口令，数据库只接收带盐 scrypt 哈希。"""
    from werkzeug.security import generate_password_hash

    profiles = iter(random.sample(
        [row[0] for row in connection.execute("SELECT inheritor_id FROM inheritor ORDER BY inheritor_id")],
        DEMO_ROLES["inheritor"],
    ))
    rows = []
    credentials = []
    created_at = timestamp(SIMULATION_START - timedelta(days=30))
    for role, number in DEMO_ROLES.items():
        for index in range(1, number + 1):
            username = f"demo_{role}{index:02d}"
            secret = secrets.token_urlsafe(18)
            credentials.append(DemoAccount(username, secret))
            rows.append((
                len(rows) + 1, username, generate_password_hash(secret, method="scrypt"),
                role, next(profiles) if role == "inheritor" else None, created_at,
            ))
    connection.executemany(
        """INSERT INTO system_user(user_id, username, password_hash, role, inheritor_id, created_at)
           VALUES (?, ?, ?, ?, ?, ?)""",
        rows,
    )
    return credentials


def generate_authorizations(connection: sqlite3.Connection, factor=1) -> None:
    """先插入所有申请，然后写审核和许可。同一事务保证通过记录有许可。"""
    def users_with_role(role: str) -> list[int]:
        return [row[0] for row in connection.execute(
            "SELECT user_id FROM system_user WHERE role = ? AND is_active = 1 ORDER BY user_id", (role,),
        )]

    applicants = users_with_role("user")
    experts = users_with_role("expert")
    eligible = [row[0] for row in connection.execute(
        "SELECT work_id FROM digital_work WHERE archive_status = 'published' ORDER BY work_id"
    )]
    sampled_works = random.sample(eligible, 75 * factor)
    work_ids = sampled_works + random.choices(sampled_works, k=25 * factor)
    states = [state for state, n in TARGET_STATES.items() for _ in range(n * factor)]
    random.shuffle(states)

    applications = []
    reviews = []
    licenses = []
    for idx, (work_id, state) in enumerate(zip(work_ids, states, strict=True)):
        aid = idx + 1
        submitted = SIMULATION_START + timedelta(days=60 + idx % 100, hours=random.randrange(7))
        start = submitted.date() + timedelta(days=random.randint(4, 21))
        end = start + timedelta(days=random.choice((20, 35, 60, 90, 180, 300)))
        purpose, scope = random.choice(APPLICATION_NOTES)
        applications.append((
            aid, code("APP", aid), applicants[idx % len(applicants)], work_id,
            purpose, scope, start.isoformat(), end.isoformat(), timestamp(submitted),
        ))
        if state == "pending":
            continue

        reviewed = submitted + timedelta(hours=random.randint(6, 54))
        note = ("模拟通过：用途与课程演示范围相符。" if state == "approved" else
                random.choice(("模拟驳回：使用范围过宽。", "模拟驳回：展示对象需进一步明确。")))
        reviews.append((aid, experts[len(reviews) % len(experts)], state, note, timestamp(reviewed)))
        if state == "approved":
            lid = len(licenses) + 1
            valid_from = start + timedelta(days=random.randint(0, 3))
            valid_until = end - timedelta(days=random.randint(0, 7))
            licenses.append((
                lid, aid, code("LIC", lid), valid_from.isoformat(), valid_until.isoformat(),
                timestamp(reviewed + timedelta(minutes=15)),
            ))

    connection.executemany(
        """INSERT INTO authorization_application(
               application_id, application_no, applicant_id, work_id, purpose, usage_scope,
               requested_start_on, requested_end_on, submitted_at
           ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)""",
        applications,
    )
    connection.executemany(
        """INSERT INTO review_record(application_id, reviewer_id, decision, review_note, reviewed_at)
           VALUES (?, ?, ?, ?, ?)""",
        reviews,
    )
    connection.executemany(
        """INSERT INTO license_record(license_id, application_id, license_no, valid_from, valid_until, issued_at)
           VALUES (?, ?, ?, ?, ?, ?)""",
        licenses,
    )


def generate_audit_log(connection: sqlite3.Connection, factor=1) -> None:
    """每 100 份申请产生 220 条触发器日志，另保留 79 条档案操作。"""
    if connection.execute("SELECT count(*) FROM operation_log").fetchone()[0] != 220 * factor:
        raise RuntimeError(f"授权触发器应已生成 {220 * factor} 条日志，请检查数据库版本。")
    admin_id = connection.execute(
        "SELECT user_id FROM system_user WHERE role = 'admin' ORDER BY user_id LIMIT 1"
    ).fetchone()[0]

    before_upload = timestamp(SIMULATION_START - timedelta(days=1))
    scheduled = timestamp(SIMULATION_START + timedelta(days=30))
    # 查询从已插入的对象取标识，复合键沿用数据字典的冒号编码。
    sources = (
        ("project.register", "ich_project", "SELECT project_id, ? FROM ich_project ORDER BY project_id LIMIT 15", (before_upload,)),
        ("work.publish", "digital_work", """SELECT work_id, datetime(uploaded_at, '+1 hour')
            FROM digital_work WHERE archive_status IN ('published', 'archived') ORDER BY work_id LIMIT 20""", ()),
        ("technique.record", "technique", "SELECT technique_id, ? FROM technique ORDER BY technique_id LIMIT 10", (before_upload,)),
        ("event.schedule", "event", "SELECT event_id, datetime(starts_at, '-14 days') FROM event ORDER BY event_id LIMIT 10", ()),
        ("event.link_project", "event_project", """SELECT event_id || ':' || project_id, ?
            FROM event_project ORDER BY event_id, project_id LIMIT 10""", (scheduled,)),
        ("project.link_inheritor", "project_inheritor", """SELECT project_id || ':' || inheritor_id, ?
            FROM project_inheritor ORDER BY project_id, inheritor_id LIMIT 10""", (before_upload,)),
        ("user.create", "system_user", "SELECT user_id, created_at FROM system_user ORDER BY user_id LIMIT 4", ()),
    )
    for action, target_type, query, parameters in sources:
        connection.executemany(
            "INSERT INTO operation_log(actor_id, action, target_type, target_key, occurred_at) VALUES (?, ?, ?, ?, ?)",
            [(admin_id, action, target_type, str(row[0]), row[1]) for row in connection.execute(query, parameters)],
        )


def clear_verified_demo(connection: sqlite3.Connection, existing: dict[str, int], factor=1) -> None:
    """只清理内容仍与模拟数据标记一致的数据库，不改写任何结构。"""
    markers = connection.execute(
        "SELECT actor_id, target_type, target_key, occurred_at, detail FROM operation_log WHERE action = ?",
        (MARKER_ACTION,),
    ).fetchall()
    if existing != expected_counts(factor) or len(markers) != 1:
        raise RuntimeError("无法确认只含本程序生成的模拟数据。已取消重置，请改用空数据库。")
    marker = markers[0]
    same_content = marker[4] == dataset_digest(connection, include_hashes=True)
    if not same_content and not connection.execute(
        """SELECT 1 FROM inheritor WHERE organization IS NOT NULL
           UNION ALL SELECT 1 FROM technique WHERE materials IS NOT NULL OR process_steps IS NOT NULL
           UNION ALL SELECT 1 FROM digital_work WHERE created_on IS NOT NULL LIMIT 1"""
    ).fetchone():
        # 仅当新档案字段都未编辑时，才允许识别旧版本生成的模拟库。
        same_content = marker[4] == dataset_digest(connection, include_hashes=True, archive_legacy=True)
        if not same_content and not connection.execute(
            "SELECT 1 FROM inheritor WHERE inheritor_level <> '未定级' LIMIT 1"
        ).fetchone():
            same_content = marker[4] == dataset_digest(
                connection, include_hashes=True, legacy=True, archive_legacy=True,
            )
    if tuple(marker[:4]) != (None, None, None, MARKER_TIME) or not same_content:
        raise RuntimeError("模拟库内容已修改或包含其他数据。已取消重置，请改用空数据库。")

    # 日志、审核等生产触发器会拒绝删除。仅在此专用连接清理时暂停，
    # SQLite 外键仍生效，表结构和触发器定义均保留。
    trigger_option = getattr(sqlite3, "SQLITE_DBCONFIG_ENABLE_TRIGGER", None)
    if trigger_option is None or not hasattr(connection, "setconfig"):
        raise RuntimeError("安全重置模拟库需要 Python 3.12 或更新版本。")
    original_setting = connection.getconfig(trigger_option)
    connection.setconfig(trigger_option, False)
    try:
        for table in (
            "operation_log", "review_record", "license_record", "authorization_application",
            "system_user", "event_project", "event", "digital_work", "technique",
            "project_inheritor", "inheritor", "ich_project",
        ):
            connection.execute(f"DELETE FROM {table}")
        # 地区的自引用采用 RESTRICT。先删县，再删市和省。
        connection.executemany("DELETE FROM region WHERE region_level = ?", (("county",), ("city",), ("province",)))
    finally:
        connection.setconfig(trigger_option, original_setting)


def save_credentials(database: Path, accounts: list[DemoAccount]) -> Path:
    """每次生成单独的 Git 忽略文件，保留旧文件直到新事务提交。"""
    destination = None
    try:
        with NamedTemporaryFile(
            mode="w", encoding="utf-8", newline="\n", delete=False,
            dir=database.parent, prefix=f".env.demo-{database.stem}-", suffix=".local",
        ) as output:
            destination = Path(output.name)
            output.write("# 仅限本机非遗课程演示。以下值是各用户名对应的登录口令。\n")
            for account in accounts:
                output.write(f"{account.username.upper()}={account.secret}\n")
    except BaseException:
        if destination is not None:
            destination.unlink(missing_ok=True)
        raise
    return destination


def seed_database(database: Path, *, reset: bool = False, size='small') -> SeedResult:
    factor = SCALE_FACTORS[size]
    initialize(database)
    with closing(connect_db(database)) as connection:
        credentials = None
        try:
            with write_transaction(connection):
                tables = {row[0] for row in connection.execute(
                    "SELECT name FROM sqlite_schema WHERE type = 'table' AND name NOT GLOB 'sqlite_*'"
                )}
                if tables != set(TARGET_COUNTS) | set(EXTENSIONS['table']) | set(RUNTIME_OBJECTS['table']):
                    raise RuntimeError("目标库包含非预期数据表，请使用独立的课程演示库。")
                if any(connection.execute(f"SELECT 1 FROM {table} LIMIT 1").fetchone()
                       for table in EXTENSIONS["table"]):
                    raise RuntimeError("已有扩展业务记录，请使用独立实验库。")
                existing = row_counts(connection)
                if any(existing.values()):
                    if not reset:
                        raise RuntimeError("数据库已有数据。确认要替换完整模拟库时才使用 --reset。")
                    clear_verified_demo(connection, existing, factor)

                # 自动日志主码也参与指纹，空库与安全重置后的编号都从 1 开始。
                connection.executemany("DELETE FROM sqlite_sequence WHERE name = ?", ((t,) for t in TARGET_COUNTS))
                catalog = generate_catalog(connection, factor)
                generate_resources(connection, catalog)
                accounts = generate_users(connection)
                generate_authorizations(connection, factor)
                generate_audit_log(connection, factor)
                connection.execute(
                    "INSERT INTO operation_log(action, detail, occurred_at) VALUES (?, ?, ?)",
                    (MARKER_ACTION, dataset_digest(connection, include_hashes=True), MARKER_TIME),
                )
                report = verify_data(connection, factor)
                credentials = save_credentials(database, accounts)
        except BaseException:
            if credentials is not None:
                credentials.unlink(missing_ok=True)
            raise
    return SeedResult(credentials, report)


def verify_database(database: Path, size='small') -> DataReport:
    if not database.is_file():
        raise RuntimeError("未找到数据库，请先生成模拟数据。")
    with closing(connect_db(database)) as connection:
        connection.execute("PRAGMA query_only = ON")
        connection.execute("BEGIN")
        return verify_data(connection, SCALE_FACTORS[size])


def main() -> int:
    parser = argparse.ArgumentParser(description="生成非遗课程设计用的 SQLite 模拟数据。")
    parser.add_argument("--db", type=Path, default=DEFAULT_DB_PATH, help="SQLite 数据库文件")
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--reset", action="store_true", help="重置内容未被修改的完整模拟库")
    mode.add_argument("--verify-only", action="store_true", help="仅校验现有数据")
    parser.add_argument("--report", type=Path, help="可选的 Markdown 验收报告路径")
    parser.add_argument("--size", choices=SCALE_FACTORS, default="small", help="核心记录规模")
    args = parser.parse_args()
    database = args.db.expanduser().resolve()
    report_path = args.report.expanduser().resolve() if args.report else (
        DEFAULT_REPORT if database == DEFAULT_DB_PATH else None
    )
    if report_path is not None and (report_path == database or report_path.suffix.lower() != ".md"):
        parser.error("--report 必须指向独立的 .md 文件。")
    try:
        if args.verify_only:
            report = verify_database(database, args.size)
            print(f"模拟数据校验通过，共 {sum(report.counts.values())} 条。")
        else:
            result = seed_database(database, reset=args.reset, size=args.size)
            report = result.report
            print(f"模拟数据写入并校验完成，共 {sum(report.counts.values())} 条。")
            print(f"本机演示账号文件：{result.credentials_file}")
    except (OSError, RuntimeError, sqlite3.Error) as error:
        print(f"模拟数据操作失败：{error}", file=sys.stderr)
        return 1
    if report_path is not None:
        try:
            write_report(report_path, report)
        except OSError as error:
            print(f"数据库校验通过，报告写入失败：{error}。可用 --verify-only 重新生成报告。", file=sys.stderr)
            return 1
        print(f"验收报告：{report_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
