-- 数据交换按批次提交。失败批次仅保留诊断与来源文件名。
CREATE TABLE import_batch (
    batch_id INTEGER PRIMARY KEY,
    source_file TEXT NOT NULL CHECK(length(trim(source_file)) > 0),
    format TEXT NOT NULL CHECK(format IN ('csv','json')),
    imported_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    status TEXT NOT NULL CHECK(status IN ('accepted','rejected')),
    inserted_rows INTEGER NOT NULL CHECK(inserted_rows >= 0),
    quality_result TEXT NOT NULL,
    CHECK(status = 'accepted' OR inserted_rows = 0)
) STRICT;

CREATE TABLE project_source (
    source_id INTEGER PRIMARY KEY,
    project_id INTEGER NOT NULL REFERENCES ich_project(project_id) ON DELETE RESTRICT,
    batch_id INTEGER NOT NULL REFERENCES import_batch(batch_id) ON DELETE RESTRICT,
    source_type TEXT NOT NULL CHECK(source_type IN ('simulation','institution','publication')),
    provider TEXT NOT NULL CHECK(length(trim(provider)) > 0),
    external_id TEXT NOT NULL CHECK(length(trim(external_id)) > 0),
    collected_on TEXT NOT NULL CHECK(date(collected_on,'+0 days') IS collected_on AND length(collected_on)=10),
    UNIQUE(provider, external_id)
) STRICT;
CREATE INDEX idx_source_project ON project_source(project_id);
CREATE INDEX idx_source_batch ON project_source(batch_id);

CREATE UNIQUE INDEX idx_work_asset_type ON digital_work(work_id, media_type);

CREATE TABLE work_asset (
    asset_id INTEGER PRIMARY KEY,
    work_id INTEGER NOT NULL,
    version INTEGER NOT NULL CHECK(version >= 1),
    relative_path TEXT NOT NULL CHECK(length(relative_path)>0 AND relative_path NOT GLOB '/*'
        AND relative_path NOT GLOB '*[^a-zA-Z0-9_./-]*'
        AND instr('/'||relative_path||'/', '/../')=0 AND instr('/'||relative_path||'/', '/./')=0
        AND instr('/'||relative_path||'/', '//')=0),
    media_type TEXT NOT NULL CHECK(media_type IN ('image','audio','video','document')),
    byte_size INTEGER NOT NULL CHECK(byte_size BETWEEN 1 AND 16777216),
    sha256 TEXT NOT NULL CHECK(length(sha256)=64 AND sha256 NOT GLOB '*[^0-9a-f]*'),
    registered_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY(work_id, media_type) REFERENCES digital_work(work_id, media_type) ON DELETE RESTRICT,
    UNIQUE(work_id, version)
) STRICT;
CREATE INDEX idx_asset_digest ON work_asset(sha256);
