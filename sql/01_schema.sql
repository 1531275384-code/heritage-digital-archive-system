-- SQLite 3.37+。连接必须在事务前开启外键和递归触发器。
-- 基础表仅定义结构与行内约束。UTC 日期使用规范文本，校验时比较 SQLite 归一化结果。

CREATE TABLE region (
    region_id INTEGER NOT NULL PRIMARY KEY AUTOINCREMENT CHECK (region_id > 0),
    region_code TEXT NOT NULL UNIQUE CHECK (
        region_code GLOB 'RGN-[0-9][0-9][0-9][0-9][0-9][0-9]' AND instr(region_code, char(0)) = 0
    ),
    region_name TEXT NOT NULL CHECK (length(trim(region_name)) > 0),
    region_level TEXT NOT NULL CHECK (region_level IN ('province', 'city', 'county')),
    parent_id INTEGER,
    CHECK (
        (region_level = 'province' AND parent_id IS NULL)
        OR (region_level IN ('city', 'county') AND parent_id IS NOT NULL AND parent_id <> region_id)
    ),
    FOREIGN KEY (parent_id) REFERENCES region (region_id)
        ON UPDATE RESTRICT ON DELETE RESTRICT
) STRICT;

CREATE TABLE ich_project (
    project_id INTEGER NOT NULL PRIMARY KEY AUTOINCREMENT CHECK (project_id > 0),
    project_code TEXT NOT NULL UNIQUE CHECK (
        project_code GLOB 'PRJ-[0-9][0-9][0-9][0-9][0-9][0-9]' AND instr(project_code, char(0)) = 0
    ),
    project_name TEXT NOT NULL CHECK (length(trim(project_name)) > 0),
    region_id INTEGER NOT NULL,
    category TEXT NOT NULL CHECK (length(trim(category)) > 0),
    level TEXT NOT NULL CHECK (level IN ('国家级', '省级', '市级', '县级')),
    description TEXT CHECK (description IS NULL OR length(trim(description)) > 0),
    FOREIGN KEY (region_id) REFERENCES region (region_id)
        ON UPDATE RESTRICT ON DELETE RESTRICT
) STRICT;

CREATE TABLE inheritor (
    inheritor_id INTEGER NOT NULL PRIMARY KEY AUTOINCREMENT CHECK (inheritor_id > 0),
    inheritor_code TEXT NOT NULL UNIQUE CHECK (
        inheritor_code GLOB 'IHR-[0-9][0-9][0-9][0-9][0-9][0-9]' AND instr(inheritor_code, char(0)) = 0
    ),
    full_name TEXT NOT NULL CHECK (length(trim(full_name)) > 0),
    biography TEXT CHECK (biography IS NULL OR length(trim(biography)) > 0)
) STRICT;

CREATE TABLE project_inheritor (
    project_id INTEGER NOT NULL,
    inheritor_id INTEGER NOT NULL,
    participation_role TEXT NOT NULL CHECK (length(trim(participation_role)) > 0),
    PRIMARY KEY (project_id, inheritor_id),
    FOREIGN KEY (project_id) REFERENCES ich_project (project_id)
        ON UPDATE RESTRICT ON DELETE CASCADE,
    FOREIGN KEY (inheritor_id) REFERENCES inheritor (inheritor_id)
        ON UPDATE RESTRICT ON DELETE CASCADE
) STRICT, WITHOUT ROWID;

CREATE TABLE technique (
    technique_id INTEGER NOT NULL PRIMARY KEY AUTOINCREMENT CHECK (technique_id > 0),
    technique_code TEXT NOT NULL UNIQUE CHECK (
        technique_code GLOB 'TEC-[0-9][0-9][0-9][0-9][0-9][0-9]' AND instr(technique_code, char(0)) = 0
    ),
    project_id INTEGER NOT NULL,
    technique_name TEXT NOT NULL CHECK (length(trim(technique_name)) > 0),
    description TEXT CHECK (description IS NULL OR length(trim(description)) > 0),
    FOREIGN KEY (project_id) REFERENCES ich_project (project_id)
        ON UPDATE RESTRICT ON DELETE RESTRICT
) STRICT;

