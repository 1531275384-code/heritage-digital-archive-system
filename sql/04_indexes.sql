-- 检索索引。主码和 UNIQUE 已提供的点查路径直接复用。
CREATE INDEX idx_project_category ON ich_project(category);
CREATE INDEX idx_project_level ON ich_project(level);
CREATE INDEX idx_work_project ON digital_work(project_id, creator_id);

-- 待审队列按提交时间扫描候选记录，最终审核由共享主码判定。
CREATE INDEX idx_application_status ON authorization_application(submitted_at)
    WHERE withdrawn_at IS NULL;
CREATE INDEX idx_application_work ON authorization_application(work_id);

-- application_id 点查已走审核主码。此索引用于按决定筛选及按申请标识排序。
CREATE INDEX idx_review_application ON review_record(decision, application_id);
-- 阶段一的活动起始字段为 starts_at。
CREATE INDEX idx_event_start_date ON event(starts_at);

-- 下级地区、反向查找、外码检查及常用历史查询。
CREATE INDEX idx_region_parent ON region(parent_id);
CREATE INDEX idx_project_region ON ich_project(region_id);
CREATE INDEX idx_project_inheritor_inheritor ON project_inheritor(inheritor_id);
CREATE INDEX idx_technique_project ON technique(project_id);
CREATE INDEX idx_work_creator ON digital_work(creator_id);
CREATE INDEX idx_event_project_project ON event_project(project_id);
CREATE INDEX idx_application_applicant ON authorization_application(applicant_id);
CREATE INDEX idx_review_reviewer ON review_record(reviewer_id);
CREATE INDEX idx_operation_log_actor ON operation_log(actor_id);
