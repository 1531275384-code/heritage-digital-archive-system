"""为课程设计生成明确标注为模拟的非遗档案。"""

from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
import random
import sqlite3


SEED = 2026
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


def generate_catalog(connection: sqlite3.Connection) -> Catalog:
    """生成地区、项目、100 名虚构传承人与 150 条参与关系。"""
    random.seed(2026)
    region_ids = generate_regions(connection)
    random.shuffle(region_ids)
    categories = tuple(CATEGORY_THEMES)
    project_rows = []
    projects = []
    for pid in range(1, 51):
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

    inheritor_ids = list(range(1, 101))
    connection.executemany(
        "INSERT INTO inheritor(inheritor_id, inheritor_code, full_name, biography) VALUES (?, ?, ?, ?)",
        [(i, code("IHR", i), f"【虚构】{random.choice(INHERITOR_ALIASES)}传习员{i:03d}",
          "课程模拟传承人，参与非遗档案示范、资料整理或传习记录。") for i in inheritor_ids],
    )

    participants = inheritor_ids.copy()
    random.shuffle(participants)
    assignments = {}
    memberships = []
    for index, project in enumerate(projects):
        first, second = participants[index * 2:index * 2 + 2]
        collaborator = random.choice([i for i in inheritor_ids if i not in (first, second)])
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
            ))
            if offset < 3:
                to_publish.append((wid,))
            if offset == 2 and project.project_id % 5 == 0:
                to_archive.append((wid,))

    connection.executemany(
        """INSERT INTO technique(technique_id, technique_code, project_id, technique_name, description)
           VALUES (?, ?, ?, ?, ?)""",
        techniques,
    )
    connection.executemany(
        """INSERT INTO digital_work(work_id, work_code, project_id, creator_id, title, media_type,
                                    summary, storage_path, uploaded_at)
           VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)""",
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
    for offset in range(40):
        eid = offset + 1
        lead = project_order[offset]
        partner = project_order[(offset + 40) % len(project_order)]
        kind, label = event_types[offset % len(event_types)]
        starts = SIMULATION_START + timedelta(days=60 + offset * 5, hours=random.choice((0, 1, 4)))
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
    connection.executemany("INSERT INTO event_project(event_id, project_id) VALUES (?, ?)", event_links);
