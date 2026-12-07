-- 常用查询。授权状态和许可有效性均由事实推导。
-- 视图提供数据查询接口，调用方仍需按身份过滤可见范围。

CREATE VIEW v_project_overview AS
SELECT p.project_id, p.project_code, p.project_name, p.category, p.level,
       r.region_id, r.region_code, r.region_name, r.region_level,
       p.description,
       (SELECT count(*) FROM project_inheritor pi WHERE pi.project_id = p.project_id) AS inheritor_count,
       (SELECT count(*) FROM technique t WHERE t.project_id = p.project_id) AS technique_count,
       (SELECT count(*) FROM digital_work w WHERE w.project_id = p.project_id) AS work_count,
       (SELECT count(*) FROM event_project ep WHERE ep.project_id = p.project_id) AS event_count
FROM ich_project p
JOIN region r ON r.region_id = p.region_id;

CREATE VIEW v_project_inheritors AS
SELECT p.project_id, p.project_code, p.project_name,
       i.inheritor_id, i.inheritor_code, i.full_name, pi.participation_role
FROM project_inheritor pi
JOIN ich_project p ON p.project_id = pi.project_id
JOIN inheritor i ON i.inheritor_id = pi.inheritor_id;

CREATE VIEW v_application_status AS
SELECT a.application_id, a.application_no, a.applicant_id, a.work_id,
       a.purpose, a.usage_scope, a.requested_start_on, a.requested_end_on,
       a.submitted_at, a.withdrawn_at, r.reviewer_id, r.review_note, r.reviewed_at,
       CASE
           WHEN a.withdrawn_at IS NOT NULL THEN 'withdrawn'
           WHEN r.application_id IS NULL THEN 'pending'
           ELSE r.decision
       END AS status
FROM authorization_application a
LEFT JOIN review_record r ON r.application_id = a.application_id;

CREATE VIEW v_work_authorization AS
SELECT w.work_id, w.work_code, w.title, w.project_id, w.creator_id, w.archive_status,
       a.application_id, a.application_no, a.applicant_id, a.status AS application_status,
       a.purpose, a.usage_scope, a.requested_start_on, a.requested_end_on,
       a.submitted_at, a.withdrawn_at, a.reviewer_id, a.review_note, a.reviewed_at,
       l.license_id, l.license_no, l.valid_from, l.valid_until, l.issued_at,
       CASE
           WHEN l.license_id IS NULL THEN NULL
           WHEN date('now') < l.valid_from THEN 'not_yet_valid'
           WHEN date('now') > l.valid_until THEN 'expired'
           ELSE 'active'
       END AS license_status
FROM digital_work w
LEFT JOIN v_application_status a ON a.work_id = w.work_id
LEFT JOIN license_record l ON l.application_id = a.application_id;

CREATE VIEW v_pending_reviews AS
SELECT a.application_id, a.application_no, a.applicant_id, a.work_id, w.title,
       a.purpose, a.usage_scope, a.requested_start_on, a.requested_end_on, a.submitted_at
FROM authorization_application a
JOIN digital_work w ON w.work_id = a.work_id
WHERE a.withdrawn_at IS NULL
  AND NOT EXISTS (SELECT 1 FROM review_record r WHERE r.application_id = a.application_id);

CREATE VIEW v_region_statistics AS
WITH RECURSIVE region_tree(ancestor_id, descendant_id) AS (
    SELECT region_id, region_id FROM region
    UNION ALL
    SELECT tree.ancestor_id, child.region_id
    FROM region_tree tree
    JOIN region child ON child.parent_id = tree.descendant_id
)
SELECT r.region_id, r.region_code, r.region_name, r.region_level, r.parent_id,
       count(CASE WHEN tree.descendant_id = r.region_id THEN p.project_id END) AS direct_project_count,
       count(p.project_id) AS subtree_project_count
FROM region r
JOIN region_tree tree ON tree.ancestor_id = r.region_id
LEFT JOIN ich_project p ON p.region_id = tree.descendant_id
GROUP BY r.region_id, r.region_code, r.region_name, r.region_level, r.parent_id;
