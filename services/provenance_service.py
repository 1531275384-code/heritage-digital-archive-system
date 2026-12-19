"""读取受现有授权规则限制的证据，分别核对关系、许可和文件。"""
from datetime import datetime, timezone

from algorithms.provenance_verifier import license_window, verdict, verify_trace
from db import read_snapshot
from scripts.media_assets import inspect_file
from services import authorization_service


def asset_check(asset, root, version):
    if asset is None:
        return {"status": "unregistered", "basis": {"requested_version": version}}
    basis = {name: asset[name] for name in ("asset_id", "version", "sha256", "byte_size", "registered_at")}
    try:
        kind, size, digest = inspect_file(root, asset["relative_path"])
    except FileNotFoundError:
        return {"status": "missing", "basis": basis}
    except (OSError, ValueError, RuntimeError):
        return {"status": "unreadable", "basis": basis}
    basis.update(actual_bytes=size, actual_sha256=digest)
    return {"status": "matched" if (kind, size, digest) == (asset["media_type"], asset["byte_size"], asset["sha256"])
            else "mismatch", "basis": basis}


def evidence(db, actor, application_id, media_root, version=None, today=None):
    with read_snapshot(db):
        data, asset = evidence_snapshot(db, actor, application_id, version, today)
    data["checks"]["work_asset"] = asset_check(asset, media_root, version)
    return data


def evidence_snapshot(db, actor, application_id, version, today):
    history = authorization_service.history(db, actor, application_id)
    application = history["application"]
    logs = history["items"]
    work = db.execute("""SELECT w.work_id,w.work_code,w.title,w.media_type,w.project_id,w.creator_id,
                                p.project_code,p.project_name,i.inheritor_code,i.full_name,
                                pi.project_id IS NOT NULL AS membership
                         FROM digital_work w LEFT JOIN ich_project p USING(project_id)
                         LEFT JOIN inheritor i ON i.inheritor_id=w.creator_id
                         LEFT JOIN project_inheritor pi ON pi.project_id=w.project_id AND pi.inheritor_id=w.creator_id
                         WHERE w.work_id=?""", (application["work_id"],)).fetchone()
    review = db.execute("""SELECT r.*,u.role FROM review_record r
                           LEFT JOIN system_user u ON u.user_id=r.reviewer_id WHERE application_id=?""",
                        (application_id,)).fetchone()
    license_record = db.execute("SELECT * FROM license_record WHERE application_id=?", (application_id,)).fetchone()
    applicant = db.execute("SELECT role FROM system_user WHERE user_id=?", (application["applicant_id"],)).fetchone()
    asset_sql = "SELECT * FROM work_asset WHERE work_id=?"
    asset = db.execute(asset_sql + (" AND version=?" if version else " ORDER BY version DESC LIMIT 1"),
                       (work["work_id"], version) if version else (work["work_id"],)).fetchone()
    nodes, edges = chain(application, work, review, license_record, asset, logs)
    expected = "withdrawn" if application["withdrawn_at"] else review["decision"] if review else "pending"
    authorization_ok = (
        applicant is not None and applicant["role"] == "user" and expected == application["status"]
        and (review is None or (review["role"] == "expert" and not application["withdrawn_at"]
             and review["reviewed_at"] >= application["submitted_at"]))
        and ((expected == "approved") == (license_record is not None))
    )
    window = license_window(license_record, application, review, today or datetime.now(timezone.utc).date())
    if license_record and (expected != "approved" or not authorization_ok):
        window["status"] = "inconsistent"
    return {"application_id": application_id, "nodes": nodes, "edges": edges, "checks": {
        "catalog": verdict(bool(work["project_code"] and work["inheritor_code"] and work["membership"]),
                           work_id=work["work_id"], project_id=work["project_id"],
                           creator_id=work["creator_id"], membership=bool(work["membership"])),
        "authorization": verdict(authorization_ok, application_status=expected, applicant_id=application["applicant_id"],
                                 reviewer_id=review["reviewer_id"] if review else None,
                                 license_id=license_record["license_id"] if license_record else None),
        "license_period": window, "audit": verify_trace(application, review, license_record, logs),
        "license_asset_binding": {"status": "unbound" if license_record else "not_applicable",
                                  "basis": {"relationship": "license_to_work", "file_version_at_issue": None}},
    }}, asset


def chain(application, work, review, license_record, asset, logs):
    nodes, edges = [], []

    def add(kind, key, **fields):
        node = f"{kind}:{key}"
        nodes.append({"id": node, "type": kind, **fields})
        return node

    def link(source, target, relation):
        edges.append({"from": source, "to": target, "relation": relation})

    archived = add("work", work["work_id"], code=work["work_code"], title=work["title"], media_type=work["media_type"])
    if work["project_code"]:
        project = add("project", work["project_id"], code=work["project_code"], name=work["project_name"])
        link(archived, project, "belongs_to_project")
    if work["inheritor_code"]:
        creator = add("inheritor", work["creator_id"], code=work["inheritor_code"], name=work["full_name"])
        link(archived, creator, "created_by")
        if work["membership"] and work["project_code"]:
            link(creator, project, "participates_in")
    aid = application["application_id"]
    request = add("application", aid, **{key: application[key] for key in (
        "application_no", "applicant_id", "purpose", "usage_scope", "requested_start_on", "requested_end_on",
        "status", "submitted_at", "withdrawn_at")})
    link(request, archived, "requests_use_of")
    if review:
        reviewed = add("review", aid, **{key: review[key] for key in ("reviewer_id", "decision", "review_note", "reviewed_at")})
        link(reviewed, request, "reviews")
    if license_record:
        issued = add("license", license_record["license_id"], **{key: license_record[key] for key in (
            "license_no", "valid_from", "valid_until", "issued_at")})
        link(issued, request, "licenses_application")
    if asset:
        file = add("asset", asset["asset_id"], version=asset["version"])
        link(file, archived, "registered_version_of")
    for row in logs:
        log = add("log", row["log_id"], action=row["action"], actor_id=row["actor_id"], occurred_at=row["occurred_at"])
        link(log, issued if row["target_type"] == "license_record" and license_record else request, "records")
    return nodes, edges
