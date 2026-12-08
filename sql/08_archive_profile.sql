-- 已有档案可缺少新信息。新增字段支持真实查询与编辑。
ALTER TABLE inheritor ADD COLUMN organization TEXT CHECK (organization IS NULL OR length(trim(organization)) > 0);
ALTER TABLE technique ADD COLUMN materials TEXT CHECK (materials IS NULL OR length(trim(materials)) > 0);
ALTER TABLE technique ADD COLUMN process_steps TEXT CHECK (process_steps IS NULL OR length(trim(process_steps)) > 0);
ALTER TABLE digital_work ADD COLUMN created_on TEXT CHECK (
    created_on IS NULL OR (
        date(created_on, '+0 days') IS created_on AND substr(created_on, 1, 4) <> '0000'
        AND created_on <= substr(uploaded_at, 1, 10)
    )
);
