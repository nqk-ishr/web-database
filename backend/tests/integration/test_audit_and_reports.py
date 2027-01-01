"""Nhật ký thao tác (audit log) và báo cáo thống kê."""
import os

import psycopg
import pytest

pytestmark = pytest.mark.integration


@pytest.fixture(scope="module")
def admin(login):
    return login("admin01")


def _audit(client, admin, **params):
    r = client.get("/api/admin/audit-log", params=params, headers=admin)
    assert r.status_code == 200, r.text
    return r.json()


# ---------- audit log ----------
def test_audit_log_is_admin_only(client, owner, registrar, officer):
    for h in (owner, registrar, officer):
        assert client.get("/api/admin/audit-log", headers=h).status_code == 403
    assert client.get("/api/admin/audit-log").status_code == 401


def test_registrar_approval_is_audited(client, admin, owner, make_vehicle):
    v = make_vehicle(owner)
    rows = _audit(client, admin, action="request.approve", entity_id=v["request_id"])["items"]
    assert len(rows) == 1 and rows[0]["actor"] == "canbo_dk01" and rows[0]["entity_type"] == "registration_request"
    assert rows[0]["detail"]["vehicle_id"] == v["vehicle_id"]


def test_failed_action_leaves_no_audit_entry(client, admin, owner, registrar, make_vehicle):
    taken = make_vehicle(owner)["plate"]
    import uuid
    tid = client.get("/api/catalog/vehicle-types", headers=owner).json()[0]["vehicle_type_id"]
    tag = uuid.uuid4().hex[:10].upper()
    rid = client.post("/api/requests/registration", headers=owner, json={
        "vehicle_type_id": tid, "chassis_number": f"UC{tag}", "engine_number": f"UE{tag}",
        "manufacture_year": 2024}).json()["request_id"]
    assert client.post(f"/api/requests/{rid}/approve", json={"plate_number": taken}, headers=registrar).status_code == 409
    assert _audit(client, admin, entity_type="registration_request", entity_id=rid)["total"] == 0   # rollback cả nhật ký


def test_violation_actions_are_audited(client, admin, owner, make_vehicle, make_violation):
    v = make_vehicle(owner)
    vid = make_violation(v, owner, stage="notified")
    actions = {r["action"] for r in _audit(client, admin, entity_type="violation", entity_id=vid)["items"]}
    assert {"violation.verify", "violation.notify"} <= actions


def test_admin_actions_audited_without_secrets(client, admin):
    import uuid
    name = f"t_{uuid.uuid4().hex[:10]}"
    uid = client.post("/api/admin/users", headers=admin, json={
        "username": name, "password": "Matkhau@123", "full_name": "Kiểm Toán", "role": "registrar"}).json()["user_id"]
    client.post(f"/api/admin/users/{uid}/reset-password", json={"new_password": "BiMat@12345"}, headers=admin)
    client.post(f"/api/admin/users/{uid}/deactivate", headers=admin)
    rows = _audit(client, admin, entity_type="user", entity_id=uid, size=50)["items"]
    assert {"user.create", "user.reset_password", "user.deactivate"} <= {r["action"] for r in rows}
    assert "Matkhau@123" not in str(rows) and "BiMat@12345" not in str(rows)


def test_claim_decisions_are_audited(client, admin, owner, make_vehicle, active_policy, make_claim, staff_for_claim):
    v = make_vehicle(owner)
    cid = make_claim(owner, v, active_policy(owner, v)).json()["claim_id"]
    staff, _ = staff_for_claim(cid)
    client.post(f"/api/claims/{cid}/approve", json={"approved_amount": 100_000}, headers=staff)
    client.post(f"/api/claims/{cid}/pay", headers=staff)
    actions = {r["action"] for r in _audit(client, admin, entity_type="insurance_claim", entity_id=cid)["items"]}
    assert {"claim.approved", "claim.paid"} <= actions


