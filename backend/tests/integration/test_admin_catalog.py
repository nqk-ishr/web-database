"""Tích hợp: quản trị danh mục (thành công, dữ liệu sai, trùng mã, sai quyền, nhật ký)."""
import datetime as dt
import uuid

import pytest

pytestmark = pytest.mark.integration


@pytest.fixture(scope="module")
def admin(login):
    return login("admin01")


def _tag():
    return uuid.uuid4().hex[:10].upper()


def _post(client, admin, res, body):
    return client.post(f"/api/admin/{res}", json=body, headers=admin)


def _patch(client, admin, res, rid, body):
    return client.patch(f"/api/admin/{res}/{rid}", json=body, headers=admin)


def _ok(r):
    assert r.status_code in (200, 201), r.text
    return r.json()


def _catalog_audit(client, admin, entity, entity_id):
    return _ok(client.get("/api/admin/audit-log",
                          params={"entity_type": entity, "entity_id": entity_id},
                          headers=admin))["items"]


# tên bắt đầu bằng "zz" để không đứng đầu danh mục loại xe mà các test khác dùng
def _vtype():
    return {"name": f"zz Loại {_tag()}", "usage_purpose": "Cá nhân"}


def _violation_type():
    return {"code": f"T_{_tag()}", "description": "Lỗi thử", "min_fine": 100_000, "max_fine": 200_000}


def _camera():
    return {"code": f"CAM_{_tag()}", "location_name": "Ngã tư thử"}


def _insurer():
    return {"code": f"INS_{_tag()}", "name": f"Bảo hiểm thử {_tag()}"}


def _product(client, admin, **over):
    body = {"insurer_id": _ok(_post(client, admin, "insurers", _insurer()))["insurer_id"],
            "vehicle_type_id": _ok(_post(client, admin, "vehicle-types", _vtype()))["vehicle_type_id"],
            "name": f"Gói {_tag()}", "premium": 100_000, "term_months": 12, "liability_limit": 50_000_000}
    return {**body, **over}


# resource, khóa chính, hàm tạo body, thay đổi hợp lệ
CASES = [
    ("vehicle-types", "vehicle_type_id", _vtype, {"usage_purpose": "Kinh doanh"}),
    ("violation-types", "violation_type_id", _violation_type, {"max_fine": 300_000}),
    ("cameras", "camera_id", _camera, {"location_name": "Vị trí mới"}),
    ("insurers", "insurer_id", _insurer, {"name": "Tên mới"}),
]
RESOURCES = [c[0] for c in CASES] + ["insurance-products"]


@pytest.mark.parametrize("res,pk,make,change", CASES)
def test_create_list_update_and_audit(client, admin, res, pk, make, change):
    body = make()
    row = _ok(_post(client, admin, res, body))
    assert all(row[k] == v for k, v in body.items())
    updated = _ok(_patch(client, admin, res, row[pk], change))
    assert all(updated[k] == v for k, v in change.items())
    listed = {r[pk]: r for r in _ok(client.get(f"/api/admin/{res}", headers=admin))}
    assert all(listed[row[pk]][k] == v for k, v in change.items())
    entity = res[:-1].replace("-", "_")
    log = _ok(client.get("/api/admin/audit-log", params={"entity_type": entity, "entity_id": row[pk]},
                         headers=admin))["items"]
    assert [x["action"] for x in log] == [f"{entity}.update", f"{entity}.create"]
    assert log[0]["detail"]["fields"] == list(change)


@pytest.mark.parametrize("res,pk,make,change", CASES)
def test_duplicate_is_409_without_audit(client, admin, res, pk, make, change):
    body, other = make(), make()
    _ok(_post(client, admin, res, body))
    key = "code" if "code" in body else "name"
    dup = {**body, key: f"  {body[key].lower()} "}                    # khác hoa thường, thừa khoảng trắng
    r = _post(client, admin, res, dup)
    assert r.status_code == 409 and "constraint" not in r.text.lower()
    second = _ok(_post(client, admin, res, other))
    assert _patch(client, admin, res, second[pk], {key: body[key]}).status_code == 409
    assert _patch(client, admin, res, second[pk], {key: other[key]}).status_code == 200      # giữ mã của chính nó
    entity = res[:-1].replace("-", "_")
    log = _ok(client.get("/api/admin/audit-log", params={"entity_type": entity, "entity_id": second[pk]},
                         headers=admin))
    assert log["total"] == 2                                          # lần sửa bị 409 không để lại dòng nào