CREATE TABLE digital_work (
    work_id INTEGER NOT NULL PRIMARY KEY AUTOINCREMENT CHECK (work_id > 0),
    work_code TEXT NOT NULL UNIQUE CHECK (
        work_code GLOB 'WRK-[0-9][0-9][0-9][0-9][0-9][0-9]' AND instr(work_code, char(0)) = 0
    ),
    project_id INTEGER NOT NULL,
    creator_id INTEGER NOT NULL,
    title TEXT NOT NULL CHECK (length(trim(title)) > 0),
    media_type TEXT NOT NULL CHECK (media_type IN ('image', 'audio', 'video', 'document')),
    summary TEXT NOT NULL CHECK (length(trim(summary)) > 0),
    storage_path TEXT NOT NULL CHECK (length(trim(storage_path)) > 0),
    archive_status TEXT NOT NULL DEFAULT 'draft'
        CHECK (archive_status IN ('draft', 'published', 'archived')),
    uploaded_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP CHECK (
        datetime(uploaded_at, '+0 seconds') IS uploaded_at
        AND substr(uploaded_at, 1, 4) <> '0000'
    ),
    FOREIGN KEY (project_id) REFERENCES ich_project (project_id)
        ON UPDATE RESTRICT ON DELETE RESTRICT,
    FOREIGN KEY (creator_id) REFERENCES inheritor (inheritor_id)
        ON UPDATE RESTRICT ON DELETE RESTRICT,
    -- 同时存在的项目和创作者仍须构成真实的参与关系。
    FOREIGN KEY (project_id, creator_id) REFERENCES project_inheritor (project_id, inheritor_id)
        ON UPDATE RESTRICT ON DELETE RESTRICT
) STRICT;

CREATE TABLE event (
    event_id INTEGER NOT NULL PRIMARY KEY AUTOINCREMENT CHECK (event_id > 0),
    event_code TEXT NOT NULL UNIQUE CHECK (
        event_code GLOB 'EVT-[0-9][0-9][0-9][0-9][0-9][0-9]' AND instr(event_code, char(0)) = 0
    ),
    event_name TEXT NOT NULL CHECK (length(trim(event_name)) > 0),
    event_type TEXT NOT NULL
        CHECK (event_type IN ('workshop', 'exhibition', 'performance', 'lecture', 'other')),
    venue TEXT NOT NULL CHECK (length(trim(venue)) > 0),
    starts_at TEXT NOT NULL CHECK (
        datetime(starts_at, '+0 seconds') IS starts_at
        AND substr(starts_at, 1, 4) <> '0000'
    ),
    ends_at TEXT NOT NULL CHECK (
        datetime(ends_at, '+0 seconds') IS ends_at
        AND substr(ends_at, 1, 4) <> '0000'
        AND ends_at >= starts_at
    ),
    description TEXT CHECK (description IS NULL OR length(trim(description)) > 0)
) STRICT;

CREATE TABLE event_project (
    event_id INTEGER NOT NULL,
    project_id INTEGER NOT NULL,
    PRIMARY KEY (event_id, project_id),
    FOREIGN KEY (event_id) REFERENCES event (event_id)
        ON UPDATE RESTRICT ON DELETE CASCADE,
    FOREIGN KEY (project_id) REFERENCES ich_project (project_id)
        ON UPDATE RESTRICT ON DELETE CASCADE
) STRICT, WITHOUT ROWID;

CREATE TABLE system_user (
    user_id INTEGER NOT NULL PRIMARY KEY AUTOINCREMENT CHECK (user_id > 0),
    username TEXT NOT NULL UNIQUE CHECK (
        length(username) BETWEEN 3 AND 32
        AND username NOT GLOB '*[^a-z0-9_]*'
        AND instr(username, char(0)) = 0
    ),
    password_hash TEXT NOT NULL CHECK (length(trim(password_hash)) > 0),
    role TEXT NOT NULL CHECK (role IN ('admin', 'inheritor', 'expert', 'user')),
    inheritor_id INTEGER UNIQUE,
    is_active INTEGER NOT NULL DEFAULT 1 CHECK (is_active IN (0, 1)),
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP CHECK (
        datetime(created_at, '+0 seconds') IS created_at
        AND substr(created_at, 1, 4) <> '0000'
    ),
    CHECK (
        (role = 'inheritor' AND inheritor_id IS NOT NULL)
        OR (role <> 'inheritor' AND inheritor_id IS NULL)
    ),
    FOREIGN KEY (inheritor_id) REFERENCES inheritor (inheritor_id)
        ON UPDATE RESTRICT ON DELETE RESTRICT
) STRICT;

