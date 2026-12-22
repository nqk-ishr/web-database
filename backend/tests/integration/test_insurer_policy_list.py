"""Tích hợp: danh sách hợp đồng cho nhân viên bảo hiểm (phân quyền, lọc, tìm kiếm, phân trang)."""
import datetime as dt

import pytest

pytestmark = pytest.mark.integration


def _list(client, headers, **params):
    r = client.get("/api/policies", headers=headers, params=params)
    assert r.status_code == 200, r.text
    return r.json()


def _all(client, headers, **params):
    """Gom mọi trang."""
    first = _list(client, headers, size=100, **params)
    items = list(first["items"])
    for page in range(2, first["pages"] + 1):
        items += _list(client, headers, size=100, page=page, **params)["items"]
    return items


def _ids(items):
    return {p["policy_id"] for p in items}


@pytest.fixture(scope="module")
def staff(login):
    return {"Công ty Bảo hiểm Demo A": login("bh_demoa01"), "Công ty Bảo hiểm Demo B": login("bh_demob01")}


@pytest.fixture(scope="module")
def new_policies(client, owner, make_vehicle, first_product, buy_policy, active_policy):
    """Ba hợp đồng mới: hai Hiệu lực, một Chờ thanh toán."""
    types = client.get("/api/catalog/vehicle-types", headers=owner).json()
    type_id = next((t["vehicle_type_id"] for t in types
                    if first_product(owner, make_vehicle(owner, type_id=t["vehicle_type_id"]))), None)
    if type_id is None:
        pytest.skip("Không có gói bảo hiểm trong dữ liệu mẫu")
    out = []
    for pay in (True, True, False):
        v = make_vehicle(owner, type_id=type_id)
        product = first_product(owner, v)
        if pay:
            pid = active_policy(owner, v, product)
        else:
            r = buy_policy(owner, v, product, dt.date.today())
            assert r.status_code == 201, r.text
            pid = r.json()["policy_id"]
        out.append({"policy_id": pid, "plate": v["plate"], "insurer": product["insurer"],
                    "status": "active" if pay else "pending_payment"})
    return out


# ---------- phân quyền ----------
@pytest.mark.parametrize("username", ["bao.truong", "canbo_dk01", "canbo_vp01"])
def test_forbidden_roles(client, login, username):
    assert client.get("/api/policies", headers=login(username)).status_code == 403


def test_scoped_by_insurer(client, login, staff, new_policies):
    sets = {name: _all(client, h) for name, h in staff.items()}
    for name, items in sets.items():
        assert all(p["insurer"] == name for p in items)
    a, b = (_ids(x) for x in sets.values())
    assert a.isdisjoint(b)
    assert (a | b) <= _ids(_all(client, login("admin01")))
    for p in new_policies:
        for name, h in staff.items():
            found = _list(client, h, q=p["plate"])["total"]
            assert found == (1 if name == p["insurer"] else 0)      # tìm kiếm cũng không lộ công ty khác


# ---------- lọc và tìm kiếm ----------
def test_status_filter(client, staff, new_policies):
    for p in new_policies:
        h = staff[p["insurer"]]
        for status in ("pending_payment", "active", "expired", "cancelled"):
            total = _list(client, h, q=p["plate"], status=status)["total"]
            assert total == (1 if status == p["status"] else 0)


def test_status_groups_cover_all_without_overlap(client, staff):
    h = staff["Công ty Bảo hiểm Demo A"]
    today = dt.datetime.now(dt.timezone(dt.timedelta(hours=7))).date().isoformat()
    groups = {s: _all(client, h, status=s) for s in ("pending_payment", "active", "expired", "cancelled")}
    assert all(p["status"] == "active" and p["end_date"] >= today and not p["is_expired"] for p in groups["active"])
    assert all(p["status"] == "active" and p["end_date"] < today and p["is_expired"] for p in groups["expired"])
    assert groups["active"] and groups["expired"]                  # seed có sẵn cả hai nhóm
    assert sum(len(g) for g in groups.values()) == _list(client, h)["total"]


def test_search_by_certificate_and_buyer(client, staff, new_policies):
    p = new_policies[0]
    h = staff[p["insurer"]]
    row = _list(client, h, q=p["plate"].lower())["items"][0]                # không phân biệt hoa thường
    assert _ids(_list(client, h, q=row["certificate_code"])["items"]) == {p["policy_id"]}
    assert p["policy_id"] in _ids(_all(client, h, q=row["buyer_name"]))


def test_search_is_safe(client, staff):
    h = staff["Công ty Bảo hiểm Demo A"]
    assert _list(client, h, q="'; DROP TABLE users;--")["total"] == 0
    assert _list(client, h, q="%")["total"] == 0


# ---------- phân trang ----------
def test_pagination(client, login, new_policies):
    admin = login("admin01")
    everything = [p["policy_id"] for p in _all(client, admin)]
    assert len(everything) == len(set(everything)) >= 3
    pages = [_list(client, admin, size=2, page=n) for n in (1, 2)]
    assert [p["policy_id"] for b in pages for p in b["items"]] == everything[:4]
    assert pages[0]["total"] == len(everything)
    assert pages[0]["pages"] == -(-len(everything) // 2)
    assert _list(client, admin, size=2, page=pages[0]["pages"] + 1)["items"] == []


@pytest.mark.parametrize("qs", ["status=bogus", "size=101", "size=0", "page=0", "sort=sideways"])
def test_invalid_params_are_422(client, staff, qs):
    assert client.get(f"/api/policies?{qs}", headers=staff["Công ty Bảo hiểm Demo A"]).status_code == 422