@pytest.mark.parametrize("res,body", [
    ("vehicle-types", {"name": "   ", "usage_purpose": "Cá nhân"}),
    ("vehicle-types", {"name": "x" * 101, "usage_purpose": "Cá nhân"}),
    ("vehicle-types", {"name": "Thiếu công năng"}),                         # usage_purpose bắt buộc (NOT NULL)
    ("vehicle-types", {"name": "Công năng dài", "usage_purpose": "y" * 51}),  # VARCHAR(50)
    ("violation-types", {"code": "a b", "description": "x", "min_fine": 1, "max_fine": 2}),
    ("violation-types", {"code": "X1", "description": "x", "min_fine": -1, "max_fine": 2}),
    ("violation-types", {"code": "X2", "description": "x", "min_fine": 3, "max_fine": 2}),
    ("violation-types", {"code": "X3", "description": "x", "min_fine": 1, "max_fine": 10 ** 30}),
    ("violation-types", {"code": "X4", "description": "a\u0000b", "min_fine": 1, "max_fine": 2}),
    ("violation-types", {"code": "C" * 41, "description": "x", "min_fine": 1, "max_fine": 2}),   # code VARCHAR(40)
    ("cameras", {"code": "C1"}),
    ("insurers", {"name": "Thiếu mã"}),
    ("insurance-products", {"insurer_id": 1, "vehicle_type_id": 1, "name": "g", "premium": 0,
                            "term_months": 12, "liability_limit": 1}),
    ("insurance-products", {"insurer_id": 1, "vehicle_type_id": 1, "name": "g", "premium": 1,
                            "term_months": 0, "liability_limit": 1}),
    ("insurance-products", {"insurer_id": 1, "vehicle_type_id": 1, "name": "g", "premium": 1,
                            "term_months": 37, "liability_limit": 1}),                   # CHECK term_months <= 36
])
def test_invalid_data_is_422(client, admin, res, body):
    r = _post(client, admin, res, body)
    assert r.status_code == 422, r.text


def test_fine_range_checked_against_stored_value(client, admin):
    row = _ok(_post(client, admin, "violation-types", _violation_type()))
    tid = row["violation_type_id"]
    assert _patch(client, admin, "violation-types", tid, {"min_fine": 200_001}).status_code == 422
    assert _patch(client, admin, "violation-types", tid, {"max_fine": 99_999}).status_code == 422
    assert _patch(client, admin, "violation-types", tid, {"min_fine": 200_000}).status_code == 200     # bằng nhau: được


@pytest.mark.parametrize("res,pk,make,change", CASES)
def test_bad_update(client, admin, res, pk, make, change):
    rid = _ok(_post(client, admin, res, make()))[pk]
    assert _patch(client, admin, res, rid, {}).status_code == 400
    assert _patch(client, admin, res, rid, {next(iter(make())): None}).status_code == 400
    assert _patch(client, admin, res, 999999, change).status_code == 404


def _notified_violation(client, officer, owner, make_vehicle, ownership_start, vtype):
    """Đưa một vi phạm thuộc loại lỗi `vtype` tới 'đã thông báo' với mức phạt tối thiểu của loại đó."""
    vehicle = make_vehicle(owner)
    cam = client.get("/api/catalog/cameras", headers=officer).json()[0]
    v = client.post("/api/violations", headers=officer, json={
        "plate_number": vehicle["plate"], "violation_type_id": vtype["violation_type_id"],
        "camera_id": cam["camera_id"], "occurred_at": ownership_start(owner, vehicle["vehicle_id"])})
    assert v.status_code == 201, v.text
    vid = v.json()["violation_id"]
    assert client.post(f"/api/violations/{vid}/verify", headers=officer).status_code == 200
    n = client.post(f"/api/violations/{vid}/notify", headers=officer, json={
        "fine_amount": int(vtype["min_fine"]), "due_date": (dt.date.today() + dt.timedelta(days=30)).isoformat()})
    assert n.status_code == 200, n.text
    return vid