def test_audit_filters_and_paging(client, admin):
    page = _audit(client, admin, size=2)
    assert len(page["items"]) <= 2 and set(page) == {"items", "total", "page", "size", "pages"}
    ids = [r["audit_id"] for r in page["items"]]
    assert ids == sorted(ids, reverse=True)                                     # mới nhất trước
    assert client.get("/api/admin/audit-log?from_date=2026-12-31&to_date=2026-01-01", headers=admin).status_code == 400


# ---------- báo cáo ----------
def test_report_roles(client, owner, registrar, officer, login):
    ins, admin = login("bh_demoa01"), login("admin01")
    assert client.get("/api/reports/violations", headers=owner).status_code == 403
    assert client.get("/api/reports/violations", headers=registrar).status_code == 403
    assert client.get("/api/reports/violations", headers=officer).status_code == 200
    assert client.get("/api/reports/unpaid-fines", headers=admin).status_code == 200
    assert client.get("/api/reports/insurance", headers=ins).status_code == 200
    assert client.get("/api/reports/insurance", headers=officer).status_code == 403


def test_violation_report_shape_and_filter(client, officer):
    r = client.get("/api/reports/violations", headers=officer).json()
    assert set(r) == {"by_type", "by_month", "by_status"}
    empty = client.get("/api/reports/violations?from_date=2999-01-01", headers=officer).json()
    assert empty == {"by_type": [], "by_month": [], "by_status": []}
    assert client.get("/api/reports/violations?from_date=khong-phai-ngay", headers=officer).status_code == 422


def _unpaid(client, headers, **params):
    r = client.get("/api/reports/unpaid-fines", params=params, headers=headers)
    assert r.status_code == 200, r.text
    return r.json()


def _all_unpaid(client, headers, size=100):
    """Đọc hết báo cáo bằng cách lật từng trang."""
    first = _unpaid(client, headers, page=1, size=size)
    rows = list(first["items"])
    for page in range(2, first["pages"] + 1):
        rows += _unpaid(client, headers, page=page, size=size)["items"]
    return rows


def test_unpaid_report_includes_new_debt(client, officer, owner, make_vehicle, make_violation):
    v = make_vehicle(owner)
    make_violation(v, owner, stage="notified")
    mine = [r for r in _all_unpaid(client, officer) if r["plate_number"] == v["plate"]]
    assert len(mine) == 1 and mine[0]["violations"] == 1 and mine[0]["total_fine"] > 0 and mine[0]["overdue_violations"] == 0


