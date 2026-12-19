"""对数据库事实、日期和审计条目做独立核对。"""
from collections import Counter


def verdict(ok, **basis):
    return {"status": "verified" if ok else "inconsistent", "basis": basis}


def license_window(license_record, application, review, today):
    if license_record is None:
        status = "inconsistent" if review and review["decision"] == "approved" else "not_issued"
        return {"status": status, "basis": {"as_of_utc": today.isoformat()}}
    start, end = license_record["valid_from"], license_record["valid_until"]
    issued = license_record["issued_at"]
    valid = (review is not None and review["decision"] == "approved"
             and license_record["application_id"] == review["application_id"] == application["application_id"]
             and review["reviewed_at"] <= issued
             and max(issued[:10], application["requested_start_on"]) <= start <= end <= application["requested_end_on"])
    basis = {"as_of_utc": today.isoformat(), "valid_from": start, "valid_until": end, "issued_at": issued}
    if not valid:
        return {"status": "inconsistent", "basis": basis}
    current = today.isoformat()
    status = "not_yet_valid" if current < start else "expired" if current > end else "active"
    return {"status": status, "basis": basis}


def verify_trace(application, review, license_record, logs):
    application_id = application["application_id"]
    expected = [("application.pending", "authorization_application", str(application_id),
                 application["applicant_id"], application["submitted_at"])]
    if application["withdrawn_at"]:
        expected.append(("application.withdrawn", "authorization_application", str(application_id),
                         application["applicant_id"], application["withdrawn_at"]))
    if review:
        expected.append(("application." + review["decision"], "authorization_application", str(application_id),
                         review["reviewer_id"], review["reviewed_at"]))
    if review and license_record:
        expected.append(("license.issue", "license_record", str(license_record["license_id"]),
                         review["reviewer_id"], license_record["issued_at"]))
    keys = ("action", "target_type", "target_key", "actor_id", "occurred_at")
    observed = [tuple(row[k] for k in keys) for row in logs]
    missing = list((Counter(expected) - Counter(observed)).elements())
    status = "inconsistent" if Counter(observed) - Counter(expected) else (
        "incomplete" if missing else "verified" if observed == expected else "inconsistent")
    return {"status": status, "basis": {"expected_actions": [r[0] for r in expected],
                                        "missing_actions": [r[0] for r in missing],
                                        "log_ids": [row["log_id"] for row in logs]}}