def test_cannot_narrow_fine_range_below_notified_fines(client, admin, officer, owner, make_vehicle, ownership_start):
    """Thu hẹp khung phạt làm mức phạt đã thông báo nằm ngoài khung sẽ chặn chủ xe nộp phạt, nên API từ chối."""
    vt = _ok(_post(client, admin, "violation-types", _violation_type()))          # khung 100.000 đến 200.000
    tid = vt["violation_type_id"]
    vid = _notified_violation(client, officer, owner, make_vehicle, ownership_start, vt)   # mức phạt 100.000
    r = _patch(client, admin, "violation-types", tid, {"min_fine": 150_000})           # 100.000 nằm ngoài khung mới
    assert r.status_code == 409 and "ngoài khung" in r.json()["detail"], r.text
    r = _patch(client, admin, "violation-types", tid, {"min_fine": 10_000, "max_fine": 50_000})
    assert r.status_code == 409, r.text
    row = next(x for x in client.get("/api/admin/violation-types", headers=admin).json() if x["violation_type_id"] == tid)
    assert (row["min_fine"], row["max_fine"]) == (100_000, 200_000)                    # khung không đổi sau khi bị từ chối
    assert _patch(client, admin, "violation-types", tid, {"min_fine": 80_000, "max_fine": 300_000}).status_code == 200   # mở rộng
    assert _patch(client, admin, "violation-types", tid, {"min_fine": 100_000, "max_fine": 120_000}).status_code == 200  # thu hẹp nhưng còn chứa 100.000
    assert client.post(f"/api/violations/{vid}/pay", headers=owner, json={}).status_code == 200   # chủ xe vẫn nộp phạt được


def test_usage_purpose_cannot_be_cleared(client, admin):
    rid = _ok(_post(client, admin, "vehicle-types", _vtype()))["vehicle_type_id"]
    assert _patch(client, admin, "vehicle-types", rid, {"usage_purpose": None}).status_code == 400


@pytest.mark.parametrize("res", RESOURCES)
def test_only_admin(client, owner, registrar, officer, login, res):
    for h in (owner, registrar, officer, login("bh_demoa01")):
        assert client.post(f"/api/admin/{res}", json={}, headers=h).status_code == 403
        assert client.patch(f"/api/admin/{res}/1", json={}, headers=h).status_code == 403
        assert client.get(f"/api/admin/{res}", headers=h).status_code == 403
    assert client.post(f"/api/admin/{res}", json={}).status_code == 401
    assert client.patch(f"/api/admin/{res}/1", json={}).status_code == 401


@pytest.mark.parametrize("res", RESOURCES)
def test_no_delete_endpoint(client, admin, res):
    assert client.delete(f"/api/admin/{res}/1", headers=admin).status_code in (404, 405)


def test_reserved_violation_code_cannot_be_renamed(client, admin):
    rows = _ok(client.get("/api/admin/violation-types", headers=admin))
    reserved = [r for r in rows if r["code"] == "NO_COMPULSORY_INSURANCE"]
    if not reserved:
        pytest.skip("Dữ liệu mẫu không có lỗi NO_COMPULSORY_INSURANCE")
    tid = reserved[0]["violation_type_id"]
    assert _patch(client, admin, "violation-types", tid, {"code": f"T_{_tag()}"}).status_code == 409


def test_inactive_violation_type(client, admin, officer):
    tid = _ok(_post(client, admin, "violation-types", _violation_type()))["violation_type_id"]
    cam = client.get("/api/catalog/cameras", headers=officer).json()[0]["camera_id"]
    assert _ok(_patch(client, admin, "violation-types", tid, {"is_active": False}))["is_active"] is False
    logs = _catalog_audit(client, admin, "violation_type", tid)
    assert logs[0]["action"] == "violation_type.update"
    assert logs[0]["detail"]["new"] == {"is_active": False}
    assert tid not in {r["violation_type_id"] for r in client.get("/api/catalog/violation-types", headers=officer).json()}
    assert tid in {r["violation_type_id"] for r in client.get("/api/admin/violation-types", headers=admin).json()}
    body = {"plate_number": f"N{_tag()[:8]}", "violation_type_id": tid, "camera_id": cam,
            "occurred_at": dt.datetime.now(dt.timezone.utc).isoformat()}
    assert client.post("/api/violations", json=body, headers=officer).status_code == 400
    _ok(_patch(client, admin, "violation-types", tid, {"is_active": True}))
    assert client.post("/api/violations", json=body, headers=officer).status_code == 201