def test_unpaid_report_pagination(client, officer, owner, make_vehicle, make_violation):
    for _ in range(3):          # cùng mức phạt => kiểm tra thứ tự ổn định khi bằng tiền
        make_violation(make_vehicle(owner), owner, stage="notified")
    full = _all_unpaid(client, officer)
    assert len(full) >= 3

    first = _unpaid(client, officer, page=1, size=2)
    assert set(first) == {"items", "total", "page", "size", "pages"}
    assert (first["total"], first["page"], first["size"]) == (len(full), 1, 2)
    assert first["pages"] == -(-len(full) // 2)
    assert first["items"] + _unpaid(client, officer, page=2, size=2)["items"] == full[:4]

    every = []
    for page in range(1, first["pages"] + 1):
        every += _unpaid(client, officer, page=page, size=2)["items"]
    assert every == full                                          # đủ, không trùng, đúng thứ tự
    assert _unpaid(client, officer, page=first["pages"] + 1, size=2)["items"] == []


def test_unpaid_report_pagination_defaults(client, officer):
    plain = _unpaid(client, officer)                       # không tham số: trang 1, 20 dòng, KHÔNG phải mảng toàn bộ
    assert set(plain) == {"items", "total", "page", "size", "pages"} and (plain["page"], plain["size"]) == (1, 20)
    assert len(plain["items"]) <= 20
    only_page, only_size = _unpaid(client, officer, page=1), _unpaid(client, officer, size=1)
    assert only_page["size"] == 20 and len(only_page["items"]) <= 20
    assert only_size["page"] == 1 and len(only_size["items"]) == 1


@pytest.mark.parametrize("qs", ["page=0", "size=0", "size=101", "page=abc"])
def test_unpaid_report_invalid_paging_is_422(client, officer, qs):
    assert client.get(f"/api/reports/unpaid-fines?{qs}", headers=officer).status_code == 422


def test_unpaid_report_paging_keeps_roles(client, owner, registrar):
    for h in (owner, registrar):
        assert client.get("/api/reports/unpaid-fines?page=1", headers=h).status_code == 403


def test_insurance_report_is_scoped_by_insurer(client, login):
    a, b, admin = login("bh_demoa01"), login("bh_demob01"), login("admin01")
    keys = {"expiring_30_days", "premium_by_month", "payout_by_month", "by_vehicle_type"}
    ra, rb, rall = (client.get("/api/reports/insurance", headers=h).json() for h in (a, b, admin))
    assert keys <= set(ra) and keys <= set(rall)
    total = lambda rep: sum(float(x["premium"]) for x in rep["premium_by_month"])
    assert total(ra) + total(rb) <= total(rall) + 0.01
    assert {x["certificate_code"] for x in ra["expiring_30_days"]}.isdisjoint({x["certificate_code"] for x in rb["expiring_30_days"]})


# ---------- báo cáo tình trạng xe (view v_vehicle_overview) ----------
def _overview(client, headers):
    r = client.get("/api/reports/vehicle-overview", headers=headers)
    assert r.status_code == 200, r.text
    return r.json()


def _db(sql):
    """Đếm thẳng trên các bảng gốc để đối chiếu với kết quả đọc từ view."""
    with psycopg.connect(os.environ["DATABASE_URL"]) as conn:
        return conn.execute(sql).fetchall()


def test_vehicle_overview_roles(client, owner, registrar, officer, admin, login):
    assert client.get("/api/reports/vehicle-overview", headers=registrar).status_code == 200
    assert client.get("/api/reports/vehicle-overview", headers=admin).status_code == 200
    for h in (owner, officer, login("bh_demoa01")):
        assert client.get("/api/reports/vehicle-overview", headers=h).status_code == 403


def test_vehicle_overview_shape_and_totals(client, registrar):
    r = _overview(client, registrar)
    assert set(r) == {"by_status", "totals"}
    keys = {"vehicles", "vehicles_with_debt", "unpaid_amount", "overdue_violations"}
    assert set(r["totals"]) == keys
    assert {"vehicle_status", "insurance_status"} | keys == set(r["by_status"][0])
    assert {x["insurance_status"] for x in r["by_status"]} <= {"none", "expired", "expiring_30d", "valid"}
    for k in keys:                                                              # tổng = cộng các nhóm
        assert float(r["totals"][k]) == pytest.approx(sum(float(x[k]) for x in r["by_status"]))


def test_vehicle_overview_matches_base_tables(client, registrar):
    r = _overview(client, registrar)
    by_status = {}
    for x in r["by_status"]:
        by_status[x["vehicle_status"]] = by_status.get(x["vehicle_status"], 0) + x["vehicles"]
    assert by_status == dict(_db("SELECT status::text, count(*) FROM vehicles GROUP BY status"))
    (debtors, unpaid), = _db("""SELECT count(DISTINCT vehicle_id), COALESCE(SUM(fine_amount), 0) FROM violations
                                WHERE vehicle_id IS NOT NULL AND status IN ('verified', 'notified')""")
    assert r["totals"]["vehicles_with_debt"] == debtors
    assert float(r["totals"]["unpaid_amount"]) == float(unpaid)


def test_vehicle_overview_counts_new_debt(client, registrar, officer, owner, make_vehicle, make_violation):
    before = _overview(client, registrar)["totals"]
    v = make_vehicle(owner)                                                 # xe mới, chưa nợ phạt
    vid = make_violation(v, owner, stage="notified")
    fine = float(client.get(f"/api/violations/{vid}", headers=officer).json()["fine_amount"])
    after = _overview(client, registrar)["totals"]
    assert after["vehicles"] == before["vehicles"] + 1
    assert after["vehicles_with_debt"] == before["vehicles_with_debt"] + 1
    assert float(after["unpaid_amount"]) == pytest.approx(float(before["unpaid_amount"]) + fine)
    assert after["overdue_violations"] == before["overdue_violations"]      # hạn nộp còn 30 ngày