CREATE TABLE authorization_application (
    application_id INTEGER NOT NULL PRIMARY KEY AUTOINCREMENT CHECK (application_id > 0),
    application_no TEXT NOT NULL UNIQUE CHECK (
        application_no GLOB 'APP-[0-9][0-9][0-9][0-9][0-9][0-9]' AND instr(application_no, char(0)) = 0
    ),
    applicant_id INTEGER NOT NULL,
    work_id INTEGER NOT NULL,
    purpose TEXT NOT NULL CHECK (length(trim(purpose)) > 0),
    usage_scope TEXT NOT NULL CHECK (length(trim(usage_scope)) > 0),
    requested_start_on TEXT NOT NULL CHECK (
        date(requested_start_on, '+0 days') IS requested_start_on
        AND substr(requested_start_on, 1, 4) <> '0000'
        AND requested_start_on >= substr(submitted_at, 1, 10)
    ),
    requested_end_on TEXT NOT NULL CHECK (
        date(requested_end_on, '+0 days') IS requested_end_on
        AND substr(requested_end_on, 1, 4) <> '0000'
        AND requested_end_on >= requested_start_on
    ),
    submitted_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP CHECK (
        datetime(submitted_at, '+0 seconds') IS submitted_at
        AND substr(submitted_at, 1, 4) <> '0000'
    ),
    withdrawn_at TEXT CHECK (
        withdrawn_at IS NULL OR (
            datetime(withdrawn_at, '+0 seconds') IS withdrawn_at
            AND substr(withdrawn_at, 1, 4) <> '0000'
            AND withdrawn_at >= submitted_at
        )
    ),
    FOREIGN KEY (applicant_id) REFERENCES system_user (user_id)
        ON UPDATE RESTRICT ON DELETE RESTRICT,
    FOREIGN KEY (work_id) REFERENCES digital_work (work_id)
        ON UPDATE RESTRICT ON DELETE RESTRICT
) STRICT;

CREATE TABLE review_record (
    application_id INTEGER NOT NULL PRIMARY KEY,
    reviewer_id INTEGER NOT NULL,
    decision TEXT NOT NULL CHECK (decision IN ('approved', 'rejected')),
    review_note TEXT NOT NULL CHECK (length(trim(review_note)) > 0),
    reviewed_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP CHECK (
        datetime(reviewed_at, '+0 seconds') IS reviewed_at
        AND substr(reviewed_at, 1, 4) <> '0000'
    ),
    -- 通过时才要求许可存在。延迟到 COMMIT，允许先写审核再写许可。
    required_license_application_id INTEGER GENERATED ALWAYS AS (
        CASE WHEN decision = 'approved' THEN application_id END
    ) VIRTUAL,
    FOREIGN KEY (application_id) REFERENCES authorization_application (application_id)
        ON UPDATE RESTRICT ON DELETE RESTRICT,
    FOREIGN KEY (reviewer_id) REFERENCES system_user (user_id)
        ON UPDATE RESTRICT ON DELETE RESTRICT,
    FOREIGN KEY (required_license_application_id) REFERENCES license_record (application_id)
        ON UPDATE NO ACTION ON DELETE NO ACTION DEFERRABLE INITIALLY DEFERRED
) STRICT, WITHOUT ROWID;

CREATE TABLE license_record (
    license_id INTEGER NOT NULL PRIMARY KEY AUTOINCREMENT CHECK (license_id > 0),
    application_id INTEGER NOT NULL UNIQUE,
    license_no TEXT NOT NULL UNIQUE CHECK (
        license_no GLOB 'LIC-[0-9][0-9][0-9][0-9][0-9][0-9]' AND instr(license_no, char(0)) = 0
    ),
    valid_from TEXT NOT NULL CHECK (
        date(valid_from, '+0 days') IS valid_from
        AND substr(valid_from, 1, 4) <> '0000'
        AND valid_from >= substr(issued_at, 1, 10)
    ),
    valid_until TEXT NOT NULL CHECK (
        date(valid_until, '+0 days') IS valid_until
        AND substr(valid_until, 1, 4) <> '0000'
        AND valid_until >= valid_from
    ),
    issued_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP CHECK (
        datetime(issued_at, '+0 seconds') IS issued_at
        AND substr(issued_at, 1, 4) <> '0000'
    ),
    FOREIGN KEY (application_id) REFERENCES authorization_application (application_id)
        ON UPDATE RESTRICT ON DELETE RESTRICT
) STRICT;

CREATE TABLE operation_log (
    log_id INTEGER NOT NULL PRIMARY KEY AUTOINCREMENT CHECK (log_id > 0),
    actor_id INTEGER,
    action TEXT NOT NULL CHECK (length(trim(action)) > 0),
    target_type TEXT CHECK (target_type IN (
        'region', 'ich_project', 'inheritor', 'project_inheritor', 'technique', 'digital_work',
        'event', 'event_project', 'system_user', 'authorization_application', 'review_record', 'license_record'
    )),
    target_key TEXT CHECK (target_key IS NULL OR length(trim(target_key)) > 0),
    detail TEXT CHECK (detail IS NULL OR length(trim(detail)) > 0),
    occurred_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP CHECK (
        datetime(occurred_at, '+0 seconds') IS occurred_at
        AND substr(occurred_at, 1, 4) <> '0000'
    ),
    CHECK ((target_type IS NULL) = (target_key IS NULL)),
    FOREIGN KEY (actor_id) REFERENCES system_user (user_id)
        ON UPDATE RESTRICT ON DELETE RESTRICT
) STRICT;