def test_product_create_update_duplicate(client, admin):
    body = _product(client, admin)
    pid = _ok(_post(client, admin, "insurance-products", body))["product_id"]
    assert _post(client, admin, "insurance-products", body).status_code == 409
    other = _product(client, admin)
    # chưa có hợp đồng: đổi được công ty và loại xe
    moved = _ok(_patch(client, admin, "insurance-products", pid,
                       {"insurer_id": other["insurer_id"], "vehicle_type_id": other["vehicle_type_id"]}))
    assert moved["insurer_id"] == other["insurer_id"]
    second = _ok(_post(client, admin, "insurance-products", {**other, "name": f"Gói {_tag()}"}))
    assert _patch(client, admin, "insurance-products", second["product_id"],
                  {"name": body["name"]}).status_code == 409
    assert _patch(client, admin, "insurance-products", pid, {"insurer_id": 999999}).status_code == 400
    assert _patch(client, admin, "insurance-products", pid, {"vehicle_type_id": 32000}).status_code == 400   # hợp lệ nhưng không tồn tại
    assert _patch(client, admin, "insurance-products", pid, {"vehicle_type_id": 999999}).status_code == 422  # tràn SMALLINT
    assert _patch(client, admin, "insurance-products", pid, {"premium": -1}).status_code == 422
    assert _patch(client, admin, "insurance-products", 999999, {"premium": 1}).status_code == 404


def test_product_create_and_update_are_audited(client, admin):
    body = _product(client, admin)
    product = _ok(_post(client, admin, "insurance-products", body))
    _ok(_patch(client, admin, "insurance-products", product["product_id"], {"premium": 125_000}))

    logs = _catalog_audit(client, admin, "insurance_product", product["product_id"])
    assert [item["action"] for item in logs] == ["insurance_product.update", "insurance_product.create"]
    assert logs[0]["detail"]["new"] == {"premium": 125_000}


def test_product_with_policy(client, admin, owner, make_vehicle, buy_policy):
    body = _product(client, admin)
    pid = _ok(_post(client, admin, "insurance-products", body))["product_id"]
    vehicle = make_vehicle(owner, type_id=body["vehicle_type_id"])
    policy = _ok(buy_policy(owner, vehicle, {"product_id": pid}))
    other = _product(client, admin)
    for change in ({"insurer_id": other["insurer_id"]}, {"vehicle_type_id": other["vehicle_type_id"]}):
        assert _patch(client, admin, "insurance-products", pid, change).status_code == 409
    # gửi lại đúng giá trị cũ cùng tên/giá mới: được (form sửa thường gửi đủ trường)
    new = _ok(_patch(client, admin, "insurance-products", pid,
                     {**body, "name": f"Gói {_tag()}", "premium": 150_000}))
    assert new["premium"] == 150_000
    kept = _ok(client.get(f"/api/policies/{policy['policy_id']}", headers=owner))
    assert kept["premium"] == 100_000                                  # hợp đồng cũ giữ giá cũ
    listed = {p["product_id"]: p for p in client.get("/api/admin/insurance-products", headers=admin).json()}
    assert listed[pid]["has_policies"] is True


@pytest.mark.parametrize("target", ["product", "insurer"])
def test_inactive_product_or_insurer_cannot_be_bought(client, admin, owner, make_vehicle, buy_policy, target):
    body = _product(client, admin)
    pid = _ok(_post(client, admin, "insurance-products", body))["product_id"]
    vehicle = make_vehicle(owner, type_id=body["vehicle_type_id"])
    res, rid = ("insurance-products", pid) if target == "product" else ("insurers", body["insurer_id"])
    _ok(_patch(client, admin, res, rid, {"is_active": False}))
    entity = "insurance_product" if target == "product" else "insurer"
    logs = _catalog_audit(client, admin, entity, rid)
    assert logs[0]["action"] == f"{entity}.update"
    assert logs[0]["detail"]["new"] == {"is_active": False}
    offered = client.get("/api/insurance/products", params={"vehicle_id": vehicle["vehicle_id"]}, headers=owner).json()
    assert offered == []
    assert buy_policy(owner, vehicle, {"product_id": pid}).status_code == 400
    if target == "insurer":
        assert _post(client, admin, "insurance-products", {**body, "name": "Khác"}).status_code == 400
    _ok(_patch(client, admin, res, rid, {"is_active": True}))
    assert buy_policy(owner, vehicle, {"product_id": pid}).status_code == 201
