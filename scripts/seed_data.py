"""为课程设计生成明确标注为模拟的非遗档案。"""

from dataclasses import dataclass
import random
import sqlite3


SEED = 2026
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
