-- 传承人级别属于个人档案，允许和关联项目的名录级别不同。
ALTER TABLE inheritor ADD COLUMN inheritor_level TEXT NOT NULL DEFAULT '未定级'
    CHECK (inheritor_level IN ('未定级', '国家级', '省级', '市级', '县级'));
